"""Configuration loading and local Codex CLI auto-discovery."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
PROMPTS_DIR = ROOT_DIR / "prompts"
SCHEMAS_DIR = ROOT_DIR / "schemas"
PROJECTS_DIR = ROOT_DIR / "projects"


def load_yaml(path: Path) -> dict[str, Any]:
    import yaml

    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_pipeline_config(config_path: Path | None = None) -> dict[str, Any]:
    target = config_path or (CONFIG_DIR / "pipeline.yaml")
    return load_yaml(target)


def load_profile(profile_name: str) -> dict[str, Any]:
    profile_path = CONFIG_DIR / "profiles" / f"{profile_name}.yaml"
    if not profile_path.exists():
        available = list_profiles()
        raise FileNotFoundError(
            f"Profile '{profile_name}' not found at {profile_path}. Available: {available}"
        )
    return load_yaml(profile_path)


def list_profiles() -> list[str]:
    profiles_dir = CONFIG_DIR / "profiles"
    if not profiles_dir.exists():
        return []
    return sorted(p.stem for p in profiles_dir.glob("*.yaml"))


def discover_codex_executable(explicit_path: str | None = None) -> Path | None:
    """Locate local codex CLI binary across explicit config, env, PATH, and Desktop app."""
    candidates: list[Path] = []

    if explicit_path:
        p = Path(explicit_path).expanduser()
        if p.exists():
            return p

    env_bin = os.environ.get("GCARIS_CODEX_BIN")
    if env_bin:
        p = Path(env_bin).expanduser()
        if p.exists():
            return p

    which_bin = shutil.which("codex")
    if which_bin:
        return Path(which_bin)

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        codex_bin_root = Path(local_app_data) / "OpenAI" / "Codex" / "bin"
        if codex_bin_root.exists():
            found = list(codex_bin_root.rglob("codex.exe"))
            found.sort(key=lambda item: item.stat().st_mtime, reverse=True)
            candidates.extend(found)

    app_data = os.environ.get("APPDATA")
    if app_data:
        for name in ("codex.cmd", "codex.exe", "codex.ps1"):
            npm_candidate = Path(app_data) / "npm" / name
            if npm_candidate.exists():
                candidates.append(npm_candidate)

    return candidates[0] if candidates else None


def get_stage_config(pipeline: dict[str, Any], stage_id: str) -> dict[str, Any]:
    for stage in pipeline.get("stages", []):
        if stage.get("id") == stage_id:
            return stage
    raise KeyError(f"Unknown stage '{stage_id}' in pipeline.yaml")
