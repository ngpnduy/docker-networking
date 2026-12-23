#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -s)" == Linux ]] || { echo 'Run inside Ubuntu, not macOS.'; exit 1; }
source /etc/os-release
[[ "$ID" == ubuntu ]] || { echo 'This installer targets Ubuntu.'; exit 1; }
sudo apt-get update
sudo apt-get install -y ca-certificates curl openssh-server python3 make procps sysstat tcpdump
if ! command -v docker >/dev/null; then
  for pkg in docker.io docker-compose docker-compose-v2 podman-docker containerd runc; do
    if dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'install ok installed'; then
      echo "Conflicting package $pkg exists. Review Docker's Ubuntu install guide; nothing was removed." >&2
      exit 1
    fi
  done
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  arch="$(dpkg --print-architecture)"
  echo "deb [arch=$arch signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
sudo systemctl enable --now docker ssh
sudo usermod -aG docker "$(id -un)"
docker compose version
echo 'Log out and log in again to activate Docker group membership; docker access is root-equivalent.'
echo 'Existing Docker installs are kept. Compose >= 2.24.4 is recommended for !reset overrides.'
