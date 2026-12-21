#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
dest=$PWD/bin
mkdir -p "$dest"
tmp=$(mktemp -d)
meson setup "$tmp/lock" lock -Dman-pages=disabled -Dgdk-pixbuf=disabled -Dpam=enabled --buildtype=release
ninja -C "$tmp/lock"
install -m755 "$tmp/lock/swaylock" "$dest/foxlock-bin"
xml=framework/input-method-unstable-v2.xml
wayland-scanner client-header "$xml" "$tmp/ime.h"
wayland-scanner private-code "$xml" "$tmp/ime.c"
gcc -O2 -I"$tmp" framework/ime.c "$tmp/ime.c" -lwayland-client -o "$dest/foxim"
xml=framework/virtual-keyboard-unstable-v1.xml
wayland-scanner client-header "$xml" "$tmp/vk.h"
wayland-scanner private-code "$xml" "$tmp/vk.c"
gcc -O2 -I"$tmp" framework/keys.c "$tmp/vk.c" -lwayland-client -lxkbcommon -o "$dest/foxkeys"
xml=/usr/share/wayland-protocols/staging/ext-idle-notify/ext-idle-notify-v1.xml
wayland-scanner client-header "$xml" "$tmp/idle.h"
wayland-scanner private-code "$xml" "$tmp/idle.c"
gcc -O2 -I"$tmp" framework/idle.c "$tmp/idle.c" -lwayland-client -o "$dest/foxidle"
