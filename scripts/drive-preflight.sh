#!/usr/bin/env bash
# Run on enrolled Ubuntu Nexus through OCI Run Command or SSH.
# Installs distro rclone only if missing. Never prints or transfers tokens.
set -euo pipefail
if [[ $(hostname) == cloudshell* || -n ${OCI_CLOUD_SHELL:-} ]]; then
  echo 'Wrong host: run on persistent Nexus VM, not OCI Cloud Shell.' >&2; exit 2
fi
if ! getent passwd ubuntu >/dev/null || [[ ! -d /home/ubuntu/commandos ]]; then
  echo 'Expected enrolled Ubuntu runtime missing; stop.' >&2; exit 2
fi
if ! command -v apt-get >/dev/null; then
  echo 'Expected Ubuntu package manager unavailable; stop.' >&2; exit 2
fi
if ! command -v rclone >/dev/null; then
  if [[ $(id -u) -eq 0 ]]; then
    apt-get update -qq
    apt-get install -y --no-install-recommends rclone
  else
    sudo -n apt-get update -qq
    sudo -n apt-get install -y --no-install-recommends rclone
  fi
fi
if [[ $(id -u) -eq 0 ]]; then
  as_runtime=(runuser -u ubuntu --)
elif [[ $(id -un) == ubuntu ]]; then
  as_runtime=()
else
  as_runtime=(sudo -n -H -u ubuntu --)
fi
"${as_runtime[@]}" rclone version
if "${as_runtime[@]}" rclone listremotes | grep -Fxq 'commandos-drive:'; then
  echo 'COMMANDOS_DRIVE_REMOTE_EXISTS; do not overwrite'
else
  echo 'COMMANDOS_DRIVE_REMOTE_NOT_ENROLLED'
fi
echo 'COMMANDOS_DRIVE_PREFLIGHT_OK'
