#!/usr/bin/env bash
# Rend le bureau Phoenix OS dans une vraie session XFCE/X11 (xfwm4 + compositeur),
# dans un conteneur Debian 13 « Trixie », puis prend des captures et contrôle
# les composants. Lancé par .github/workflows/render-desktop.yml.
#
# Ce que cela valide : les paquets, les fichiers de configuration, les plugins
# du panneau, le fond d'écran et le rendu logiciel d'XFCE sous Xvfb.
# Ce que cela NE valide PAS : le démarrage de l'ISO, LightDM, le noyau, un vrai
# GPU Intel, ni la fluidité sur la machine cible (voir report.md).
set -Eeuo pipefail

REPO="${REPO:-/repo}"
OUT="${OUT:-/out}"
CFG="$REPO/build/live-image/config"
INC="$CFG/includes.chroot"
LIVE_USER=phoenix
DISP=:99
mkdir -p "$OUT"
: > "$OUT/checks.log"
: > "$OUT/warnings.log"
FAIL=0

ok()   { echo "OK      $1" | tee -a "$OUT/checks.log"; }
ko()   { echo "ÉCHEC   $1" | tee -a "$OUT/checks.log"; FAIL=1; }
warn() { echo "AVERT.  $1" | tee -a "$OUT/checks.log" >> "$OUT/warnings.log"; }
section() { echo; echo "== $1 =="; }

export DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8

# ---------------------------------------------------------------- 0. Hôte
section "Environnement"
# shellcheck disable=SC1091
. /etc/os-release
[ "${ID:-}" = debian ] && [ "${VERSION_CODENAME:-}" = trixie ] \
  && ok "Debian 13 Trixie ($PRETTY_NAME)" || ko "hôte attendu : Debian trixie (trouvé : ${PRETTY_NAME:-?})"
[ "$(dpkg --print-architecture)" = amd64 ] && ok "architecture amd64" || ko "architecture attendue : amd64"

# Mêmes composants d'archive que scripts/build-live-iso.sh.
sed -i 's/^Components: main$/Components: main contrib non-free-firmware/' /etc/apt/sources.list.d/debian.sources 2>/dev/null || true
grep -q 'non-free-firmware' /etc/apt/sources.list.d/debian.sources \
  && ok "composants APT : main contrib non-free-firmware" || warn "composants contrib/non-free-firmware non activés"
# Empêche les paquets de démarrer des services dans le conteneur.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d && chmod +x /usr/sbin/policy-rc.d
apt-get update -qq

# ------------------------------------------------- 1. Listes de paquets Live
section "Paquets des listes Live"
mapfile -t ALL < <(cat "$CFG"/package-lists/*.list.chroot | sed 's/#.*//' | tr -s ' \t' '\n' | sed '/^$/d' | sort -u)
echo "${#ALL[@]} paquets déclarés dans build/live-image/config/package-lists"

MISSING=()
for p in "${ALL[@]}"; do
  cand=$(apt-cache policy "$p" 2>/dev/null | awk '/Candidate:/ {print $2}')
  if [ -z "$cand" ] || [ "$cand" = "(none)" ]; then MISSING+=("$p"); fi
done
if [ "${#MISSING[@]}" -eq 0 ]; then ok "tous les paquets des listes existent dans Trixie"
else ko "paquets introuvables dans Trixie : ${MISSING[*]}"; fi

# Non installables dans un conteneur : démarrage Live, init système, microcode et
# firmwares (sans objet sans matériel). Tout le reste est installé tel quel.
EXCLUDED=()
INSTALL=()
for p in "${ALL[@]}"; do
  case "$p" in
    live-boot|live-config|live-config-systemd|systemd-sysv|firmware-*) EXCLUDED+=("$p") ;;
    *) INSTALL+=("$p") ;;
  esac
done
warn "non installés dans le conteneur (sans objet hors ISO/matériel) : ${EXCLUDED[*]}"

