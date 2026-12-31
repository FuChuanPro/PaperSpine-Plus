"""Dual-program local quota tracker for Codex/ChatGPT and Antigravity/Gemini.

Uses only documented, sanctioned local paths:
- Codex/ChatGPT: `codex app-server` JSON-RPC (`account/read` + `account/rateLimits/read`)
- Antigravity/Gemini: documented `agy usage` CLI when installed, plus optional local calibration
  snapshot saved by the user from Antigravity Settings > Models & Usage.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import Future
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .config_loader import ROOT_DIR, discover_codex_executable, load_pipeline_config
from .process_io import ProcessIO
from .win_silent import hidden_subprocess_kwargs

RUNTIME_DIR = ROOT_DIR / ".runtime"
CODEX_QUOTA_CACHE = RUNTIME_DIR / "codex_quota_cache.json"
AGY_QUOTA_MANUAL = RUNTIME_DIR / "antigravity_quota_snapshot.json"
AGY_QUOTA_CACHE = RUNTIME_DIR / "antigravity_quota_cache.json"


_CODEX_TIMEOUT = 12.0
_AGY_TIMEOUT = 15.0
_FLIGHT_LOCK = threading.Lock()
_FLIGHTS: dict[str, Future] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _format_duration_seconds(seconds: float) -> str:
    if seconds <= 0:
        return "即将重置"
    total = int(seconds)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    parts: list[str] = []
    if days:
        parts.append(f"{days}天")
    if hours:
        parts.append(f"{hours}小时")
    if mins or not parts:
        parts.append(f"{mins}分钟")
    return "".join(parts)


def _format_window_label(mins: int | None) -> str:
    if not mins:
        return "当前窗口"
    if mins == 300:
        return "5小时窗口"
    if mins == 10080:
        return "7天周窗口"
    if mins % 1440 == 0:
        return f"{mins // 1440}天窗口"
    if mins % 60 == 0:
        return f"{mins // 60}小时窗口"
    return f"{mins}分钟窗口"


def _format_window_bucket(bucket: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(bucket, dict):
        return None
    used = bucket.get("usedPercent")
    if type(used) not in (int, float) or not 0 <= used <= 100:
        return None
    used_num = float(used)
    remaining = round(100.0 - used_num, 1)
    resets_at = bucket.get("resetsAt")
    reset_iso = None
    reset_in = None
    if isinstance(resets_at, (int, float)) and resets_at > 0:
        dt = datetime.fromtimestamp(resets_at, tz=timezone.utc).astimezone()
        reset_iso = dt.strftime("%Y-%m-%d %H:%M")
        reset_in = _format_duration_seconds(resets_at - time.time())
    win_mins = bucket.get("windowDurationMins")
    return {
        "label": _format_window_label(win_mins if isinstance(win_mins, int) else None),
        "window_minutes": win_mins,
        "used_percent": used_num,
        "remaining_percent": remaining,
        "resets_at_epoch": resets_at,
        "resets_at_local": reset_iso,
        "resets_in": reset_in,
    }


def _read_cache(path: Path, max_age_seconds: int | None = None) -> dict[str, Any] | None:
    try:
        if max_age_seconds is not None and time.time() - path.stat().st_mtime > max_age_seconds:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("available") and data.get("fetched_at"):
            return data
    except (OSError, ValueError):
        pass
    return None


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def _single_flight(key: str, fetch: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    # Hold the lock only for registration. Independent providers may run concurrently.
    with _FLIGHT_LOCK:
        flight = _FLIGHTS.get(key)
        if flight is None:
            flight = _FLIGHTS[key] = Future()
            leader = True
        else:
            leader = False
    if not leader:
        return deepcopy(flight.result())
    try:
        result = fetch()
    except BaseException as exc:
        flight.set_exception(exc)
        raise
    else:
        flight.set_result(result)
        return deepcopy(result)
    finally:
        with _FLIGHT_LOCK:
            del _FLIGHTS[key]


def _get_quota(program: str, path: Path, fetch: Callable[[], dict[str, Any]],
               force_refresh: bool, cache_ttl: int) -> dict[str, Any]:
    if not force_refresh:
        cached = _read_cache(path, cache_ttl)
        if cached:
            return {**cached, "from_cache": True}

    def refresh() -> dict[str, Any]:
        try:
            result = fetch()
        except Exception as exc:
            result = {"program": program, "available": False, "source": "refresh_failed",
                      "error": str(exc) or type(exc).__name__, "fetched_at": _now_iso()}
        if result.get("available") and result.get("source") != "manual_snapshot":
            try:
                _write_json(path, result)
            except OSError as exc:
                result["cache_error"] = str(exc)
            return result
        cached = _read_cache(path)
        if cached:
            reason = result.get("error") or result.get("source") or "额度刷新失败"
            return {**cached, "from_cache": True, "stale": True, "stale_reason": reason}
        return result

    return _single_flight(program, refresh)


def get_codex_quota(force_refresh: bool = False, cache_ttl: int = 120) -> dict[str, Any]:
    return _get_quota("Codex / ChatGPT", CODEX_QUOTA_CACHE, _fetch_codex, force_refresh, cache_ttl)


def _fetch_codex() -> dict[str, Any]:
    pipeline = load_pipeline_config()
    codex_exe = discover_codex_executable(pipeline.get("codex", {}).get("executable", ""))
    if not codex_exe:
        return {
            "program": "Codex / ChatGPT",
            "available": False,
            "source": "not_installed",
            "error": "未检测到本机 codex.exe",
            "fetched_at": _now_iso(),
        }

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    reqs = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "gcaris-quota", "version": "0.1.0"}},
        },
        {"jsonrpc": "2.0", "method": "initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "account/read", "params": {}},
    ]
    data = "".join(json.dumps(req) + "\n" for req in reqs)
    replies: dict[int, dict[str, Any]] = {}
    proc = subprocess.Popen(
        [str(codex_exe), "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        **hidden_subprocess_kwargs(),
    )
    with ProcessIO(proc, data, _CODEX_TIMEOUT, keep_open=True) as pipes:
        for line in pipes.lines():
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(msg, dict) or msg.get("id") not in (1, 2, 3):
                continue
            if msg["id"] in (1, 2) and "error" in msg:
                raise RuntimeError(str(msg["error"]))
            if msg["id"] in (2, 3):
                replies[msg["id"]] = msg["result"] if isinstance(msg.get("result"), dict) else {}
            if len(replies) == 2:
                break
    if len(replies) != 2:
        raise RuntimeError(pipes.stderr.strip()[-500:] or "Codex 额度响应不完整")
    rate_info, account_info = replies[2], replies[3]
    rl = rate_info.get("rateLimits") if isinstance(rate_info.get("rateLimits"), dict) else {}
    acct = account_info.get("account") if isinstance(account_info.get("account"), dict) else {}
    primary = _format_window_bucket(rl.get("primary"))
    secondary = _format_window_bucket(rl.get("secondary"))
    credits = rl.get("credits") if isinstance(rl.get("credits"), dict) else {}

    # The dashboard reads the primary percentage. Metadata and credits alone
    # must never displace a usable window from the last successful response.
    if not primary and secondary:
        primary, secondary = secondary, None
    result: dict[str, Any] = {
        "program": "Codex / ChatGPT",
        "available": bool(primary),
        "source": "codex_app_server",
        "executable": str(codex_exe),
        "plan_type": rl.get("planType") or acct.get("planType") or "unknown",
        "account_type": acct.get("type") or "chatgpt",
        "ordinary_usage_allowed": rate_info.get("ordinaryUsageAllowed"),
        "rate_limit_reached": rl.get("rateLimitReachedType"),
        "primary": primary,
        "secondary": secondary,
        "credits": {
            "has_credits": bool(credits.get("hasCredits")),
            "unlimited": bool(credits.get("unlimited")),
            "balance": str(credits.get("balance", "0")),
        },
        "error": None if primary else "Codex 未返回额度数据",
        "fetched_at": _now_iso(),
        "from_cache": False,
    }
    return result


def discover_antigravity_binaries() -> dict[str, str | None]:
    agy_cli = shutil.which("agy")
    if not agy_cli:
        for cand in (
            Path.home() / "AppData" / "Local" / "agy" / "bin" / "agy.exe",
            Path.home() / ".local" / "bin" / "agy.exe",
            Path.home() / "AppData" / "Local" / "Programs" / "antigravity" / "agy.exe",
            Path.home() / "AppData" / "Local" / "Antigravity" / "agy.exe",
        ):
            if cand.exists():
                agy_cli = str(cand)
                break

    desktop_app = None
    for cand in (
        Path.home() / "AppData" / "Local" / "Programs" / "antigravity" / "Antigravity.exe",
        Path("C:/Program Files/Antigravity/Antigravity.exe"),
    ):
        if cand.exists():
            desktop_app = str(cand)
            break

    return {"agy_cli": agy_cli, "desktop_app": desktop_app}


def _parse_agy_usage_text(text: str) -> list[dict[str, Any]]:
    """Best-effort parser for `agy usage` terminal output into model/quota entries."""
    items: list[dict[str, Any]] = []
    for raw_line in text.splitlines():
        line = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw_line).strip()
        if not line:
            continue
        pct_match = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%", line)
        if pct_match:
            val = float(pct_match.group(1))
            is_used = bool(re.search(r"used|已用|消耗", line, re.IGNORECASE))
            remaining = round(max(0.0, 100.0 - val), 1) if is_used else round(min(100.0, val), 1)
            items.append(
                {
                    "label": line[:80],
                    "remaining_percent": remaining,
                    "used_percent": round(100.0 - remaining, 1),
                    "raw": line,
                }
            )
    return items


def save_antigravity_manual_snapshot(
    *,
    remaining_percent: float,
    plan: str = "",
    window_label: str = "5小时/周额度",
    resets_at_local: str = "",
    model_group: str = "Gemini",
    note: str = "",
) -> dict[str, Any]:
    """Save a user-observed Antigravity quota snapshot (from Settings > Models & Usage)."""
    rem = round(max(0.0, min(100.0, float(remaining_percent))), 1)
    snapshot = {
        "remaining_percent": rem,
        "used_percent": round(100.0 - rem, 1),
        "plan": plan or "Antigravity",
        "window_label": window_label,
        "model_group": model_group,
        "resets_at_local": resets_at_local,
        "note": note,
        "calibrated_at": _now_iso(),
    }
    _write_json(AGY_QUOTA_MANUAL, snapshot)
    return snapshot


def _format_iso_reset(iso_ts: str | None) -> tuple[str | None, str | None]:
    if not iso_ts:
        return None, None
    try:
        dt = datetime.fromisoformat(iso_ts.strip().replace("Z", "+00:00")).astimezone()
        return dt.strftime("%Y-%m-%d %H:%M"), _format_duration_seconds(dt.timestamp() - time.time())
    except Exception:
        return None, None


def _parse_agy_usage_json(raw_stdout: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[dict[str, Any]]]:
    """Parse `agy usage --json` into (primary_5h, secondary_weekly, all_buckets)."""
    obj = json.loads(raw_stdout)
    groups = ((obj.get("command") or {}).get("data") or {}).get("groups") or []
    all_buckets: list[dict[str, Any]] = []
    gem_5h = None
    gem_weekly = None

    for grp in groups:
        gname = str(grp.get("name") or "")
        for b in grp.get("buckets") or []:
            if b.get("disabled"):
                continue
            frac = b.get("remaining_fraction")
            if type(frac) not in (int, float) or not 0 <= frac <= 1:
                continue
            rem = round(max(0.0, min(100.0, float(frac) * 100.0)), 1)
            reset_local, reset_in = _format_iso_reset(b.get("reset_time"))
            win = str(b.get("window") or "")
            label = f"{gname} · {'5小时窗口' if win == '5h' else ('7天周窗口' if win == 'weekly' else b.get('name', win))}"
            item = {
                "id": str(b.get("id") or ""),
                "group": gname,
                "window": win,
                "label": label,
                "remaining_percent": rem,
                "used_percent": round(100.0 - rem, 1),
                "resets_at_local": reset_local,
                "resets_in": reset_in,
                "description": str(b.get("description") or ""),
            }
            all_buckets.append(item)
            if "gemini" in gname.lower():
                if win == "5h":
                    gem_5h = item
                elif win == "weekly":
                    gem_weekly = item

    primary = gem_5h or gem_weekly or (all_buckets[0] if all_buckets else None)
    secondary = gem_weekly if (primary is gem_5h and gem_weekly) else None
    return primary, secondary, all_buckets


def get_antigravity_quota(force_refresh: bool = False, cache_ttl: int = 120) -> dict[str, Any]:
    return _get_quota("Antigravity / Gemini", AGY_QUOTA_CACHE, _fetch_antigravity, force_refresh, cache_ttl)


def _fetch_antigravity() -> dict[str, Any]:
    bins = discover_antigravity_binaries()
    agy_cli = bins["agy_cli"]
    desktop_app = bins["desktop_app"]

    if agy_cli:
        try:
            proc = subprocess.Popen(
                [agy_cli, "usage", "--json"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                **hidden_subprocess_kwargs(),
            )
            with ProcessIO(proc, "", _AGY_TIMEOUT) as pipes:
                stdout = "".join(pipes.lines()).strip()
            if proc.returncode:
                raise RuntimeError(pipes.stderr.strip()[-500:] or f"agy usage exit={proc.returncode}")
            primary = None
            secondary = None
            parsed: list[dict[str, Any]] = []
            if stdout.startswith("{"):
                primary, secondary, parsed = _parse_agy_usage_json(stdout)
            elif stdout:
                parsed = _parse_agy_usage_text(stdout)
                primary = parsed[0] if parsed else None
            if not primary:
                raise ValueError("agy 未返回可用额度数据")
            return {
                "program": "Antigravity / Gemini",
                "available": True,
                "source": "agy_cli_usage",
                "agy_cli": agy_cli,
                "desktop_app": desktop_app,
                "plan_type": "Antigravity",
                "buckets": parsed,
                "primary": primary,
                "secondary": secondary,
                "raw_output": stdout[:1200],
                "fetched_at": _now_iso(),
                "from_cache": False,
            }
        except Exception as exc:
            cli_err = str(exc)
    else:
        cli_err = "未检测到本机 agy CLI"

    manual = None
    if AGY_QUOTA_MANUAL.exists():
        try:
            manual = json.loads(AGY_QUOTA_MANUAL.read_text(encoding="utf-8"))
        except Exception:
            manual = None

    if isinstance(manual, dict) and manual:
        resets_in = None
        if manual.get("resets_at_local"):
            for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
                try:
                    dt = datetime.strptime(manual["resets_at_local"], fmt)
                    resets_in = _format_duration_seconds(dt.timestamp() - time.time())
                    break
                except ValueError:
                    continue
        return {
            "program": "Antigravity / Gemini",
            "available": True,
            "source": "manual_snapshot",
            "error": cli_err,
            "agy_cli": agy_cli,
            "desktop_app": desktop_app,
            "plan_type": manual.get("plan", "Antigravity"),
            "primary": {
                "label": f"{manual.get('model_group', 'Gemini')} · {manual.get('window_label', '当前窗口')}",
                "used_percent": manual.get("used_percent"),
                "remaining_percent": manual.get("remaining_percent"),
                "resets_at_local": manual.get("resets_at_local") or None,
                "resets_in": resets_in,
            },
            "calibrated_at": manual.get("calibrated_at"),
            "note": manual.get("note", ""),
            "install_agy_hint": "irm https://antigravity.google/cli/install.ps1 | iex",
            "fetched_at": _now_iso(),
            "from_cache": False,
        }

    return {
        "program": "Antigravity / Gemini",
        "available": False,
        "source": "agy_cli_usage" if agy_cli else "desktop_only_no_agy_cli",
        "agy_cli": agy_cli,
        "desktop_app": desktop_app,
        "primary": None,
        "error": cli_err,
        "hint": "请稍后重试 agy usage，或使用手动校准。" if agy_cli else (
            "本机已安装桌面版 Antigravity.exe，但未安装官方命令行工具 agy CLI。"
            "方式 1（自动实时读取）：在 PowerShell 运行 `irm https://antigravity.google/cli/install.ps1 | iex` 安装 agy 后本看板将自动调用 `agy usage`；"
            "方式 2（立即可用）：在 Antigravity 客户端 `Settings > Models & Usage` 查看后，点击下方“同步校准额度”或执行 `gcaris quota-set-agy`。"
        ),
        "install_agy_hint": "irm https://antigravity.google/cli/install.ps1 | iex",
        "fetched_at": _now_iso(),
        "from_cache": False,
    }


def get_cached_quotas_fast() -> dict[str, Any]:
    """Zero-subprocess read of last known disk quota caches (<2ms) for instant UI warm-up."""
    codex = _read_cache(CODEX_QUOTA_CACHE, 86400 * 7) or {
        "program": "ChatGPT / Codex",
        "available": False,
        "source": "warming_up",
        "primary": None,
        "secondary": None,
    }
    agy = _read_cache(AGY_QUOTA_CACHE, 86400 * 7) or {
        "program": "Antigravity / Gemini",
        "available": False,
        "source": "warming_up",
        "primary": None,
        "secondary": None,
    }
    return {
        "updated_at": _now_iso(),
        "codex": codex,
        "antigravity": agy,
    }


def get_all_quotas(force_refresh: bool = False) -> dict[str, Any]:
    def fetch() -> dict[str, Any]:
        return {
            "updated_at": _now_iso(),
            "codex": get_codex_quota(force_refresh=force_refresh),
            "antigravity": get_antigravity_quota(force_refresh=force_refresh),
        }

    # A second click during the agy leg must not start another Codex request.
    return _single_flight("all-forced", fetch) if force_refresh else fetch()
