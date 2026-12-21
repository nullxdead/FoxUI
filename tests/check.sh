#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
sha256sum -c bin/SHA256SUMS
for s in scripts/fox{,direct,session,backup,pill,keyboard,volume,shot} install.sh; do bash -n "$s"; done
python3 -c 'import ast,glob; [ast.parse(open(f).read()) for f in glob.glob("framework/*.py")+glob.glob("apps/*.py")+["scripts/foxdesk","scripts/foxrotate","scripts/foxkey"]+["scripts/foxlaunch","scripts/foxupdate","scripts/foxwallpapers","drivers/adapt.py"]]'
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software bin/foxshell --test