# Outils de test uniquement (absents de l'ISO).
TOOLS=(xvfb xauth x11-utils x11-apps xdotool imagemagick librsvg2-bin procps xfce4-screenshooter)

section "Installation (avec les paquets recommandés, comme live-build)"
apt-get install -y "${INSTALL[@]}" "${TOOLS[@]}" > "$OUT/apt-install.log" 2>&1 \
  && ok "installation des paquets Phoenix réussie" \
  || { ko "installation APT en échec (voir apt-install.log)"; tail -30 "$OUT/apt-install.log"; }

# ---------------------------------------------- 2. Fichiers includes + hooks
section "Fichiers includes.chroot et hooks"
tar -C "$INC" --exclude=./README.md -cf - . | tar -C / -xf -
ok "includes.chroot appliqué à la racine"

for hook in "$CFG"/hooks/normal/*.hook.chroot; do
  [ -f "$hook" ] || continue
  name=$(basename "$hook")
  cp "$hook" "/root/$name"; chmod +x "/root/$name"
  if "/root/$name" > "$OUT/hook-$name.log" 2>&1; then ok "hook $name exécuté"; else ko "hook $name en échec (voir hook-$name.log)"; fi
done

# --------------------------------- 3. Plugins du panneau et applis épinglées
section "Plugins du panneau et applications épinglées"
PANEL_XML="$INC/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
for plugin in $(sed -n 's/.*name="plugin-[0-9]*" type="string" value="\([^"]*\)".*/\1/p' "$PANEL_XML"); do
  [ -f "/usr/share/xfce4/panel/plugins/$plugin.desktop" ] \
    && ok "plugin de panneau installé : $plugin" || ko "plugin de panneau MANQUANT : $plugin"
done
DOCK_RC="$INC/etc/skel/.config/xfce4/panel/docklike-7.rc"
[ -f "$DOCK_RC" ] && ok "configuration utilisateur Docklike présente dans /etc/skel" || ko "configuration globale Docklike absente"
for path in $(sed -n 's/^pinned=//p' "$DOCK_RC" 2>/dev/null | tr ';' '\n' | sed '/^$/d'); do
  [ -f "$path" ] && ok "application épinglée présente : $(basename "$path")" || ko "application épinglée MANQUANTE : $path"
done
for icon in phoenix-launcher phoenix-game-mode phoenix-code-mode phoenix-control-center; do
  [ -f "/usr/share/icons/Phoenix/scalable/apps/$icon.svg" ] && ok "icône $icon" || ko "icône $icon manquante"
done
[ -d /usr/share/icons/Papirus-Dark ] && ok "thème d'icônes Papirus-Dark installé" || ko "Papirus-Dark manquant"

# --------------------------------------------------- 4. Session XFCE sous Xvfb
section "Session XFCE/X11 (Xvfb 1920x1080, xfwm4 + compositeur)"
id "$LIVE_USER" >/dev/null 2>&1 || useradd -m -k /etc/skel -s /bin/bash "$LIVE_USER"
RUNDIR="/run/user/$(id -u "$LIVE_USER")"
mkdir -p "$RUNDIR" && chown "$LIVE_USER:$LIVE_USER" "$RUNDIR" && chmod 700 "$RUNDIR"
[ -f "/home/$LIVE_USER/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml" ] \
  && ok "profil utilisateur créé depuis /etc/skel" || ko "/etc/skel n'a pas fourni la configuration XFCE"

# XFCE's rounded, translucent panel needs an ARGB-capable X visual.
# Xvfb's default 24-bit-only setup can leave the unused panel-window corners
# black even when XFWM composition is enabled. Advertise depth-32 pixmaps so
# GTK/X11 can create the alpha surfaces used by the Phoenix panel theme.
Xvfb "$DISP" -screen 0 1920x1080x24 -pixdepths 24 32 -ac -nolisten tcp \
  +extension COMPOSITE +extension DAMAGE +extension RENDER +extension XFIXES \
  > "$OUT/xvfb.log" 2>&1 &
