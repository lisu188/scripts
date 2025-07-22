import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from flatten_subtitles import replace


def test_replace_basic():
    assert replace('zażółć gęślą jaźń') == 'zazolc gesla jazn'
    assert replace('Zażółć Gęślą Jaźń') == 'Zazolc Gesla Jazn'
