# infrastructure/config.py
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


def _read_config_file() -> dict:
    # config.json в корне проекта (рядом с game/)
    candidates = [
        Path("config.json"),
        Path(__file__).resolve().parent.parent / "config.json",
    ]
    for p in candidates:
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return {}
    return {}


@dataclass
class AppConfig:
    sessions_root: Path
    secret_key: str
    admin_token: str
    static_dir: Path

    @classmethod
    def from_env(cls) -> "AppConfig":
        file_cfg = _read_config_file()
        base = Path(__file__).resolve().parent.parent

        root = os.environ.get("COSMIC_SESSIONS_ROOT") or file_cfg.get("sessions_root")
        if not root:
            root = "./sessions"
        root_path = Path(root)
        if not root_path.is_absolute():
            root_path = (base / root_path).resolve()

        secret = os.environ.get("COSMIC_SECRET")
        if not secret:
            import secrets as _secrets
            secret = _secrets.token_hex(32)

        admin = os.environ.get("COSMIC_ADMIN_TOKEN", "admin")
        static_env = os.environ.get("COSMIC_STATIC_DIR", "./static") or "./static"
        static = Path(static_env)
        if not static.is_absolute():
            static = (base / static).resolve()
        return cls(
            sessions_root=root_path,
            secret_key=secret,
            admin_token=admin,
            static_dir=static,
        )
