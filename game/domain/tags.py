from __future__ import annotations

from typing import Any

TAG_LOGISTICS_CENTER = "logistics_center"
TAG_GATE = "gate"
TAG_INCOME_SOURCE = "income_source"
TAG_EXTRACTOR = "extractor"
TAG_CAN_PRODUCE = "can_produce"
TAG_MOVABLE = "movable"
TAG_CAN_FIGHT = "can_fight"
TAG_HUB = "hub"
TAG_STAR = "star"

# Идентичность (тип) — это ключ в defaults.json, а не тег.
# Ниже — только теги поведения (класс B).


def tags_for(stats: dict[str, Any]) -> list[str]:
    return list(stats.get("tags", []))


def has_tag(stats: dict[str, Any], tag: str) -> bool:
    return tag in stats.get("tags", [])