for _ in $(seq 1 30); do xdpyinfo -display "$DISP" >/dev/null 2>&1 && break; sleep 1; done
xdpyinfo -display "$DISP" >/dev/null 2>&1 && ok "serveur X (Xvfb) démarré" || { ko "Xvfb n'a pas démarré"; cat "$OUT/xvfb.log"; exit 1; }
xdpyinfo -display "$DISP" > "$OUT/xdpyinfo.txt"
grep -E 'dimensions|Composite|depths \(' "$OUT/xdpyinfo.txt" | sed 's/^ */    /' | tee -a "$OUT/checks.log"
if grep -qE 'depth: +32 planes' "$OUT/xdpyinfo.txt"; then
  ok "Xvfb expose des visuels 32 bits utilisables pour les surfaces alpha"
else
  warn "Xvfb n'annonce aucun visuel 32 bits ; les coins transparents peuvent rester noirs dans ce rendu"
fi
# Éviter grep -q dans un pipeline sous pipefail : le SIGPIPE de xdpyinfo
# pouvait faire échouer le contrôle alors que la résolution était correcte.
if grep -F 'dimensions:    1920x1080 pixels' "$OUT/xdpyinfo.txt" >/dev/null; then
  ok "résolution 1920x1080"
else
  ko "résolution inattendue"
fi

runuser -u "$LIVE_USER" -- env DISPLAY="$DISP" XDG_RUNTIME_DIR="$RUNDIR" HOME="/home/$LIVE_USER" \
  XDG_SESSION_TYPE=x11 XDG_CURRENT_DESKTOP=XFCE LANG=C.UTF-8 \
  dbus-run-session -- sh -c '
    printf "%s" "$DBUS_SESSION_BUS_ADDRESS" > "$XDG_RUNTIME_DIR/phoenix-dbus-address"
    chmod 600 "$XDG_RUNTIME_DIR/phoenix-dbus-address"
    exec startxfce4
  ' > "$OUT/xfce-session.log" 2>&1 &

as_user() {
  local addr
  for _ in $(seq 1 10); do
    [ -s "$RUNDIR/phoenix-dbus-address" ] && break
    sleep 0.2
  done
  addr=$(cat "$RUNDIR/phoenix-dbus-address" 2>/dev/null || true)
  [ -n "$addr" ] || { echo "Adresse DBus de la session XFCE indisponible" >&2; return 1; }
  runuser -u "$LIVE_USER" -- env DISPLAY="$DISP" XDG_RUNTIME_DIR="$RUNDIR" HOME="/home/$LIVE_USER" \
    DBUS_SESSION_BUS_ADDRESS="$addr" LANG=C.UTF-8 "$@"
}

READY=0
for _ in $(seq 1 120); do
  panels=$(xwininfo -display "$DISP" -root -tree 2>/dev/null | grep -c '"xfce4-panel"' || true)
  if [ "${panels:-0}" -ge 2 ]; then READY=1; break; fi
  sleep 1
done
if [ "$READY" -eq 1 ]; then ok "les deux panneaux (dock et capsule) sont affichés"
else ko "les panneaux ne sont pas apparus en 120 s"; fi
sleep 10   # laisse finir xfdesktop, l'autostart du fond et le chargement des icônes

# Diagnostiquer le visuel X11 réellement choisi par les fenêtres des panneaux.
# Une profondeur 24 sans canal alpha explique les coins noirs malgré le CSS.
xwininfo -display "$DISP" -root -tree > "$OUT/x-window-tree.txt" 2>&1 || true
while read -r wid; do
  [ -n "$wid" ] || continue
  {
    echo "Panel client:"
    xwininfo -display "$DISP" -id "$wid" -all 2>/dev/null \
      | grep -E 'xwininfo:|Parent window id:|Depth:|Visual:|Map State:' || true
    parent=$(xwininfo -display "$DISP" -id "$wid" -tree 2>/dev/null \
      | awk '/Parent window id:/ {print $4; exit}')
    if [ -n "$parent" ]; then
      echo "Panel frame $parent:"
      xwininfo -display "$DISP" -id "$parent" -all 2>/dev/null \
        | grep -E 'xwininfo:|Parent window id:|Depth:|Visual:|Map State:' || true
    fi
  } >> "$OUT/panel-window-visuals.txt"
