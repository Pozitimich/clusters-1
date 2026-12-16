import pytest

from domain.errors import NoFreeLetterAvailable
from domain.letter_allocator import PlayerLetterAllocator


def test_allocates_uppercase_then_lowercase():
    alloc = PlayerLetterAllocator()
    used = []
    for _ in range(26):
        letter = alloc.next_letter(used)
        used.append(letter)
        assert letter.isupper()
    assert alloc.next_letter(used) == "a"


def test_exhausted():
    alloc = PlayerLetterAllocator(alphabet="AB")
    with pytest.raises(NoFreeLetterAvailable):
        alloc.next_letter(["A", "B"])
