# Construction de Phoenix OS

Ce dossier contient la recette de construction de la première image Phoenix OS.

## Premier objectif : image Live de développement

Le premier jalon est une image Live x86_64 basée sur Debian 13 « Trixie », avec XFCE et les services essentiels. Elle sert à tester le démarrage, la session graphique et le matériel. **L'installateur est désactivé** : cette image ne doit pas proposer d'installation sur le disque interne.

La configuration Live Build se trouve dans `live-image/`. Le script d'automatisation est `scripts/build-live-iso.sh` à la racine du dépôt.

## Environnement de construction

Utiliser une machine Debian 13 Trixie amd64, physique ou virtuelle. Une connexion Internet et plusieurs gigaoctets d'espace libre sont nécessaires pour télécharger les paquets et générer l'image. Ne pas utiliser le portable cible comme machine de compilation tant que son stockage et son état ne sont pas vérifiés.

Installer les outils nécessaires :

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

## Construire l'ISO

Depuis la racine du dépôt :

```bash
chmod +x scripts/build-live-iso.sh
./scripts/build-live-iso.sh
```

Le script configure Debian Live Build puis lance la construction. Il demande les droits administrateur via `sudo`. Il ne lance aucune installation sur un disque et ne modifie aucune partition.

## Tester dans VirtualBox

1. Créer une machine virtuelle Debian (64 bits).
2. Allouer environ 2 processeurs et 2 à 3 Go de RAM.
3. Créer un disque virtuel de 20 à 30 Go, à allocation dynamique ; il ne sera pas utilisé pour installer Phoenix pendant le test Live.
4. Attacher le fichier ISO au lecteur optique virtuel.
5. Démarrer sur l'ISO et choisir la session Live. **Ne pas lancer d'installation.**

La VM permet de vérifier le démarrage, XFCE et les fonctions logicielles de base. Elle ne valide pas complètement l'accélération Intel UHD, le Wi-Fi physique, le pavé tactile, l'écran endommagé ou les températures du portable.

## État et limites

- Les listes de paquets et firmwares doivent être validés par une première compilation.
- L'identité visuelle comprend un fond d'écran SVG, des réglages XFCE, une barre native et le menu Whisker.
- XFCE Notify Daemon est inclus ; ses préférences initiales et son plugin d'historique sont configurés, mais doivent être vérifiés sur l'ISO.
- Phoenix Control Center est intégré au profil Live en GTK4 avec les onglets Notifications et Quick Controls.
- Les premières lectures système sont en lecture seule : NetworkManager et BlueZ via D-Bus, PipeWire via son interface PulseAudio compatible et `pactl`.
- Les paquets `python3-gi`, `gir1.2-gtk-4.0`, `bluez` et `pulseaudio-utils` sont ajoutés aux listes.
- Les commandes qui changent l'état système, le panneau coulissant et les raccourcis globaux restent à développer.
- L'ouverture automatique de session est réservée à l'image Live de test.
- Une compilation réussie ne signifie pas que le système est prêt à être installé.
- Avant toute future installation sur le portable, il faudra une procédure distincte de sauvegarde, d'inspection des partitions et de validation du dual boot.

Aucun build ni test d'exécution n'a encore été effectué pour cette version du dépôt.