done < <(awk '/"xfce4-panel"/ {print $1}' "$OUT/x-window-tree.txt")
if [ -s "$OUT/panel-window-visuals.txt" ]; then
  cat "$OUT/panel-window-visuals.txt" | tee -a "$OUT/checks.log"
else
  warn "impossible de lire les visuels X11 des fenêtres de panneau"
fi

for proc in xfce4-session xfwm4 xfce4-panel xfdesktop xfsettingsd; do
  pgrep -u "$LIVE_USER" -x "$proc" >/dev/null && ok "processus actif : $proc" || ko "processus absent : $proc"
done

# ------------------------------------------------------- 5. Contrôles de rendu
section "Compositeur, fond d'écran, plugins chargés"
# Le thème Phoenix applique alpha(@phoenix_surface, 0.90) au panneau.
# Il faut conserver le compositeur XFWM4 actif pendant les captures : le
# désactiver puis le remplacer par xcompmgr ne valide pas le rendu prévu
# par la session réelle et peut produire un panneau opaque/noir.
compositing=$(as_user xfconf-query -c xfwm4 -p /general/use_compositing 2>/dev/null || true)
if [ "$compositing" = "true" ]; then
  ok "composition XFWM4 activée dans la session (nécessaire à la transparence GTK)"
else
  ko "composition XFWM4 désactivée : le thème translucide du dock ne peut pas être validé"
fi
pgrep -u "$LIVE_USER" -x xfwm4 >/dev/null && ok "gestionnaire de fenêtres XFWM4 actif" || ko "gestionnaire de fenêtres XFWM4 absent"
echo "    thème xfwm4 : $(as_user xfconf-query -c xfwm4 -p /general/theme 2>&1 || true)"
echo "    thème GTK   : $(as_user xfconf-query -c xsettings -p /Net/ThemeName 2>&1 || true)"
{
  for panel_id in 1 2; do
    echo "panel-$panel_id background-style:"
    as_user xfconf-query -c xfce4-panel -p "/panels/panel-$panel_id/background-style" 2>&1 || true
    echo "panel-$panel_id background-rgba:"
    as_user xfconf-query -c xfce4-panel -p "/panels/panel-$panel_id/background-rgba" 2>&1 || true
    echo "panel-$panel_id plugin-ids:"
    as_user xfconf-query -c xfce4-panel -p "/panels/panel-$panel_id/plugin-ids" 2>&1 || true
  done
} > "$OUT/panel-settings.txt"
echo "    icônes      : $(as_user xfconf-query -c xsettings -p /Net/IconThemeName 2>&1 || true)"
[ "$(as_user xfconf-query -c xsettings -p /Net/IconThemeName 2>/dev/null || true)" = Phoenix ] \
  && ok "thème d'icônes actif : Phoenix" || warn "thème d'icônes actif différent de Phoenix"

WP=/usr/share/backgrounds/phoenix-os/phoenix-default.svg
# xfdesktop conserve parfois des clés héritées (monitor0/monitor1) pour des
# écrans déconnectés. Seuls les connecteurs actuellement annoncés par Xrandr
# sont pertinents : on vérifie chaque espace de travail de chaque écran actif.
as_user xfconf-query -c xfce4-desktop -lv 2>/dev/null | grep last-image | tee "$OUT/xfdesktop-last-image.txt" || true
mapfile -t CONNECTED_OUTPUTS < <(xrandr --display "$DISP" --query | awk '$2 == "connected" {print $1}')
workspace_count=$(as_user xfconf-query -c xfwm4 -p /general/workspace_count 2>/dev/null || echo 1)
case "$workspace_count" in ''|*[!0-9]*) workspace_count=1 ;; esac
wallpaper_ok=1
if [ "${#CONNECTED_OUTPUTS[@]}" -eq 0 ]; then
  wallpaper_ok=0
