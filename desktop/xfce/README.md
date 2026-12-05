# Bureau Phoenix — base XFCE

## Objectif visuel

La direction artistique est définie dans [le système visuel Phoenix](../../docs/design-system.md). La référence combine la clarté de Windows 11, la navigation orientée gaming de SteamOS et une touche futuriste discrète. Pas de néons omniprésents, de dégradés décoratifs ni d'effets « IA ».

## Thème Phoenix intégré au prototype

Le thème local est installé dans `build/live-image/config/includes.chroot/usr/share/themes/Phoenix/` :
- `gtk-3.0/gtk.css` : palette et composants GTK 3 ;
- `gtk-4.0/gtk.css` : mêmes tokens pour GTK 4 ;
- `xfwm4/themerc` : décorations de fenêtres ;
- `index.theme` : métadonnées du thème.

Le profil Live sélectionne maintenant le thème GTK **Phoenix** et les décorations Xfwm4 **Phoenix**. Les tokens reprennent la palette approuvée : `#15191F`, `#202630`, `#303B49`, `#E8EDF3`, `#F08A36`, `#75B99A` et `#D8B66A`. L'orange est réservé aux actions principales et au focus.

Les icônes et le curseur Adwaita restent provisoires. Aucun jeu d'icônes Phoenix personnalisé n'est encore intégré.

## Menu Phoenix — premier profil

Le prototype utilise **Whisker Menu**, fourni par Debian 13 via `xfce4-whiskermenu-plugin` : recherche intégrée, catégories, favoris réorganisables, applications récentes et accès aux paramètres/verrouillage/déconnexion. Son moteur ne constitue pas encore la recherche globale Phoenix.

## Notifications et contrôles rapides

Le prototype s'appuie sur XFCE Notify Daemon et son plugin d'historique. L'interface Phoenix finale conservera deux onglets distincts : **Notifications** et **Contrôles rapides**.

**Important :** les deux onglets Phoenix ne sont pas encore développés et les bascules ne sont pas encore reliées aux services système.

## État du prototype Live

La configuration est injectée depuis `build/live-image/config/includes.chroot/etc/skel/.config/xfce4/`. Elle comprend le fond SVG Phoenix, le thème GTK 3/4 Phoenix, les décorations Xfwm4 Phoenix, la barre inférieure compacte, le menu Whisker renommé et les plugins de barre habituels.

## Limites et validation

- Le menu utilise encore l'apparence et le moteur standard de Whisker.
- Les icônes et le curseur Adwaita sont des solutions provisoires.
- La recherche globale, le centre de notifications Phoenix et ses contrôles rapides restent à développer.
- Le thème vient d'être intégré aux fichiers de l'image, mais son rendu réel doit être vérifié dans une session Debian 13 XFCE.
- Le thème clair, les icônes Phoenix et la personnalisation unifiée restent à concevoir.

Ne pas déclarer un rendu comme validé avant la construction et le test de l'ISO, notamment à 1366×768.
