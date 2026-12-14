import ipaddress
import subprocess

from get_pi_address import check_host


def test_host_discovery_uses_key_based_ssh(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = check_host(ipaddress.ip_address("192.0.2.10"), "pi")

    assert result == "192.0.2.10"
    assert calls[0][0][0] == "ping"
    assert calls[1][0][0] == "ssh"
    assert "BatchMode=yes" in calls[1][0]
    assert all("sshpass" not in str(args) for args, _ in calls)
