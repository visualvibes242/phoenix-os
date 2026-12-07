# Plan de validation — prototype Live 0.1

**État initial :** non testé. Ce document sert à consigner les résultats du premier build et des essais.

## A. Construction

- [ ] Environnement Debian 13 amd64 préparé.
- [ ] Paquets de construction installés.
- [ ] Configuration Live Build générée.
- [ ] Résolution des dépendances APT sans erreur.
- [ ] Image ISO créée.
- [ ] Empreinte SHA-256 calculée et conservée.
- [ ] Taille de l'image consignée.

## B. Machine virtuelle — bureau et menu

- [ ] L'ISO démarre en BIOS/UEFI virtuel selon les scénarios.
- [ ] Le système atteint l'écran de connexion.
- [ ] La session XFCE démarre automatiquement dans le compte Live.
- [ ] Le fond d'écran Phoenix s'affiche réellement sur le moniteur XFCE actif (ne pas accepter le fond Debian par défaut).
- [ ] Le thème GTK Phoenix, les décorations Xfwm4 Phoenix et les icônes Phoenix (fallback Adwaita) sont chargés.
- [ ] Le dock Docklike apparaît en bas, flottant, centré et ajusté à son contenu (aucun espace vide artificiel).\n- [ ] Les applications épinglées (fichiers, terminal, Control Center, Gaming Mode) restent visibles sans fenêtre ouverte.\n- [ ] Les fenêtres ouvertes sont regroupées sous leurs icônes dans le dock.\n- [ ] La capsule système est séparée en haut à droite ; elle contient la zone de notification, le volume, l'alimentation/batterie si disponible, l'historique et l'horloge.
- [ ] Le bouton du menu affiche l'icône Phoenix ; son nom est disponible via l'infobulle.
- [ ] Le menu Whisker s'ouvre sans erreur.
- [ ] La recherche trouve une application par son nom et sa description.
- [ ] Les catégories d'applications sont visibles et navigables.
- [ ] Les favoris initiaux (fichiers, terminal, paramètres, Control Center et Gaming Mode) sont présents et s'ouvrent.
- [ ] Un favori peut être ajouté, déplacé et retiré.
- [ ] Les commandes de paramètres, verrouillage et déconnexion fonctionnent.
- [ ] Les fenêtres ouvertes sont regroupées par application dans Docklike.
- [ ] La zone de notification et l'horloge sont visibles en haut à droite, jamais dans le dock.
- [ ] Le dock ne masque pas les fenêtres et reste utilisable à différentes résolutions.

- [ ] La configuration du fond d'écran s'applique au nom de moniteur réellement exposé par XFCE, pas uniquement à un nom supposé.\n- [ ] Le fond SVG respecte la palette Phoenix et n'utilise ni dégradé décoratif ni halo.\n\n## C. Notifications XFCE

- [ ] Vérifier que XFCE Notify Daemon démarre comme serveur D-Bus.
- [ ] Envoyer une notification de test avec `notify-send`.
- [ ] Vérifier la position, le thème, l'opacité et la durée d'affichage.
- [ ] Vérifier que le plugin d'historique apparaît et ouvre le journal.
- [ ] Vérifier le comportement avec plusieurs notifications et des textes longs.
- [ ] Vérifier le comportement des notifications urgentes.
- [ ] Vérifier l'absence de doublon entre plusieurs démons de notification.
- [ ] Confirmer que la configuration par défaut ne révèle pas le contenu sur l'écran verrouillé.
- [ ] Vérifier la fonction Ne pas déranger dans l'interface XFCE disponible.

## D. Phoenix Control Center — interface et lectures système

- [ ] L'application apparaît dans le menu sous « Phoenix Control Center ».
- [ ] L'application démarre sans erreur GTK/PyGObject.
- [ ] Les onglets Notifications et Quick Controls sont accessibles.
- [ ] La palette Phoenix et les cartes restent lisibles en 1366×768.
- [ ] Les pages longues restent accessibles par défilement.
- [ ] Le bouton des paramètres ouvre `xfce4-notifyd-config`.
- [ ] Le bouton Refresh status actualise les cartes.
- [ ] NetworkManager renvoie un état global et l'état de la radio Wi-Fi.
- [ ] BlueZ énumère zéro, un ou plusieurs adaptateurs sans planter en l'absence de matériel.
- [ ] L'état Powered de chaque adaptateur Bluetooth est correctement interprété.
- [ ] L'état audio est affiché, ou une indisponibilité est expliquée sans planter.
- [ ] Une absence de service ou un délai dépassé produit un message d'erreur compréhensible.

## E. Contrôles rapides — Wi-Fi et Bluetooth

