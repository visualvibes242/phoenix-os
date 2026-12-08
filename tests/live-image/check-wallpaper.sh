#!/bin/sh
# Vérifications statiques du fond d'écran Phoenix (sans construire l'ISO).
# Usage : sh tests/live-image/check-wallpaper.sh  (depuis la racine du dépôt)
set -u
CFG=build/live-image/config
INC=$CFG/includes.chroot
WALL=/usr/share/backgrounds/phoenix-os/phoenix-default.svg
XML=$INC/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml
fail=0
check() { if eval "$2"; then echo "OK   $1"; else echo "ÉCHEC $1"; fail=1; fi; }

check "le SVG existe dans l'image"            "[ -f '$INC$WALL' ]"
check "xfce4-desktop.xml est du XML valide"   "python3 -c 'import sys,xml.dom.minidom as m; m.parse(sys.argv[1])' '$XML'"
check "xfce4-desktop.xml pointe vers le SVG"  "grep -q 'value=\"$WALL\"' '$XML'"
check "xfce4-desktop.xml couvre les écrans VM" "grep -q 'monitorVirtual-1' '$XML'"
check "script d'initialisation : syntaxe sh"  "sh -n '$INC/usr/lib/phoenix-os/phoenix-wallpaper-init'"
check "autostart présent et lié au script"    "grep -q 'phoenix-wallpaper-init' '$INC/etc/xdg/autostart/phoenix-wallpaper-init.desktop'"
check "hook live-build : syntaxe sh"          "sh -n '$CFG/hooks/normal/0500-phoenix-wallpaper.hook.chroot'"
exit "$fail"
