#!/usr/bin/env bash
# Install recorded exact versions; never silently fall back to a newer release.
set -euo pipefail
lock="$1"
[[ "$(dpkg --print-architecture)" == amd64 ]]
source /etc/os-release
[[ "$VERSION_CODENAME" == noble ]]
mapfile -t specs < "$lock"
[[ ${#specs[@]} -gt 0 ]]
sudo apt-get update
sudo apt-get install -y "${specs[@]}"
for spec in "${specs[@]}"; do
    package="${spec%%=*}"
    expected="${spec#*=}"
    actual="$(dpkg-query -W -f='${Version}' "$package")"
    [[ "$actual" == "$expected" ]] || { printf 'Version mismatch: %s expected %s got %s\n' "$package" "$expected" "$actual"; exit 1; }
done
printf 'LOCKED_APT=PASS %s packages=%s\n' "$lock" "${#specs[@]}"
