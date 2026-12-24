#!/usr/bin/env bash
set -euo pipefail

cd "$HOME"

sudo dnf upgrade -y

FEDORA_RELEASE="$(rpm -E %fedora)"
sudo dnf install -y "https://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-${FEDORA_RELEASE}.noarch.rpm"
sudo dnf install -y python-devel python3-devel gcc-c++ "boost*" "SDL*" git xrdp
sudo dnf install -y "https://download.teamviewer.com/download/linux/teamviewer.x86_64.rpm"
sudo dnf install -y redhat-rpm-config ffmpeg-devel jsoncpp-devel cmake

sudo tee /etc/yum.repos.d/google-chrome.repo >/dev/null <<'EOF'
[google-chrome]
name=google-chrome - $basearch
baseurl=https://dl.google.com/linux/chrome/rpm/stable/$basearch
enabled=1
gpgcheck=1
gpgkey=https://dl.google.com/linux/linux_signing_key.pub
EOF

sudo dnf install -y google-chrome-stable
sudo dnf clean all

git config --global credential.helper cache
if [[ -n "${GIT_USER_NAME:-}" ]]; then
  git config --global user.name "$GIT_USER_NAME"
fi
if [[ -n "${GIT_USER_EMAIL:-}" ]]; then
  git config --global user.email "$GIT_USER_EMAIL"
fi
git config --global push.default simple
git config --global core.eol lf
git config --global core.autocrlf input
git config --global core.excludesfile "$HOME/.gitignore"

if [[ -n "${AUTOLOGIN_USER:-}" ]]; then
  [[ "$AUTOLOGIN_USER" =~ ^[a-z_][a-z0-9_-]*[$]?$ ]] || {
    printf '%s\n' "AUTOLOGIN_USER contains invalid characters." >&2
    exit 1
  }
  sudo sed -i '/^#\?autologin-user=/d' /etc/lightdm/lightdm.conf
  printf 'autologin-user=%s\n' "$AUTOLOGIN_USER" | sudo tee -a /etc/lightdm/lightdm.conf >/dev/null
  sudo sed -i 's/^#autologin-user-timeout=.*/autologin-user-timeout=0/' /etc/lightdm/lightdm.conf
fi

sudo sed -i 's/^#user-session=.*/user-session=mate/' /etc/lightdm/lightdm.conf

sudo systemctl enable --now xrdp.service
sudo systemctl enable --now xrdp-sesman.service
sudo systemctl enable --now sshd.service

sudo hostnamectl set-hostname --static fedora
