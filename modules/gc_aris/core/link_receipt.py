"""Read-only evidence for a registered controller's shared-folder check."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path


def _read(path):
    if path.is_symlink() or path.stat().st_size > 65536:
        raise ValueError(path.name)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _receipt(folder, lead, partner, worker):
    meta = folder / "00_meta"
    link = meta / "link"
    if any(p.is_symlink() for p in (meta, link, meta / "codex_runs")):
        raise ValueError("unexpected link")
    record = _read(link / "05_verified.json")
    info = _read(link / "00_controller.json")
    if (Path(info["shared_folder"]) != folder
            or (lead, partner, worker) != (info["codex_thread_id"], info["antigravity_conversation_id"], info["bridge_session_id"])
            or (lead, partner, worker) != (record["controller"], record["partner"], record["bridge"])):
        raise ValueError("binding")
    result = info["bridge_result"]
    if not re.fullmatch(r"link_check_\d{8}_\d{6}_last\.txt", result):
        raise ValueError("result name")
    digests = {el["file"]: el["sha256"] for el in record["files"]}
    items = []
    for key in ["link/01_ping.json", "link/02_pong.json", "link/03_ack.json", "link/04_confirm.json", "codex_runs/" + result]:
        f = meta / key
        if f.is_symlink() or f.stat().st_size > 65536:
            raise ValueError(key)
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != digests[key]:
            raise ValueError(key)
        items.append(json.loads(data.decode("utf-8-sig")))
    ping, pong, ack, confirm, original = items
    if not (ping["round"] == pong["round"] == ack["round"] == confirm["round"] == record["round"]
            and ping["challenge"] == pong["challenge"] == record["challenge"]
            and pong["ag"] == ack["ack"] == confirm["ack"] == record["gemini"]
            and ack["cx"] == confirm["cx"] == record["codex"] and ack["cx"] != ack["ack"]
            and ack == original and ack["match"] is True and confirm["confirmed"] is True):
        raise ValueError("receipt mismatch")
    return dict(ok=True, batch=ping["round"], ping=ping["challenge"], ag=pong["ag"], cx=ack["cx"],
                confirmed=datetime.fromisoformat(record["confirmed_at"]).strftime("%Y-%m-%d %H:%M:%S"))


def bind_shared_receipts(projects, agy, codex, pairs):
    """Explicitly registered pairs take precedence over name guesses and an old session cwd."""
    bound = set()
    for item in projects:
        p = item["project"]
        sessions = p.get("codex_sessions") or {}
        lead, worker = sessions.get("controller"), sessions.get("link_check")
        partner = p.get("antigravity_conversation_id")
        if not (lead and partner and worker and p.get("shared_folder")):
            continue
        folder = Path(p["shared_folder"])
        for sid in (lead, worker):
            bound.add(("antigravity:" + str(partner), "codex:" + str(sid)))
        try:
            test = _receipt(folder, lead, partner, worker)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            test = {"ok": False}
        test["folder"] = str(folder / "00_meta" / "link")
        for rows, field, target, key in ((agy, "conversation_id", partner, "gemini"), (codex, "session_id", lead, "controller")):
            session = next((s for s in rows if s.get(field) == target), None)
            test[key] = (session or {}).get("state_label") or "无近期状态"
            if session:
                session.update(is_collaborative=True, priority="P0", collab_project_name=p["slug"])
        item["link_receipt"] = test
        if p.get("current_stage") == "maintenance":
            item["progress"]["maintenance_note"] = (
                "已核验双方的文件回执，论文尚未启动" if test["ok"] else "联通记录校验未通过，请检查回执文件"
            )
    return [pair for pair in pairs if (pair.get("antigravity_key"), pair.get("codex_key")) not in bound]

