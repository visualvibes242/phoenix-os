# Phoenix OS Live — profil initial

Ce répertoire est le contexte de travail Debian Live Build pour le premier prototype.

La configuration est volontairement minimale : Debian 13 Trixie amd64, session XFCE, gestion réseau, audio et pile graphique Intel/Mesa générique.

## Configuration

À la racine de ce répertoire, exécuter :

```bash
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" --debian-installer false
```

Les listes de paquets sont sous `config/package-lists/`.

## Pourquoi pas d'installateur ?

Le premier objectif est de valider le démarrage et le matériel en mode Live. L'installateur est volontairement désactivé pour éviter toute confusion avec une installation réelle ou une modification des partitions.

## Après le premier démarrage réussi

- relever les périphériques détectés ;
- vérifier le pilote graphique et l'accélération ;
- vérifier le Wi-Fi, le Bluetooth et l'audio ;
- mesurer la consommation mémoire au repos ;
- vérifier le comportement sur écran endommagé ;
- consigner les anomalies avant d'ajouter les personnalisations Phoenix.

## Session Live et identité visuelle initiale

Le dossier `config/includes.chroot/` ajoute quelques fichiers à l'image :

- LightDM ouvre automatiquement la session Live `user` dans XFCE. Cette ouverture automatique est uniquement destinée au prototype Live.
- Un fond d'écran SVG Phoenix est installé dans `/usr/share/backgrounds/phoenix-os/`.
- Les profils utilisateurs créés depuis `/etc/skel` reçoivent les premiers réglages XFCE : fond d'écran, thème sombre Adwaita et icônes Adwaita.
- Le fichier `xfce4-panel.xml` définit une première barre inférieure compacte : menu Phoenix, fenêtres ouvertes en icônes, zone de notification et horloge.

Cette barre est une première base de travail, pas encore une reproduction complète de la barre Windows 11. Son positionnement, sa largeur, l'alignement visuel et le chargement de chaque plugin doivent être vérifiés dans une session Live réelle. La configuration utilise les plugins natifs du panneau XFCE.

Il s'agit d'une identité visuelle provisoire. Le menu Phoenix dédié, les lanceurs épinglés, le centre de contrôle et les icônes Phoenix ne sont pas encore développés.
