#!/usr/bin/env bash
set -euo pipefail

mapfile -t addresses < <(python3 ./get_pi_address.py)
if (("${#addresses[@]}" == 0)); then
  printf '%s\n' "No Raspberry Pi reachable with the configured SSH key." >&2
  exit 1
fi

exec ssh -o BatchMode=yes -o ConnectTimeout=2 "${PI_SSH_USER:-pi}@${addresses[0]}"
