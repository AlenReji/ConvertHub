#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
root="$(pwd)"
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/converthub.desktop <<DESKTOP
[Desktop Entry]
Name=ConvertHub
Comment=Offline file conversion
Exec=bash "$root/start.sh"
Icon=$root/logo.png
Terminal=true
Type=Application
Categories=Office;Utility;
DESKTOP
echo "ConvertHub is available in the applications menu."
