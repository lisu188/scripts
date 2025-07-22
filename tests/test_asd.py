import os
import types

# Load asd functions without executing the infinite loop

def load_asd():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'asd.py')
    source = open(path).read()
    source = source.split("screen_width")[0]
    source = source.split('while True:')[0]
    module = types.ModuleType('asd')
    exec(source, module.__dict__)
    return module

asd = load_asd()


def test_get_screen_size(monkeypatch):
    fake_user32 = types.SimpleNamespace(
        SetProcessDPIAware=lambda: None,
        GetSystemMetrics=lambda n: {0: 800, 1: 600}[n],
    )
    monkeypatch.setattr(asd.ctypes, 'windll', types.SimpleNamespace(user32=fake_user32), raising=False)
    assert asd.get_screen_size() == (800, 600)


def test_smooth_move_mouse(monkeypatch):
    calls = []
    monkeypatch.setattr(asd, 'move_mouse', lambda x, y: calls.append((x, y)))
    monkeypatch.setattr(asd.time, 'sleep', lambda x: None)
    monkeypatch.setattr(asd.random, 'randint', lambda a, b: 0)
    asd.smooth_move_mouse(0, 0, 10, 10, steps=5, duration=1)
    assert len(calls) == 6
