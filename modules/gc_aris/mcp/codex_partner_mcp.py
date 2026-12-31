"""Zero-dependency Stdio MCP Server exposing local GC-ARIS Codex operations.

Register in ~/.gemini/config/mcp_config.json (see mcp/mcp_config.example.json) if you want
Antigravity to invoke Codex stages directly as native MCP tools.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CLI_PATH = ROOT_DIR / "core" / "cli.py"

TOOLS = [
    {
        "name": "gcaris_doctor",
        "description": "Check local Codex CLI availability, login status, and configured profiles.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "gcaris_status",
        "description": "Read the JSON state machine of a GC-ARIS research project.",
        "inputSchema": {
            "type": "object",
            "required": ["slug"],
            "properties": {"slug": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "gcaris_codex_run",
        "description": "Run a Codex stage (data_codex, experiments, or review) via local codex exec.",
        "inputSchema": {
            "type": "object",
            "required": ["slug", "stage_key"],
            "properties": {
                "slug": {"type": "string"},
                "stage_key": {"type": "string", "enum": ["data_codex", "experiments", "review"]},
                "extra": {"type": "string"},
                "model": {"type": "string"},
                "resume": {"type": "boolean"},
                "fresh": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "gcaris_audit",
        "description": "Run static Evidence-to-Claim and experiment anchor audit on a project.",
        "inputSchema": {
            "type": "object",
            "required": ["slug"],
            "properties": {"slug": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "gcaris_quota",
        "description": "Fetch live remaining quotas for both local Codex/ChatGPT and Antigravity/Gemini.",
        "inputSchema": {
            "type": "object",
            "properties": {"refresh": {"type": "boolean"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "gcaris_monitor",
        "description": "Inspect live Dual-Harness (Antigravity + Codex) reply progress and quotas.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "refresh_quota": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "gcaris_launch_harnesses",
        "description": "Ensure Antigravity and/or Codex local desktop harnesses are running.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "enum": ["both", "antigravity", "codex"]},
            },
            "additionalProperties": False,
        },
    },
]


def _call_cli(args: list[str]) -> str:
    kwargs: dict[str, Any] = {}
    if sys.platform == "win32":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        kwargs["startupinfo"] = si
    proc = subprocess.run(
        [sys.executable, str(CLI_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT_DIR),
        **kwargs,
    )
    out = proc.stdout.strip()
    err = proc.stderr.strip()
    if proc.returncode != 0 and not out:
        return json.dumps({"ok": False, "returncode": proc.returncode, "stderr": err}, ensure_ascii=False)
    return out or err


def _handle_tool_call(name: str, arguments: dict[str, Any]) -> str:
    if name == "gcaris_doctor":
        return _call_cli(["doctor"])
    if name == "gcaris_status":
        return _call_cli(["status", str(arguments["slug"])])
    if name == "gcaris_audit":
        return _call_cli(["audit", str(arguments["slug"])])
    if name == "gcaris_quota":
        cmd = ["quota"]
        if arguments.get("refresh"):
            cmd.append("--refresh")
        return _call_cli(cmd)
    if name == "gcaris_monitor":
        cmd = ["monitor"]
        if arguments.get("slug"):
            cmd.append(str(arguments["slug"]))
        if arguments.get("refresh_quota"):
            cmd.append("--refresh-quota")
        return _call_cli(cmd)
    if name == "gcaris_launch_harnesses":
        return _call_cli(["launch-harnesses", "--target", str(arguments.get("target") or "both")])
    if name == "gcaris_codex_run":
        cmd = ["codex-run", str(arguments["slug"]), str(arguments["stage_key"])]
        if arguments.get("extra"):
            cmd.extend(["--extra", str(arguments["extra"])])
        if arguments.get("model"):
            cmd.extend(["--model", str(arguments["model"])])
        if arguments.get("resume"):
            cmd.append("--resume")
        if arguments.get("fresh"):
            cmd.append("--fresh")
        return _call_cli(cmd)
    raise ValueError(f"Unknown tool: {name}")


def _send(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        if method == "initialize":
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "gcaris-codex-partner", "version": "0.1.0"},
                    },
                }
            )
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            try:
                text = _handle_tool_call(params.get("name", ""), params.get("arguments") or {})
                _send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": text}], "isError": False},
                    }
                )
            except Exception as exc:
                _send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True},
                    }
                )
        elif req_id is not None:
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            )


if __name__ == "__main__":
    main()
