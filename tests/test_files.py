import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from files import to_eng

@pytest.mark.parametrize('size,expected', [
    (0, '0B'),
    (999, '999B'),
    (1000, '1KB'),
    (1_234_567, '1MB'),
    (2_000_000_000, '2GB'),
])
def test_to_eng(size, expected):
    assert to_eng(size) == expected