- [ ] Chaque demande de changement affiche une confirmation claire avant l'action.
- [ ] Annuler la confirmation ne modifie aucun état système.
- [ ] Wi-Fi : activation/désactivation via NetworkManager.
- [ ] Wi-Fi : une radio bloquée matériellement ne peut pas être activée par l'application.
- [ ] Wi-Fi : une connexion active est interrompue proprement si l'utilisateur confirme la désactivation.
- [ ] Bluetooth : l'action cible le chemin D-Bus de l'adaptateur choisi (premier adaptateur dans ce prototype).
- [ ] Bluetooth : absence d'adaptateur désactive le bouton.
- [ ] Refus PolicyKit/D-Bus affiché sans tentative de contournement.
- [ ] Absence de service, délai dépassé ou erreur D-Bus affiché sans planter l'application.
- [ ] Après une demande acceptée, l'interface relit l'état réel au lieu de supposer que le matériel a déjà changé.
- [ ] Vérifier qu'aucun appel `sudo`, shell ou helper privilégié n'est lancé.

## F. Contrôles audio

- [ ] Le backend détecte le serveur audio PulseAudio-compatible fourni par PipeWire.
- [ ] Les sorties physiques sont listées et la sortie par défaut est sélectionnée.
- [ ] Le changement de sortie sélectionne le périphérique attendu.
- [ ] Le volume de sortie et le mute changent sans privilèges élevés.
- [ ] Les entrées physiques sont listées sans inclure les sources monitor comme microphones.
- [ ] Le changement d'entrée sélectionne le microphone attendu.
- [ ] Le gain et le mute du microphone fonctionnent.
- [ ] Les flux audio d'applications actives apparaissent dans la liste.
- [ ] Le volume et le mute d'une application n'affectent pas les autres flux.
- [ ] Un flux qui disparaît pendant l'action produit une erreur propre.
- [ ] Les valeurs de volume restent dans la plage 0–100%.
- [ ] L'absence de serveur audio, de pactl ou de périphérique n'empêche pas le Control Center de démarrer.
- [ ] Les commandes audio n'utilisent ni sudo, ni shell, ni service privilégié.

## G. Phoenix Display Manager — inventaire et transactions

- [ ] Connected outputs and primary output are listed correctly.
- [ ] Current resolution and position are displayed when active.
- [ ] Available resolutions and refresh rates are listed for each output.
- [ ] The application remains usable when xrandr is unavailable or the session is not X11.
- [ ] Backlight inventory works when `/sys/class/backlight` is absent or empty.
- [ ] Each detected backlight reports current/max values and whether the logged-in user has write access.
- [ ] Brightness controls are disabled when `brightnessctl` is missing or the device is not writable.
- [ ] Brightness changes require an explicit Apply action and stay within 5–100%.
- [ ] Brightness is changed only through `brightnessctl` as the logged-in user, without sudo, shell or a privileged helper.
- [ ] A permission denial or disappearing device is shown as an error and does not crash the Control Center.
- [ ] The displayed percentage is re-read from sysfs after applying a brightness change.
- [ ] Refreshing the inventory does not modify any display setting.
- [ ] A valid resolution change starts the independent rollback helper and waits for its ready signal before applying the new mode.
- [ ] A valid orientation change starts the independent rollback helper and waits for its ready signal before applying the new orientation.
- [ ] A helper that exits or fails before readiness prevents the display change from being applied.
- [ ] The 15-second timeout restores the previous resolution, refresh rate, position and orientation.
- [ ] Choosing Revert now requests restoration of the previous layout.
- [ ] Choosing Keep this display cancels rollback only before the deadline.
- [ ] Closing or terminating Phoenix Control Center does not stop the rollback helper.
- [ ] A rejected mode or failed xrandr command requests rollback.
- [ ] A disconnected output or unavailable original mode is handled without applying a change.
- [ ] A second display remains unchanged when one output is adjusted.
- [ ] A rollback failure is not reported as a successful restoration.
- [ ] Screen Cropper rejects non-integer, zero, negative and out-of-bounds rectangle dimensions.
- [ ] Screen Cropper accounts for left/right output rotation when computing logical bounds.
- [ ] Screen Cropper reports remaining right/bottom margins and retained area correctly.
- [ ] Screen Cropper draws the full display bounds proportionally before analysis.
- [ ] A valid crop is drawn proportionally in orange, with the excluded area remaining grey.
- [ ] Preview proportions remain correct for wide, tall and rotated display modes.
- [ ] An invalid analysis clears the previous crop overlay instead of showing stale geometry.
- [ ] The schematic preview is clearly identified as a diagram, not a live screenshot or applied crop.
- [ ] Screen Cropper analysis does not execute xrandr or change any display setting.
- [ ] Screen Cropper remains available as geometry-only analysis when an actuation method is unsupported.
- [ ] Before any mask prototype is enabled, verify X11 session and active EWMH window manager using read-only queries.
- [ ] Verify the selected output and edge geometry are fresh immediately before showing a mask.
- [ ] A prototype mask is restricted to one contiguous screen edge and never changes RandR mode, framebuffer, panning or transform.
- [ ] The mask advertises dock type and _NET_WM_STRUT_PARTIAL; verify Xfwm4 updates _NET_WORKAREA as expected.
- [ ] Normal and maximized windows respect the reserved area.
- [ ] Removing or closing the mask restores the previous work area without a RandR change.
- [ ] A mask process crash does not leave a persistent strut or changed display configuration.
- [ ] Test fullscreen applications, lock screen, notifications, screenshots, suspend/resume and multiple monitors.
- [ ] If EWMH reservation is unsupported or inconsistent, mask activation is refused and geometry-only mode remains available.
- [ ] No Apply control is added until an XRandR crop strategy and independent rollback have been tested on supported hardware.

