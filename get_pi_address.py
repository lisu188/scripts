#!/usr/bin/env python3

import ipaddress
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor


def check_host(address, ssh_user):
    ping = subprocess.run(
        ["ping", "-c", "1", "-W", "1", str(address)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if ping.returncode:
        return None

    try:
        ssh = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "-o",
                "ConnectTimeout=2",
                "-o",
                "StrictHostKeyChecking=accept-new",
                f"{ssh_user}@{address}",
                "true",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=4,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None

    return str(address) if ssh.returncode == 0 else None


def main():
    network_value = os.environ.get("PI_NETWORK", "").strip()
    if not network_value:
        raise SystemExit("Set PI_NETWORK, for example 192.168.0.0/24.")

    ssh_user = os.environ.get("PI_SSH_USER", "pi").strip()
    if not ssh_user:
        raise SystemExit("PI_SSH_USER cannot be empty.")

    workers = int(os.environ.get("PI_SCAN_WORKERS", "32"))
    if not 1 <= workers <= 128:
        raise SystemExit("PI_SCAN_WORKERS must be between 1 and 128.")

    for executable in ("ping", "ssh"):
        if not shutil.which(executable):
            raise SystemExit(f"Required executable not found: {executable}")

    addresses = ipaddress.ip_network(network_value, strict=False).hosts()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for result in executor.map(lambda address: check_host(address, ssh_user), addresses):
            if result:
                print(result)


if __name__ == "__main__":
    main()
