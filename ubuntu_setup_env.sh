#!/usr/bin/env bash
set -euo pipefail

SSHD_PORT="${SSHD_PORT:-2222}"
PASSWORD_AUTHENTICATION="${SSHD_PASSWORD_AUTHENTICATION:-no}"
SSHD_FILE="/etc/ssh/sshd_config"
SUDOERS_FILE="/etc/sudoers.d/sshd-restart"

[[ "$SSHD_PORT" =~ ^[0-9]+$ ]] && ((SSHD_PORT >= 1 && SSHD_PORT <= 65535)) || {
  printf '%s\n' "SSHD_PORT must be between 1 and 65535." >&2
  exit 1
}
[[ "$PASSWORD_AUTHENTICATION" == "yes" || "$PASSWORD_AUTHENTICATION" == "no" ]] || {
  printf '%s\n' "SSHD_PASSWORD_AUTHENTICATION must be yes or no." >&2
  exit 1
}

sudo apt-get update
sudo apt-get install -y openssh-server

sudo cp "$SSHD_FILE" "${SSHD_FILE}.$(date '+%Y-%m-%d_%H-%M-%S').bak"
sudo sed -i -E '/^(#?Port|#?UsePrivilegeSeparation|#?PasswordAuthentication|#?PubkeyAuthentication) /d' "$SSHD_FILE"

sudo tee -a "$SSHD_FILE" >/dev/null <<EOF
# Managed by ubuntu_setup_env.sh
Port $SSHD_PORT
PasswordAuthentication $PASSWORD_AUTHENTICATION
PubkeyAuthentication yes
EOF

sudo sshd -t
sudo service ssh restart

sudo tee "$SUDOERS_FILE" >/dev/null <<'EOF'
%sudo ALL=(ALL) NOPASSWD: /usr/sbin/service ssh restart
EOF
sudo chmod 0440 "$SUDOERS_FILE"
sudo visudo -cf "$SUDOERS_FILE"

if ! grep -q "SSH_AUTOSTART_MANAGED" "$HOME/.bashrc"; then
  cat <<'EOF' >> "$HOME/.bashrc"
# SSH_AUTOSTART_MANAGED
if ! service ssh status >/dev/null 2>&1; then
  sudo service ssh restart
fi
EOF
fi

printf '\nSSH server parameters (%s):\n' "$SSHD_FILE"
printf 'Port %s\n' "$SSHD_PORT"
printf 'PasswordAuthentication %s\n' "$PASSWORD_AUTHENTICATION"
printf '%s\n' "Public-key authentication is enabled."
