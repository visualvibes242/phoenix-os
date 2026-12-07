# Phoenix OS Live — prototype Debian 13

Ce répertoire contient la configuration Debian Live Build du prototype Phoenix OS.

## Cible actuelle

- Debian 13 Trixie, amd64.
- Session XFCE/X11.
- Image Live hybride BIOS/UEFI.
- Installateur désactivé : aucune installation sur disque n'est proposée par cette image.
- Réseau via NetworkManager ; audio via PipeWire/WirePlumber ; pile graphique Mesa/Intel générique.

## Construction

Depuis la racine du dépôt, lancer :

```bash
./scripts/build-live-iso.sh
```

Le script configure Live Build dans ce répertoire puis lance la construction. Pour une configuration manuelle :

```bash
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" --debian-installer none
lb build
```

Les listes de paquets se trouvent dans `config/package-lists/`. Les fichiers copiés dans l'image sont sous `config/includes.chroot/`.

## Bureau et identité visuelle

La direction visuelle est définie dans `docs/design-system.md`. Le profil XFCE initial comprend :

- Fond d'écran Phoenix dans `/usr/share/backgrounds/phoenix-os/phoenix-default.svg`, fond uni et formes géométriques sobres, sans halo ni dégradé décoratif.
- Thème GTK Phoenix et décorations Xfwm4 Phoenix ; leur rendu doit encore être validé dans une session réelle.
- Thème d'icônes Phoenix, avec héritage Adwaita pour les icônes non encore dessinées.
- Dock inférieur Docklike, flottant, centré et ajusté au contenu ; applications épinglées définies dans `/etc/xdg/xfce4/panel/docklike.rc`.
- Lanceur Whisker Phoenix séparé des applications épinglées.
- Capsule système supérieure droite prévue pour zone de notification, audio, alimentation si disponible, historique des notifications et horloge.
- Raccourci `Super+G` pour Gaming Mode. Les autres raccourcis du cahier des charges ne sont pas déclarés disponibles tant qu'ils ne sont pas intégrés et testés.

La présence de ces fichiers ne prouve pas leur fonctionnement graphique. Le dock, les plugins XFCE, le nom de sortie du moniteur pour le fond d'écran et le thème doivent être testés sur l'ISO reconstruite.

## Applications

- Phoenix Control Center : prototype GTK4, intégré à l'image.
- Phoenix Gaming Mode : prototype GTK4, intégré à l'image ; les réglages de performance pris en charge restent limités et réversibles.
- Phoenix Code Mode : prototype installé dans `/usr/share/phoenix-code-mode/`, entrée de menu et raccourci `Super+C` configurés ; validation graphique encore nécessaire.
- Phoenix App Center : non implémenté.

Les logiciels tiers mentionnés dans les exigences (Steam, VS Code, Wireshark, GNS3, Cisco Packet Tracer, Blender et autres) ne sont pas automatiquement installés ni déclarés compatibles. Leur intégration doit être évaluée séparément.

## Contrôle Center — limites du prototype

L'application propose des lectures et quelques contrôles de réseau, Bluetooth, audio et affichage. Les actions sont soumises aux permissions normales de la session et à confirmation lorsque nécessaire. Le Screen Cropper affiche un schéma, il n'applique pas de recadrage matériel. Le panneau latéral final et le centre de notifications Phoenix à deux onglets restent à développer.

## Sécurité

L'ouverture automatique de session est réservée au compte Live jetable. L'image n'inclut pas d'installateur. Aucun changement de partition ou d'installation sur le disque interne n'est effectué par le build.

## Validation

Suivre `docs/prototype-test-plan.md`. Le premier ISO a démarré, mais son rendu de bureau a été rejeté (fond Debian et panneau inadéquat). Le nouveau profil dock doit être reconstruit et vérifié en VirtualBox. Aucun rendu, test matériel ou résultat de performance n'est considéré validé sans preuve correspondante.
