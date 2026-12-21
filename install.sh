#!/bin/bash
set -Eeuo pipefail
cd "$(dirname "$0")"
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 && $(dpkg --print-architecture) == arm64 && $UID != 0 ]] || exit 2
grep -aq MT6768 /proc/device-tree/compatible || exit 3
sha256sum -c bin/SHA256SUMS
sudo scripts/foxbackup
exec > >(tee -a install.log) 2>&1
trap 'echo "Ошибка на строке $LINENO. Сеанс не переключён."' ERR
read -ra packages < installer/packages
sudo apt-get update
for p in "${packages[@]}"; do apt-cache show "$p" >/dev/null; done
apt-get -s --no-install-recommends --no-remove install "${packages[@]}" > plan.log
if grep -Eq '^Inst (linux-|grub|u-boot|flash-kernel)' plan.log; then echo "Проверьте plan.log"; exit 4; fi
sudo apt-get install --no-install-recommends --no-remove "${packages[@]}"
sudo dpkg --audit
export WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-0}
QT_QPA_PLATFORM=wayland QSG_RHI_BACKEND=opengl FOX_REQUIRE_GPU=1 bin/foxshell --test 2>&1 | tee smoke.log
grep -i 'GL renderer.*Panfrost' smoke.log
echo "Для теста выполните scripts/foxpreview"
