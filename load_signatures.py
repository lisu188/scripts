#!/usr/bin/env python3

import os
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

import requests


def main():
    base_url = os.environ.get("SIGNATURES_API_URL", "").strip().rstrip("/")
    if not base_url:
        raise SystemExit("Set SIGNATURES_API_URL to the signatures service HTTPS base URL.")

    parsed = urlparse(base_url)
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit("SIGNATURES_API_URL must use HTTPS except for localhost.")

    output_dir = Path(os.environ.get("SIGNATURES_OUTPUT_DIR", "data")).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    response = session.get(f"{base_url}/api/signatures/list", timeout=30)
    response.raise_for_status()

    for signature_id in response.json():
        signature_id = str(signature_id)
        if not re.fullmatch(r"[A-Za-z0-9._-]+", signature_id):
            raise ValueError(f"Invalid signature ID: {signature_id!r}")

        response = session.get(
            f"{base_url}/api/signatures",
            params={"id": signature_id},
            timeout=30,
        )
        response.raise_for_status()

        with ZipFile(BytesIO(response.content)) as archive:
            members = [
                member
                for member in archive.infolist()
                if not member.is_dir() and member.filename.lower().endswith(".json")
            ]
            if not members:
                raise ValueError(f"No JSON entry found for signature {signature_id}.")
            (output_dir / f"{signature_id}.json").write_bytes(archive.read(members[0]))


if __name__ == "__main__":
    main()