### G.1 Tests automatisés Screen Mask — sans serveur graphique

- [ ] La CI compile `screen-mask.py`, `screen_mask_core.py` et les tests.
- [ ] Les tests unitaires détectent correctement les sorties RandR actives.
- [ ] Les tests refusent zéro sortie, plusieurs sorties et une géométrie ne couvrant pas le bureau racine.
- [ ] Les tests valident les quatre bords, les limites de taille et les 12 valeurs EWMH.
- [ ] Exécuter localement : `python3 -m unittest discover -s tests -p "test_screen_mask_core.py" -v`.
- [ ] Les résultats CI sont verts avant tout essai graphique.

## H. Contrôles rapides — fonctions futures

- [ ] Wi-Fi : scan, sélection et connexion aux réseaux enregistrés.
- [ ] Bluetooth : sélection parmi plusieurs adaptateurs, appairage et gestion des appareils.
- [ ] Audio : profils, balance, effets et routage avancé.
- [ ] Luminosité : contrôle seulement si interface matérielle disponible et autorisée par les permissions de la session.
- [ ] Game Mode : état et profil synchronisés avec le service Phoenix.
- [ ] Profils d'alimentation : uniquement ceux pris en charge.
- [ ] Navigation clavier, focus visible et annonces accessibles.
- [ ] Erreurs de backend présentées sans blocage du bureau.

## I. Machine virtuelle — comportement et stabilité

- [ ] Vérifier les journaux XFCE et LightDM.
- [ ] Vérifier l'absence de plugins manquants dans la barre.
- [ ] Vérifier que la configuration de /etc/skel est bien appliquée au compte Live.
- [ ] Vérifier que les fichiers Whisker, Docklike, Notifyd et la capsule système sont bien chargés.
- [ ] Vérifier le comportement après fermeture puis réouverture de session.
- [ ] Vérifier le comportement avec une résolution 1366×768.\n- [ ] Rejeter tout rendu qui conserve le fond Debian, une barre inférieure longue ou une grande zone vide dans le dock.
- [ ] Clavier et souris fonctionnent.
- [ ] Réseau virtuel fonctionnel.
- [ ] Audio virtuel fonctionnel.
- [ ] Arrêt et redémarrage corrects.
- [ ] Aucun accès à un disque hôte n'est demandé.

## J. Matériel cible — uniquement après validation en VM

- [ ] Identifier précisément CPU, GPU, Wi-Fi, Bluetooth et contrôleurs.
- [ ] Confirmer le pilote Intel i915 et le rendu Mesa.
- [ ] Vérifier l'accélération matérielle et Vulkan si disponible.
- [ ] Tester Wi-Fi et Bluetooth.
- [ ] Tester haut-parleurs, casque, microphone et réglage du volume.
- [ ] Vérifier pavé tactile et gestes disponibles.
- [ ] Vérifier webcam, USB, veille et reprise.
- [ ] Examiner températures et capteurs disponibles.
- [ ] Vérifier la lisibilité sur la zone visible de l'écran.

## K. Mesures

Consigner mémoire au repos, temps de démarrage, taille ISO, périphériques non reconnus, erreurs système et comportement thermique.

## L. Règles de sécurité

- Le prototype 0.1 est une session Live, pas un installateur.
- Ne pas lancer d'installation sur le disque interne.
- Ne pas modifier les partitions Windows.
- Ne pas écrire sur les volumes NTFS de l'utilisateur.
- Toute étape d'installation future devra avoir son propre plan de validation et une approbation explicite.

## Rapport de test

Pour chaque essai, noter la date, la version de l'ISO, l'environnement (VM ou matériel), le résultat (réussi/échoué/non testé), les étapes suivies et les journaux utiles expurgés de toute donnée personnelle.
