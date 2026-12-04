#!/usr/bin/env bash
set -Eeuo pipefail

# Phoenix OS — build the first Debian Live ISO.
# This script configures and builds a Live image only; it does not install Phoenix OS.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
LIVE_DIR="${REPO_ROOT}/build/live-image"

die() {
  printf 'Erreur : %s\n' "$*" >&2
  exit 1
}

if [[ "${EUID}" -ne 0 ]]; then
  command -v sudo >/dev/null 2>&1 || die "sudo est requis pour lancer live-build."
  exec sudo -E bash "$0" "$@"
fi

[[ -d "${LIVE_DIR}/config/package-lists" ]] || die "Dossier de configuration introuvable : ${LIVE_DIR}"
command -v lb >/dev/null 2>&1 || die "live-build n'est pas installé. Installez-le avec : apt install live-build"
command -v debootstrap >/dev/null 2>&1 || die "debootstrap n'est pas installé."
command -v xorriso >/dev/null 2>&1 || die "xorriso n'est pas installé."
command -v mksquashfs >/dev/null 2>&1 || die "squashfs-tools n'est pas installé."

if [[ -r /etc/os-release ]]; then
  # shellcheck disable=SC1091
  source /etc/os-release
  [[ "${ID:-}" == "debian" ]] || die "L'hôte de compilation doit être Debian (détecté : ${PRETTY_NAME:-inconnu})."
  [[ "${VERSION_CODENAME:-}" == "trixie" ]] || die "Utilisez Debian 13 Trixie comme hôte de compilation (détecté : ${VERSION_CODENAME:-inconnu})."
else
  die "Impossible d'identifier la distribution de l'hôte."
fi

[[ "$(dpkg --print-architecture)" == "amd64" ]] || die "L'hôte doit être en architecture amd64."

cd "${LIVE_DIR}"

printf '\nPhoenix OS — préparation de la configuration Live Build\n'
printf 'Dossier : %s\n' "${LIVE_DIR}"
printf 'Cible   : Debian Trixie amd64, session Live sans installateur\n\n'

lb config \
  --distribution trixie \
  --architectures amd64 \
  --binary-images iso-hybrid \
  --archive-areas "main contrib non-free non-free-firmware" \
  --debian-installer false

printf '\nConfiguration terminée. Lancement de la construction...\n'
lb build

printf '\nConstruction terminée. Images ISO trouvées :\n'
find "${LIVE_DIR}" -maxdepth 1 -type f -name '*.iso' -printf '  %f (%s octets)\n'

if ! find "${LIVE_DIR}" -maxdepth 1 -type f -name '*.iso' -print -quit | grep -q .; then
  printf 'Attention : aucune ISO détectée à la racine de %s\n' "${LIVE_DIR}" >&2
  exit 2
fi

printf '\nÉtape suivante : vérifier l’empreinte de l’ISO puis la démarrer dans VirtualBox en mode Live.\n'
printf 'Ne lancez pas d’installation sur le disque physique.\n'
