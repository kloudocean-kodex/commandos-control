#!/usr/bin/env bash
# OCI Run Command / SSH on enrolled Ubuntu Nexus. No secret output.
set -euo pipefail
if [[ $(hostname) == cloudshell* || -n ${OCI_CLOUD_SHELL:-} ]]; then
  echo WRONG_HOST; exit 2
fi
if ! getent passwd ubuntu >/dev/null; then
  echo UBUNTU_ACCOUNT_MISSING; exit 2
fi
if [[ $(id -u) -eq 0 ]]; then
  admin=()
else
  if ! sudo -n true; then echo EXISTING_ADMIN_ACCESS_UNAVAILABLE; exit 2; fi
  admin=(sudo -n)
fi
home=$(getent passwd ubuntu | cut -d: -f6)
if ! "${admin[@]}" test -d "$home/commandos"; then
  echo EXPECTED_RUNTIME_DIRECTORY_NOT_FOUND_WITH_ADMIN_ACCESS; exit 2
fi
if ! command -v apt-get >/dev/null; then
  echo EXPECTED_PACKAGE_MANAGER_MISSING; exit 2
fi
if ! command -v rclone >/dev/null; then
  "${admin[@]}" apt-get update -qq
  "${admin[@]}" apt-get install -y --no-install-recommends rclone
fi
if [[ $(id -un) == ubuntu ]]; then
  as_runtime=()
elif [[ $(id -u) -eq 0 ]]; then
  as_runtime=(runuser -u ubuntu --)
else
  as_runtime=(sudo -n -H -u ubuntu --)
fi
"${as_runtime[@]}" rclone version
remotes=$("${as_runtime[@]}" rclone listremotes)
if grep -Fxq 'commandos-drive:' <<< "$remotes"; then
  echo COMMANDOS_DRIVE_REMOTE_EXISTS
else
  echo COMMANDOS_DRIVE_REMOTE_NOT_ENROLLED
fi
echo COMMANDOS_DRIVE_PREFLIGHT_OK
