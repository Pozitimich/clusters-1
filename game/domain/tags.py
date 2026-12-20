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
TAG_LOGISTICS_ZONE_BUILD = "logistics_zone_build"

# Идентичность (тип) — это ключ в defaults.json, а не тег.
# Ниже — только теги поведения (класс B).


def tags_for(stats: dict[str, Any]) -> list[str]:
    return list(stats.get("tags", []))


def has_tag(stats: dict[str, Any], tag: str) -> bool:
    return tag in stats.get("tags", [])


def expand_names(names, groups: dict[str, list[str]] | None) -> list[str]:
    """Развернуть имена: если имя — ключ группы, заменить на её теги."""
    out: list[str] = []
    for n in names or []:
        if groups and n in groups:
            out.extend(groups[n])
        else:
            out.append(n)
    return out