else
  for output in "${CONNECTED_OUTPUTS[@]}"; do
    for ws in $(seq 0 $((workspace_count - 1))); do
      key="/backdrop/screen0/monitor${output}/workspace${ws}/last-image"
      value=$(as_user xfconf-query -c xfce4-desktop -p "$key" 2>/dev/null || true)
      printf '%s -> %s\n' "$key" "$value" >> "$OUT/active-wallpaper-check.txt"
      [ "$value" = "$WP" ] || wallpaper_ok=0
    done
  done
fi
if [ "$wallpaper_ok" -eq 1 ]; then
  ok "xfdesktop : fond Phoenix actif sur tous les écrans et espaces connectés"
else
  ko "xfdesktop : le fond Phoenix manque sur un écran/espace connecté (voir active-wallpaper-check.txt)"
  cat "$OUT/active-wallpaper-check.txt" 2>/dev/null || true
fi
update-alternatives --query desktop-background 2>/dev/null | grep -q "Value: $WP" \
  && ok "alternative desktop-background -> fond Phoenix" || warn "alternative desktop-background non positionnée sur le fond Phoenix"
[ -f "/home/$LIVE_USER/.config/phoenix-os/wallpaper-initialized" ] \
  && ok "script phoenix-wallpaper-init exécuté par l'autostart" || ko "phoenix-wallpaper-init n'a pas posé son marqueur"

for plugin in $(sed -n 's/.*name="plugin-[0-9]*" type="string" value="\([^"]*\)".*/\1/p' "$PANEL_XML"); do
  desk="/usr/share/xfce4/panel/plugins/$plugin.desktop"
  module=$(sed -n 's/^X-XFCE-Module=//p' "$desk" | head -1)
  internal=$(sed -n 's/^X-XFCE-Internal=//p' "$desk" | head -1)
  if [ "$internal" = true ]; then
    [ -n "$module" ] && ok "plugin $plugin interne au panneau et déclaré"
  elif [ -n "$module" ] && find /usr/lib -type f -path "*/xfce4/panel/plugins/lib${module}.so" -print -quit | grep -q . && grep -q "value=\"$plugin\"" "$PANEL_XML"; then
    ok "plugin $plugin déclaré dans le panneau et module installé"
  else
    ko "plugin $plugin : déclaration ou module introuvable"
  fi
done

# Erreurs de démarrage : certaines sont attendues dans un conteneur (pas de
# systemd, pas de matériel) et ne sont qu'avertissement.
if grep -iE 'failed to load (module|plugin)|cannot open shared object file|unable to (load|find) plugin' "$OUT/xfce-session.log" > "$OUT/startup-errors.txt"; then
  ko "erreurs de chargement dans le journal de session (voir startup-errors.txt)"; head -10 "$OUT/startup-errors.txt"
else ok "aucune erreur de chargement de module/plugin dans le journal de session"; fi
n=$(grep -ciE 'warning|critical|error' "$OUT/xfce-session.log" || true)
[ "${n:-0}" -gt 0 ] && warn "$n lignes warning/critical/error dans xfce-session.log (souvent liées au conteneur : pas de systemd, upower, GPU)"

