# Phoenix OS — Cahier des charges

**Version :** 1.0  
**Statut :** référence de conception  
**Date :** décembre 2026

## 1. Vision

Phoenix OS est une distribution Linux personnelle, moderne, personnalisable et raisonnablement légère, conçue pour l'usage quotidien, le jeu vidéo, le développement logiciel et les réseaux et télécommunications.

Le projet doit s'appuyer sur Debian et les composants Linux éprouvés. Phoenix ajoute une expérience cohérente, des outils intégrés et une couche de services propres, sans remplacer inutilement les fondations du système.

## 2. Matériel de référence

- HP Pavilion 15-cs3xxx
- Intel Core i5-1035G1
- Intel UHD Graphics
- 8 Go de RAM
- Disque dur de 250 Go
- Écran dont la partie droite est endommagée

Cette configuration est une cible de conception. Les capacités réelles, l'état du disque, les pilotes, les capteurs et la disposition des partitions doivent être vérifiés sur la machine avant toute installation ou optimisation.

## 3. Expérience et interface

- Bureau XFCE fortement personnalisé.
- Identité visuelle inspirée de Windows 11 et SteamOS, avec une touche futuriste discrète.
- Palette sombre et claire définie dans les décisions de conception du projet.
- Barre des tâches, menu Phoenix, centre de notifications et centre de contrôle.
- Gestionnaire de fichiers avec onglets, vues et accès prudent aux volumes Windows.
- Personnalisation des thèmes, fonds d'écran, icônes, curseurs, polices et effets.
- Accessibilité : agrandissement, mise à l'échelle du texte, contraste, filtres, clavier virtuel et réduction des animations.

## 4. Applications et outils

Phoenix App Center doit fournir une interface unifiée tout en conservant les mécanismes propres à chaque source (APT, Flatpak, Steam et autres intégrations validées).

Domaines prioritaires :
- Jeux : Steam et outils de compatibilité à évaluer.
- Développement : VS Code, Python, Node.js, Git, terminal et Blender.
- Réseaux et télécommunications : GNS3, Cisco Packet Tracer, Wireshark et outils réseau.
- Laragon : compatibilité Linux à évaluer ; proposer une alternative native documentée si nécessaire.

La présence d'un logiciel dans le cahier des charges ne garantit ni sa disponibilité native ni son fonctionnement. Chaque intégration doit être testée et son statut affiché clairement.

## 5. Modes de travail

### Game Mode

Profils envisagés pour Roblox, Roblox Studio, Steam et les jeux personnalisés. Affichage facultatif des FPS, températures et ressources ; réduction facultative des notifications et tâches de fond. Les paramètres doivent être restaurés à la sortie. Aucun gain de performances ne doit être promis sans mesure.

### Code Mode

Point d'entrée modulaire pour les outils de programmation et de réseaux/télécommunications. Il orchestre des applications existantes, prépare des espaces de travail configurables et délègue l'installation à Phoenix App Center. Aucun service ou indexeur Code Mode ne doit démarrer avec la session ; les outils ne sont lancés qu'à la demande. Le détail de l'architecture et les critères du premier prototype sont définis dans l'architecture de Code Mode (code-mode-architecture.md).

## 6. Services et gestion du système

- Gestion du réseau, du Bluetooth et de l'audio.
- Gestion des périphériques et diagnostics matériels.
- Surveillance système, thermique et stockage.
- Gestion des mises à jour avec contrôle utilisateur, vérification des dépendances et de l'espace.
- Sauvegarde personnelle et récupération système.
- Gestion des comptes, sessions et autorisations.
- Recherche locale, raccourcis et gestion de l'alimentation.

Les fonctions dépendantes du matériel (écran tactile, capteurs, ventilation, hibernation, gestes) doivent détecter les capacités réelles et expliquer les indisponibilités.

## 7. Sécurité, confidentialité et mises à jour

- Télémétrie minimale, facultative et documentée.
- Pare-feu configuré pour bloquer les connexions entrantes non sollicitées par défaut.
- Permissions et sandbox lorsque les technologies le permettent.
- Mises à jour système notifiées et soumises à approbation.
- Mises à jour applicatives automatisées uniquement selon les choix validés.
- Versions majeures de Phoenix installées manuellement après validation.
- Snapshots avant opérations importantes lorsque la configuration le permet.

Un snapshot n'est pas une sauvegarde. Les données personnelles doivent être sauvegardées séparément.

## 8. Dual boot et stockage

La priorité absolue est de préserver Windows 11 et les données existantes. Aucune partition ne doit être supprimée, formatée, déplacée ou redimensionnée sans inspection actuelle du disque et approbation explicite.

Le montage des volumes NTFS doit tenir compte de l'état d'hibernation et du démarrage rapide de Windows. En cas de doute, l'accès en écriture doit être refusé.

## 9. Qualité et critères d'acceptation

Une fonctionnalité ne peut être déclarée prête que si :
- son objectif et ses limites sont documentés ;
- ses dépendances et permissions sont identifiées ;
- les tests pertinents passent ;
- les erreurs sont gérées sans perte de données ;
- les changements sont réversibles lorsque cela est possible ;
- son statut (prévu, prototype, expérimental, stable) est explicite.

## 10. Vérifications encore nécessaires

- Version Debian Stable à retenir au moment du développement.
- UEFI, partitions et espace disque réellement disponibles.
- Santé du disque dur et performances réelles.
- Compatibilité exacte du contrôleur Wi-Fi et Bluetooth.
- Faisabilité du recadrage d'écran avec X11 et le pilote graphique.
- Présence éventuelle d'un écran tactile.
- Disponibilité des capteurs thermiques et contrôle du ventilateur.
- Support de l'hibernation et comportement de veille.
- Compatibilité des raccourcis globaux XFCE/X11.
- Compatibilité réelle de Packet Tracer et Laragon.

Aucune décision technique non vérifiée ne doit être présentée comme acquise.
