# infrastructure/desc.md

Инфраструктурный слой: файловая система, блокировки, атомарная запись, пароли, сериализация, конфиг.

## Файлы

- **atomic_writer.py** — `atomic_write_json` и `read_json`.
- **file_lock.py** — `exclusive_lock`: POSIX `fcntl`, Windows `msvcrt`.
- **password.py** — `hash_password` / `verify_password` (sha256 + соль).
- **config.py** — `AppConfig`: `sessions_root`, `secret_key`, `admin_token`, `static_dir`; чтение из env.
- **serialization.py** — `to_dict`/`from_dict` для `Player`, `Session`, `GameMap` (включая `reserve`), `Location`, `Building`, `Unit`. `session_to_dict` не пишет `players`; `session_from_dict` принимает `players` отдельно.
- **serialization_config.py** — сериализация `SessionConfig` (включая `spawn_mode`).
- **repositories/** — JSON-репозитории (см. отдельный md).
