#!/bin/sh
# Vérifie que le thème de fenêtres xfwm4 « Phoenix » est complet.
# xfwm4 ne peut pas utiliser un thème qui n'a que themerc : il lui faut les
# images de la barre de titre, des bordures et des boutons. Elles sont produites
# au build par le hook 0600 (gen-xfwm4-theme.py), testé ici sans construire l'ISO.
# Usage : sh tests/live-image/check-xfwm4-theme.sh  (depuis la racine du dépôt)
set -u
CFG=build/live-image/config
INC=$CFG/includes.chroot
GEN=$INC/usr/lib/phoenix-os/gen-xfwm4-theme.py
HOOK=$CFG/hooks/normal/0600-phoenix-xfwm4-theme.hook.chroot
THEME=$INC/usr/share/themes/Phoenix/xfwm4
fail=0
ok()  { echo "OK   $1"; }
ko()  { echo "ÉCHEC $1"; fail=1; }
check() { if eval "$2"; then ok "$1"; else ko "$1"; fi; }

check "themerc présent" "[ -f '$THEME/themerc' ]"
check "générateur présent" "[ -f '$GEN' ]"
check "hook de génération présent" "[ -f '$HOOK' ]"
check "le hook appelle le générateur sur le dossier du thème" "grep -q 'gen-xfwm4-theme.py /usr/share/themes/Phoenix/xfwm4' '$HOOK'"
check "le hook : syntaxe sh" "sh -n '$HOOK'"
check "le générateur : syntaxe Python" "python3 -m py_compile '$GEN'"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"; rm -rf "$(dirname "$GEN")/__pycache__"' EXIT
check "le générateur s'exécute sans erreur" "python3 '$GEN' '$tmp'"

missing=""
for state in active inactive; do
    for part in top-left top-right left right bottom bottom-left bottom-right title-1 title-2 title-3 title-4 title-5; do
        [ -s "$tmp/$part-$state.xpm" ] || missing="$missing $part-$state"
    done
done
for name in close maximize maximize-toggled hide shade shade-toggled stick stick-toggled menu; do
    for state in active inactive prelight pressed; do
        [ -s "$tmp/$name-$state.xpm" ] || missing="$missing $name-$state"
    done
done
check "toutes les images requises sont générées" "[ -z '$missing' ]"
[ -n "$missing" ] && echo "     manquantes :$missing"

python3 - "$tmp" <<'PY'
import glob, re, sys
bad = []
heights = {}
for path in sorted(glob.glob(sys.argv[1] + "/*.xpm")):
    lines = open(path).read().split("\n")
    name = path.rsplit("/", 1)[1]
    if lines[0] != "/* XPM */":
        bad.append(name + " : en-tête"); continue
    m = re.match(r'"(\d+) (\d+) (\d+) (\d+)",', lines[2])
    if not m:
        bad.append(name + " : ligne de dimensions"); continue
    w, h, c, cpp = map(int, m.groups())
    rows = [l for l in lines[3 + c:] if l.startswith('"')]
    if len(rows) != h or any(len(r.strip('",')) != w * cpp for r in rows):
        bad.append(name + " : dimensions incohérentes")
    heights[name] = h
for state in ("active", "inactive"):
    ref = heights.get("top-left-%s.xpm" % state)
    for n in range(1, 6):
        if heights.get("title-%d-%s.xpm" % (n, state)) != ref:
            bad.append("title-%d-%s : hauteur différente du coin haut" % (n, state))
    if heights.get("top-right-%s.xpm" % state) != ref:
        bad.append("top-right-%s : hauteur différente du coin haut" % state)
if bad:
    print("ÉCHEC XPM invalides :\n  " + "\n  ".join(bad)); sys.exit(1)
print("OK   %d images XPM valides, hauteurs de barre de titre cohérentes" % len(heights))
PY
[ $? -eq 0 ] || fail=1
exit "$fail"
