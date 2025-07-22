import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import types

import metrics


def test_get_user_prs(monkeypatch):
    outputs = [
        types.SimpleNamespace(returncode=0, stdout='{"items": [{"number": 1}, {"number": 2}]}', stderr=''),
        types.SimpleNamespace(returncode=0, stdout='{"items": []}', stderr=''),
    ]
    def fake_run(cmd, capture_output=True, text=True):
        return outputs.pop(0)
    monkeypatch.setattr(metrics.subprocess, 'run', fake_run)
    prs = metrics.get_user_prs('o', 'r', 'u')
    assert prs == [1, 2]


def test_get_pr_comment_count(monkeypatch):
    result = types.SimpleNamespace(returncode=0, stdout='{"comments":3,"review_comments":2}', stderr='')
    monkeypatch.setattr(metrics.subprocess, 'run', lambda *a, **k: result)
    count = metrics.get_pr_comment_count('o', 'r', 5)
    assert count == 5


def test_process_user(monkeypatch, capsys):
    monkeypatch.setattr(metrics, 'get_user_prs', lambda *a, **k: [1, 2])
    monkeypatch.setattr(metrics, 'get_pr_comment_count', lambda *a, **k: 4)
    metrics.process_user('o', 'r', 'u')
    out = capsys.readouterr().out
    assert 'created 2 PR(s)' in out
