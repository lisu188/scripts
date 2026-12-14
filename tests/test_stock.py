import json

import pytest

from stock import load_config


def test_load_config_reads_selected_local_file(tmp_path, monkeypatch):
    config_path = tmp_path / "portfolio.json"
    expected = {"stocks": {"EXAMPLE": 2}, "start": 100.0, "free": 50.0}
    config_path.write_text(json.dumps(expected), encoding="utf-8")
    monkeypatch.setenv("STOCK_CONFIG", str(config_path))

    assert load_config() == expected


def test_load_config_requires_local_file(tmp_path, monkeypatch):
    monkeypatch.setenv("STOCK_CONFIG", str(tmp_path / "missing.json"))

    with pytest.raises(SystemExit, match="Stock configuration not found"):
        load_config()
