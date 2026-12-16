# domain/letter_allocator.py
from __future__ import annotations

from domain.errors import NoFreeLetterAvailable
from domain.game_rules import GameRules


class PlayerLetterAllocator:
    """
    Выдаёт игрокам буквы последовательно: A..Z, затем a..z.
    Использованные буквы хранит вызывающая сторона (Session.used_letters),
    чтобы аллокатор оставался без состояния.
    """

    def __init__(self, alphabet: str = GameRules.PLAYER_LETTERS):
        self._alphabet = alphabet

    def next_letter(self, used_letters: list[str]) -> str:
        used = set(used_letters)
        for letter in self._alphabet:
            if letter not in used:
                return letter
        raise NoFreeLetterAvailable()