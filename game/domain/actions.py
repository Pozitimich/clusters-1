# domain/actions.py
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ActionDescriptor:
    """Описание доступного действия для меню."""
    kind: str                       # "build_building" | "produce_unit" | "move_unit"
    location_id: str
    type_name: str                  # "extractor" | "shipyard" | "scout"
    label: str