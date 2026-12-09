#!/bin/sh
# Vérifications statiques du dock et des icônes Phoenix (sans construire l'ISO).
# Usage : sh tests/live-image/check-dock.sh  (depuis la racine du dépôt)
set -u
CFG=build/live-image/config
INC=$CFG/includes.chroot
PANEL=$INC/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml
DOCK=$INC/etc/skel/.config/xfce4/panel/docklike-7.rc
ICONS=$INC/usr/share/icons/Phoenix
PKGS=$CFG/package-lists
fail=0
ok()  { echo "OK   $1"; }
ko()  { echo "ÉCHEC $1"; fail=1; }
check() { if eval "$2"; then ok "$1"; else ko "$1"; fi; }

check "xfce4-panel.xml est du XML valide" "python3 -c 'import sys,xml.dom.minidom as m; m.parse(sys.argv[1])' '$PANEL'"
check "les deux panneaux utilisent un fond de couleur (pas none)" "[ \$(grep -c 'name=\"background-style\" type=\"uint\" value=\"1\"' '$PANEL') -eq 2 ]"
check "les deux panneaux utilisent la surface Phoenix opaque" "[ \$(grep -c 'name=\"background-rgba\" type=\"array\"' '$PANEL') -eq 2 ] && [ \$(grep -c 'value=\"1.000000\"' '$PANEL') -eq 2 ]"
check "les séparateurs transparents encadrent les deux panneaux" "grep -q 'value=\"10\"' '$PANEL' && grep -q 'value=\"11\"' '$PANEL' && grep -q 'value=\"8\"' '$PANEL' && grep -q 'value=\"9\"' '$PANEL'"
check "le plugin 7 est Docklike (nom du fichier docklike-7.rc)" "grep -q 'name=\"plugin-7\" type=\"string\" value=\"docklike\"' '$PANEL'"
check "docklike-7.rc présent" "[ -f '$DOCK' ]"
check "ancien docklike.rc (jamais lu par le plugin) supprimé" "[ ! -e '$INC/etc/xdg/xfce4/panel/docklike.rc' ]"
check "le thème d'icônes hérite de Papirus-Dark" "grep -q '^Inherits=Papirus-Dark' '$ICONS/index.theme'"
check "papirus-icon-theme est dans les paquets" "grep -qx 'papirus-icon-theme' $PKGS/*.list.chroot"

# Chaque application épinglée doit exister : fichier fourni par Phoenix ou paquet listé.
pinned=$(sed -n 's/^pinned=//p' "$DOCK" | tr ';' '\n' | sed '/^$/d')
for path in $pinned; do
    name=$(basename "$path" .desktop)
    if [ -f "$INC$path" ]; then ok "épinglé $name (fichier Phoenix)"
    elif grep -qx "$name" $PKGS/*.list.chroot; then ok "épinglé $name (paquet listé)"
    else ko "épinglé $name : ni fichier ni paquet"; fi
done

# Chaque application Phoenix a sa propre icône, présente et distincte.
icons=""
for desktop in "$INC"/usr/share/applications/phoenix-*.desktop; do
    icon=$(sed -n 's/^Icon=//p' "$desktop")
    if [ -f "$ICONS/scalable/apps/$icon.svg" ]; then ok "$(basename "$desktop") -> $icon.svg"
    else ko "$(basename "$desktop") -> icône $icon introuvable dans le thème Phoenix"; fi
    icons="$icons $icon"
done
dups=$(echo $icons | tr ' ' '\n' | sort | uniq -d)
check "aucune icône partagée entre applications Phoenix" "[ -z '$dups' ]"

for svg in "$ICONS"/scalable/apps/*.svg; do
    check "SVG valide : $(basename "$svg")" "python3 -c 'import sys,xml.dom.minidom as m; m.parse(sys.argv[1])' '$svg'"
done

# Les fichiers <plugin>-<id>.rc ne sont lus que si <id> est celui du plugin
# dans xfce4-panel.xml : un mauvais suffixe est ignoré sans aucun message.
for rc in "$INC"/etc/skel/.config/xfce4/panel/*.rc "$INC"/etc/xdg/xfce4/panel/*.rc; do
    [ -f "$rc" ] || continue
    base=$(basename "$rc" .rc)
    name=${base%-*}
    id=${base##*-}
    check "$base.rc : le plugin $id du panneau est bien $name" "grep -q 'name=\"plugin-$id\" type=\"string\" value=\"$name\"' '$PANEL'"
done
check "le lanceur du panneau utilise l'icône phoenix-launcher" "grep -q 'value=\"phoenix-launcher\"' '$PANEL'"
for rc in "$INC"/etc/skel/.config/xfce4/panel/whiskermenu-*.rc; do
    [ -f "$rc" ] || continue
    check "$(basename "$rc") : button-icon=phoenix-launcher" "grep -qx 'button-icon=phoenix-launcher' '$rc'"
done
exit "$fail"
