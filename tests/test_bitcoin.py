import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import types
import bitcoin


def test_ema_simple():
    data = [1, 2, 3, 4, 5]
    window = 3
    alfa = 2 / (window + 1)
    expected = [0, 0, 0]
    for i in range(window, len(data)):
        numer = sum(data[i - j] * ((1 - alfa) ** j) for j in range(window))
        denom = sum((1 - alfa) ** j for j in range(window))
        expected.append(numer / denom)
    assert bitcoin.ema(data, window) == expected


def test_chart(monkeypatch):
    class FakeLine:
        def __init__(self):
            self.series = []
            self.out = None
        def add(self, label, data):
            self.series.append((label, data))
        def render_to_file(self, path):
            self.out = path
    fake_line = FakeLine()
    monkeypatch.setitem(sys.modules, 'pygal', types.SimpleNamespace(Line=lambda **kw: fake_line))
    bitcoin.chart([1, 2], [3, 4])
    assert fake_line.series == [('', [1, 2]), ('', [3, 4])]
    assert fake_line.out == 'chart.svg'