# ------------------------------------------------------------- 6. Captures
section "Captures d'écran (Xvfb, rendu logiciel)"
shot() {
  local file="$OUT/$1.png" raw="$OUT/$1.xwd" std
  # Prefer Xfce's own screenshot path so the compositor's final desktop image
  # is captured, rather than reading only the X11 root drawable with xwd.
  if ! as_user timeout 20s xfce4-screenshooter --fullscreen --save "$file" --no-border \
      > "$OUT/screenshot-$1.log" 2>&1 || [ ! -s "$file" ]; then
    warn "xfce4-screenshooter indisponible pour $1 ; repli sur xwd"
    rm -f "$file"
    # xwd -root is the fallback; -screen previously hung under Xvfb.
    if ! timeout 20s xwd -display "$DISP" -root -silent -out "$raw" 2>>"$OUT/import.log"; then
      ko "capture X11 $1 impossible ou expirée (voir import.log)"; return
    fi
    if [ ! -s "$raw" ]; then
      ko "capture X11 $1 vide (voir import.log)"; return
    fi
    if ! convert "$raw" "$file" 2>>"$OUT/import.log" || [ ! -s "$file" ]; then
      ko "conversion PNG $1 impossible (voir import.log)"; return
    fi
    rm -f "$raw"
  fi
  [ "$(identify -format '%wx%h' "$file")" = 1920x1080 ] && ok "capture $1.png en 1920x1080" || ko "capture $1 : dimensions inattendues"
  std=$(convert "$file" -colorspace Gray -format '%[fx:standard_deviation]' info:)
  awk "BEGIN{exit !($std > 0.02)}" && ok "capture $1 non vide (écart-type $std)" || ko "capture $1 quasi uniforme : écran vide"
}

shot desktop

# La validation porte sur la configuration xfconf effective. La comparaison
# pixel à pixel est évitée : le mode zoom adapte le SVG au ratio écran.
if as_user xfconf-query -c xfce4-desktop -lv 2>/dev/null | grep -F "$WP" > "$OUT/xfdesktop-last-image.txt"; then
  ok "xfdesktop utilise le SVG Phoenix (configuration XFCE effective)"
else
  ko "xfdesktop ne référence pas le SVG Phoenix dans sa configuration effective"
fi

convert "$OUT/desktop.png" -gravity south -crop 900x120+0+0 +repage -resize 200% "$OUT/zoom-dock.png"
convert "$OUT/desktop.png" -gravity northeast -crop 520x80+0+0 +repage -resize 200% "$OUT/zoom-capsule.png"

as_user xfce4-popup-whiskermenu >/dev/null 2>&1 || warn "xfce4-popup-whiskermenu a échoué"
sleep 3
shot menu
as_user xdotool key Escape >/dev/null 2>&1 || true
sleep 1

as_user thunar >/dev/null 2>&1 &
as_user xfce4-terminal >/dev/null 2>&1 &
sleep 8
shot apps-open
convert "$OUT/apps-open.png" -gravity south -crop 900x120+0+0 +repage -resize 200% "$OUT/zoom-dock-apps-open.png"

# ------------------------------------------------------------- 7. Rapport
{
  echo "# Rendu du bureau Phoenix OS — rapport"
  echo
  echo "Debian 13 Trixie, XFCE/X11, xfwm4, Xvfb 1920x1080. Voir « Limites » avant de conclure."
  echo
  echo "## Contrôles"
  echo '```'; cat "$OUT/checks.log"; echo '```'
  echo
  echo "## Limites de cette validation"
  echo "- Rendu **logiciel** sous Xvfb : ce n'est **pas** une validation sur le GPU Intel UHD de la machine cible, ni sur son disque dur mécanique."
  echo "- Le démarrage de l'ISO (live-boot, live-config, LightDM, ouverture automatique de session) n'est **pas** testé : la session est lancée par startxfce4."
  echo "- Le compositeur XFWM4 reste activé pour les captures afin de permettre le rendu alpha du thème. Xvfb utilise un rendu logiciel : ni la fluidité, ni l’accélération GPU, ni la consommation CPU/RAM ne sont représentatives."
  echo "- Paquets exclus (sans objet dans un conteneur) : ${EXCLUDED[*]}"
  echo "- Aucun fichier du dépôt n'est modifié ; le SVG du fond d'écran n'est que lu."
} > "$OUT/report.md"

section "Résultat"
if [ "$FAIL" -eq 0 ]; then echo "Tous les contrôles sont passés."; else echo "Au moins un contrôle a échoué : voir checks.log."; fi
exit "$FAIL"
