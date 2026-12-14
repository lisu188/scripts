import os
import sys
import runpy

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import flatten_subtitles


def test_integration(tmp_path, monkeypatch):
    txt = tmp_path / 'a.txt'
    txt.write_text('Zażółć', encoding='utf-8')
    monkeypatch.setattr('builtins.input', lambda *args: '')
    monkeypatch.setattr(sys, 'argv', ['flatten_subtitles.py', str(tmp_path)])
    runpy.run_module('flatten_subtitles', run_name='__main__')
    assert not txt.exists()
    srt = tmp_path / 'a.srt'
    assert srt.exists()
    assert srt.read_text(encoding='utf-8') == 'Zazolc'
