# infrastructure/config.py
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


@dataclass
class AppConfig:
    sessions_root: Path
    secret_key: str
    admin_token: str
    static_dir: Path

    @classmethod
    def from_env(cls) -> "AppConfig":
        root = Path(_env("COSMIC_SESSIONS_ROOT", "./sessions") or "./sessions")
        secret = _env("COSMIC_SECRET")
        if not secret:
            # Для преальфы: генерируем и пишем в лог (см. api/app.py)
            import secrets as _secrets
            secret = _secrets.token_hex(32)
        admin = _env("COSMIC_ADMIN_TOKEN", "admin")
        static = Path(_env("COSMIC_STATIC_DIR", "./static") or "./static")
        return cls(
            sessions_root=root,
            secret_key=secret,
            admin_token=admin,
            static_dir=static,
        )