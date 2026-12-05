#!/usr/bin/env python3
"""Phoenix Gaming Mode — GTK4 profile launcher prototype."""
import os
import time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk
import core

CSS = """
window, .background { background: #15191F; color: #E8EDF3; }
headerbar { background: #202630; color: #E8EDF3; border: 0; border-bottom: 1px solid #303B49; min-height: 54px; }
headerbar title { color: #E8EDF3; font-weight: 700; }
.title { color: #E8EDF3; font-weight: 700; font-size: 1.45em; }
.eyebrow { color: #F08A36; font-size: 0.72em; font-weight: 700; letter-spacing: 0.12em; }
.muted { color: #AAB5C2; }
.card { background: #202630; border: 1px solid #303B49; border-radius: 12px; padding: 16px; }
.metric-card { background: #202630; border: 1px solid #303B49; border-radius: 10px; padding: 12px 14px; }
.metric-value { color: #E8EDF3; font-weight: 650; }
.section-title { color: #E8EDF3; font-weight: 650; font-size: 1.02em; }
.accent { color: #F08A36; font-weight: 600; }
.status-info { color: #AAB5C2; }
.status-success { color: #75B99A; font-weight: 600; }
.status-warning { color: #D8B66A; font-weight: 600; }
.status-error { color: #E58A83; font-weight: 600; }
messagedialog { background: #202630; color: #E8EDF3; }
messagedialog .title { color: #E8EDF3; font-weight: 700; }
messagedialog label { color: #E8EDF3; }
button { min-height: 36px; padding: 5px 12px; }
button:hover { background: #303B49; }
button.suggested-action { background: #F08A36; color: #15191F; font-weight: 700; border-color: #F08A36; }
button.suggested-action:hover { background: #F5A45F; }
entry { min-height: 36px; }
dropdown, entry, checkbutton { color: #E8EDF3; }
scrolledwindow { background: transparent; }
"""

class GamingMode(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.phoenixos.GamingMode",
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.config_path = core.config_path_from_env()
        self.config = core.load_config(self.config_path)
        self.process = None
        self.widgets = {}
        self.previous_cpu = None
        self.previous_gpu = {}
        self.launch_pid = None
        self.launch_starttime = None
        self.session_state = "inactive"
        self.tracked_processes = {}
        self.launcher_finished = False
        self.session_profile = None
        self.process_baseline = {}
        self.delegated_processes = {}
        self.steam_game_seen = False
        self.launcher_finished_at = None
        self.notification_focus = core.XfceNotificationFocus()
        self.fullscreen_focus_requested = False
        self.fullscreen_focus = core.FullscreenNotificationFocus(self.notification_focus)
        self.performance_session = core.CpuGovernorSession(
            core.performance_state_path_from_env())
        self.window = None

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        self.window = window
        window.set_title("Phoenix Gaming Mode")
        window.set_default_size(620, 600)
        css = Gtk.CssProvider()
        css.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            window.get_display(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        header = Gtk.HeaderBar()
        header_title = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        eyebrow = Gtk.Label(label="PHOENIX OS  /  PLAY", xalign=0)
        eyebrow.add_css_class("eyebrow")
        header_name = Gtk.Label(label="Gaming Mode", xalign=0)
        header_name.add_css_class("title")
        header_title.append(eyebrow)
        header_title.append(header_name)
        header.set_title_widget(header_title)
        window.set_titlebar(header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        root.set_margin_top(22)
        root.set_margin_bottom(24)
        root.set_margin_start(24)
        root.set_margin_end(24)

        heading = Gtk.Label(label="Ta session de jeu", xalign=0)
        heading.add_css_class("title")
        root.append(heading)
        intro = Gtk.Label(
            label="Choisis un profil, configure son lanceur et démarre ton jeu.",
            xalign=0, wrap=True)
        intro.add_css_class("muted")
        root.append(intro)

        metrics = Gtk.Grid()
        metrics.set_column_homogeneous(True)
        metrics.set_column_spacing(10)
        metrics.set_hexpand(True)
        for index, (key, label) in enumerate((
            ("cpu_metric", "CPU"),
            ("memory_metric", "MÉMOIRE"),
            ("temperature_metric", "TEMPÉRATURE"),
        )):
            metric_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
            metric_card.add_css_class("metric-card")
            metric_name = Gtk.Label(label=label, xalign=0)
            metric_name.add_css_class("eyebrow")
            self.widgets[key] = Gtk.Label(label="—", xalign=0, wrap=True)
            self.widgets[key].add_css_class("metric-value")
            metric_card.append(metric_name)
            metric_card.append(self.widgets[key])
            metrics.attach(metric_card, index, 0, 1, 1)
        root.append(metrics)
        self.widgets["metrics_note"] = Gtk.Label(
            label="Mesures locales du système ; température affichée uniquement si un capteur est exposé.",
            xalign=0, wrap=True)
        self.widgets["metrics_note"].add_css_class("muted")
        root.append(self.widgets["metrics_note"])


        gpu_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        gpu_card.add_css_class("card")
        gpu_heading = Gtk.Label(label="GPU & GRAPHISMES", xalign=0)
        gpu_heading.add_css_class("eyebrow")
        gpu_card.append(gpu_heading)
        for key, label in (
            ("gpu_identity", "Périphérique et pilote"),
            ("gpu_activity", "Activité des moteurs"),
            ("gpu_memory", "Mémoire graphique exposée"),
        ):
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            row_label = Gtk.Label(label=label, xalign=0)
            row_label.add_css_class("muted")
            self.widgets[key] = Gtk.Label(label="Détection…", xalign=0, wrap=True)
            self.widgets[key].add_css_class("metric-value")
            row.append(row_label)
            row.append(self.widgets[key])
            gpu_card.append(row)
        self.widgets["gpu_note"] = Gtk.Label(
            label="Les GPU intégrés partagent la mémoire système. Les compteurs et la mémoire affichés dépendent du pilote ; une donnée absente ne signifie pas que le GPU est inactif.",
            xalign=0, wrap=True)
        self.widgets["gpu_note"].add_css_class("muted")
        for key, label in (
            ("gpu_opengl", "Renderer OpenGL actif"),
            ("gpu_vulkan", "Périphérique Vulkan"),
            ("gpu_rendering_status", "Diagnostic du rendu"),
        ):
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            row_label = Gtk.Label(label=label, xalign=0)
            row_label.add_css_class("muted")
            self.widgets[key] = Gtk.Label(label="Vérification à venir…", xalign=0, wrap=True)
            self.widgets[key].add_css_class("metric-value")
            row.append(row_label)
            row.append(self.widgets[key])
            gpu_card.append(row)
        gpu_card.append(self.widgets["gpu_note"])
        root.append(gpu_card)

        performance_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        performance_card.add_css_class("card")
        performance_heading = Gtk.Label(label="Performances", xalign=0)
        performance_heading.add_css_class("section-title")
        performance_card.append(performance_heading)
        performance_names = ["Équilibré", "Performance", "Économie"]
        self.widgets["performance_dropdown"] = Gtk.DropDown(
            model=Gtk.StringList.new(performance_names))
        self.widgets["performance_dropdown"].connect(
            "notify::selected", self._on_performance_profile_changed)
        performance_card.append(self.widgets["performance_dropdown"])
        self.widgets["performance_policy"] = Gtk.Label(
            label="Équilibré — profil indicatif, aucun réglage système modifié.",
            xalign=0, wrap=True)
        self.widgets["performance_policy"].add_css_class("muted")
        performance_card.append(self.widgets["performance_policy"])
        self.widgets["performance_capabilities"] = Gtk.Label(
            label="Détection des capacités énergétiques…", xalign=0, wrap=True)
        self.widgets["performance_capabilities"].add_css_class("muted")
        performance_card.append(self.widgets["performance_capabilities"])
        performance_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.widgets["apply_performance"] = Gtk.Button(
            label="Appliquer pour cette session…")
        self.widgets["apply_performance"].connect(
            "clicked", self._on_apply_performance_clicked)
        self.widgets["restore_performance"] = Gtk.Button(
            label="Restaurer les réglages")
        self.widgets["restore_performance"].connect(
            "clicked", self._on_restore_performance_clicked)
        performance_actions.append(self.widgets["apply_performance"])
        performance_actions.append(self.widgets["restore_performance"])
        performance_card.append(performance_actions)
        root.append(performance_card)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.add_css_class("card")
        profile_heading = Gtk.Label(label="Configuration du jeu", xalign=0)
        profile_heading.add_css_class("section-title")
        card.append(profile_heading)
        self.widgets["profile_model"] = Gtk.StringList.new(
            [p["name"] for p in self.config["profiles"]])
        dropdown = Gtk.DropDown(model=self.widgets["profile_model"])
        dropdown.connect("notify::selected", self._on_profile_changed)
        self.widgets["profile_dropdown"] = dropdown
        card.append(dropdown)

        self.widgets["description"] = Gtk.Label(label="", xalign=0, wrap=True)
        self.widgets["description"].add_css_class("muted")
        card.append(self.widgets["description"])
        card.append(Gtk.Label(label="Commande de lancement", xalign=0))
        self.widgets["command"] = Gtk.Entry()
        self.widgets["command"].set_placeholder_text(
            'Ex. steam, ou "/chemin/vers/Mon jeu" --option')
        card.append(self.widgets["command"])
        help_text = Gtk.Label(
            label="Commande exécutée directement, sans shell. Mets entre guillemets les chemins contenant des espaces.",
            xalign=0, wrap=True)
        help_text.add_css_class("muted")
        card.append(help_text)
        card.append(Gtk.Label(
            label="Noms des exécutables à reconnaître (facultatif)", xalign=0))
        self.widgets["process_names"] = Gtk.Entry()
        self.widgets["process_names"].set_placeholder_text(
            "Ex. gameclient, game.exe (séparés par des virgules)")
        card.append(self.widgets["process_names"])
        process_help = Gtk.Label(
            label="Correspondance exacte parmi les processus lancés par Phoenix. Saisis des noms de fichiers exécutables, pas des commandes.",
            xalign=0, wrap=True)
        process_help.add_css_class("muted")
        card.append(process_help)

        self.widgets["gamemode"] = Gtk.CheckButton(
            label="Utiliser Feral GameMode si installé")
        self.widgets["mangohud"] = Gtk.CheckButton(
            label="Afficher MangoHud si installé (FPS et métriques compatibles)")
        card.append(self.widgets["gamemode"])
        card.append(self.widgets["mangohud"])
        self.widgets["notification_focus"] = Gtk.CheckButton(
            label="Activer Ne pas déranger pendant toute la session (optionnel)")
        self.widgets["notification_focus"].connect(
            "toggled", self._on_focus_option_toggled, "session")
        card.append(self.widgets["notification_focus"])
        self.widgets["fullscreen_notification_focus"] = Gtk.CheckButton(
            label="Activer Ne pas déranger uniquement en plein écran")
        self.widgets["fullscreen_notification_focus"].connect(
            "toggled", self._on_focus_option_toggled, "fullscreen")
        card.append(self.widgets["fullscreen_notification_focus"])
        notification_help = Gtk.Label(
            label="Les deux modes sont exclusifs. Le mode plein écran exige une fenêtre X11 active dont le PID correspond à un processus de jeu suivi par Phoenix. Les notifications masquées restent consultables dans l’historique.",
            xalign=0, wrap=True)
        notification_help.add_css_class("muted")
        card.append(notification_help)
        root.append(card)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        save = Gtk.Button(label="Enregistrer le profil")
        save.connect("clicked", self._save_profile)
        buttons.append(save)
        launch = Gtk.Button(label="Lancer le jeu")
        launch.add_css_class("suggested-action")
        launch.connect("clicked", self._launch_game)
        buttons.append(launch)
        root.append(buttons)

        session_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        session_card.add_css_class("card")
        session_heading = Gtk.Label(label="ÉTAT DE SESSION", xalign=0)
        session_heading.add_css_class("eyebrow")
        session_card.append(session_heading)
        self.widgets["session_state"] = Gtk.Label(label="Session inactive", xalign=0, wrap=True)
        self.widgets["session_state"].add_css_class("section-title")
        session_card.append(self.widgets["session_state"])
        self.widgets["session_detail"] = Gtk.Label(
            label="Aucun jeu ou lanceur suivi par Phoenix.", xalign=0, wrap=True)
        self.widgets["session_detail"].add_css_class("muted")
        session_card.append(self.widgets["session_detail"])
        self.widgets["stop_launcher"] = Gtk.Button(label="Arrêter le lanceur…")
        self.widgets["stop_launcher"].set_sensitive(False)
        self.widgets["stop_launcher"].connect("clicked", self._on_stop_launcher_clicked)
        session_card.append(self.widgets["stop_launcher"])
        stop_help = Gtk.Label(
            label="Seul le processus racine sera ciblé. Si la commande lancée est directement le jeu, celui-ci sera arrêté. Les processus enfants ne sont pas ciblés. Indisponible pour Steam.",
            xalign=0, wrap=True)
        stop_help.add_css_class("muted")
        session_card.append(stop_help)
        root.append(session_card)

        self.widgets["status"] = Gtk.Label(
            label="Prêt — aucun lanceur démarré par Phoenix.", xalign=0, wrap=True)
        self.widgets["status"].add_css_class("status-info")
        root.append(self.widgets["status"])
        self.widgets["activity"] = Gtk.Label(
            label="Activité : aucune session lancée par Phoenix.",
            xalign=0, wrap=True)
        self.widgets["activity"].add_css_class("muted")
        root.append(self.widgets["activity"])
        note = Gtk.Label(
            label="Cette première version ne modifie ni le gouverneur CPU, ni les priorités système, ni les services en arrière-plan. Elle ne promet aucun gain de FPS.",
            xalign=0, wrap=True)
        note.add_css_class("muted")
        root.append(note)
        scroll.set_child(root)
        window.set_child(scroll)

        shortcuts = Gtk.Label(
            label="Raccourcis : Ctrl+S · Enregistrer le profil    Ctrl+Entrée · Lancer le jeu",
            xalign=0, wrap=True)
        shortcuts.add_css_class("muted")
        root.append(shortcuts)

        self._register_keyboard_shortcuts()
        window.present()
        self._load_selected_profile()
        self._refresh_performance_capabilities()
        self._refresh_metrics()
        self._refresh_gpu_metrics()
        GLib.timeout_add_seconds(2, self._refresh_metrics)
        GLib.timeout_add_seconds(2, self._refresh_gpu_metrics)
        GLib.timeout_add_seconds(8, self._refresh_graphics_api)
        GLib.timeout_add_seconds(30, self._refresh_graphics_api)

    def _register_keyboard_shortcuts(self):
        """Register application-wide shortcuts through native GTK accelerators."""
        actions = (
            ("save-profile", "<Primary>s", self._shortcut_save_profile),
            ("launch-game", "<Primary>Return", self._shortcut_launch_game),
        )
        for name, accelerator, callback in actions:
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            self.add_action(action)
            self.set_accels_for_action("app." + name, [accelerator])

    def _shortcut_save_profile(self, _action, _parameter):
        self._save_profile(None)

    def _shortcut_launch_game(self, _action, _parameter):
        self._launch_game(None)

    def _set_session_state(self, state, detail=""):
        """Show only process states supported by the current launch observation."""
        labels = {
            "inactive": "Session inactive",
            "preparing": "Préparation",
            "running": "Jeu en cours",
            "closing": "Fermeture",
            "finished": "Session terminée",
        }
        if state not in labels:
            raise ValueError("Unknown gaming session state: " + str(state))
        self.session_state = state
        label = self.widgets.get("session_state")
        if label is not None:
            label.set_text(labels[state])
        detail_label = self.widgets.get("session_detail")
        if detail_label is not None:
            detail_label.set_text(detail or {
                "inactive": "Aucun jeu ou lanceur suivi par Phoenix.",
                "preparing": "Lancement demandé ; recherche d’un processus de jeu confirmé.",
                "running": "Un processus correspondant au jeu est actif.",
                "closing": "Le lanceur est terminé ; vérification des processus encore actifs.",
                "finished": "Les processus suivis sont terminés.",
            }[state])

    def _set_status(self, message, tone="info"):
        """Update the session message with a restrained semantic status color."""
        label = self.widgets.get("status")
        if label is None:
            return
        for css_class in ("status-info", "status-success", "status-warning", "status-error"):
            label.remove_css_class(css_class)
        label.add_css_class("status-" + tone)
        label.set_text(message)

    def _present_confirmation(self, title, message, confirm_label, callback, *callback_args):
        """Present a consistently styled, explicit confirmation dialog."""
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text=title,
        )
        dialog.set_title("Phoenix OS · Confirmation")
        dialog.set_secondary_text(message)
        dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)
        confirm = dialog.add_button(confirm_label, Gtk.ResponseType.ACCEPT)
        confirm.add_css_class("suggested-action")
        dialog.connect("response", callback, *callback_args)
        dialog.present()

    def _refresh_metrics(self):
        try:
            metrics = core.read_system_metrics(self.previous_cpu)
            self.last_metrics = metrics
            self.previous_cpu = metrics["cpu_counters"]
            cpu = metrics["cpu_percent"]
            self.widgets["cpu_metric"].set_text(
                (str(cpu) + " %" if cpu is not None else "Mesure…"))
            memory = metrics["memory"]
            self.widgets["memory_metric"].set_text(
                "{} / {} Mio  ·  {} %".format(memory["used_mib"], memory["total_mib"], memory["percent"]))
            temperature = metrics["temperature_c"]
            self.widgets["temperature_metric"].set_text(
                "{} °C".format(temperature) if temperature is not None else "Non disponible")
            self.widgets["metrics_note"].set_text(
                "Mesures locales actualisées toutes les 2 secondes. Température : capteur système disponible uniquement.")
            self._refresh_performance_policy(metrics)
        except (OSError, ValueError) as error:
            self.widgets["metrics_note"].set_text("Mesures indisponibles : " + str(error))
        return GLib.SOURCE_CONTINUE

    def _refresh_gpu_metrics(self):
        try:
            status = core.read_gpu_status(previous=self.previous_gpu)
            self.previous_gpu = status["next_sample"]
            if not status["detected"]:
                self.widgets["gpu_identity"].set_text("Aucun périphérique DRM détecté")
                self.widgets["gpu_activity"].set_text("Compteurs indisponibles")
                self.widgets["gpu_memory"].set_text("Non exposée par le pilote")
                self.widgets["gpu_note"].set_text(
                    "Aucun périphérique DRM détecté. Cela peut signaler un pilote absent ou une interface non exposée ; ce n’est pas une preuve d’absence de GPU.")
                return GLib.SOURCE_CONTINUE
            descriptions, activities, memories = [], [], []
            for item in status["devices"]:
                descriptions.append("{} · {}:{} · pilote {}".format(
                    item["card"], item["vendor_id"] or "fabricant inconnu",
                    item["device_id"] or "modèle inconnu", item["driver"]))
                if item["engines"]:
                    for name, engine in sorted(item["engines"].items()):
                        value = engine["utilization_percent"]
                        activities.append("{} : {}".format(
                            name, "{} %".format(value) if value is not None else "échantillonnage…"))
                else:
                    activities.append(item["card"] + " : compteurs non exposés")
                memory = item["memory"]
                if "vram_used_bytes" in memory:
                    memories.append("VRAM : {} Mio".format(core.format_mib(memory["vram_used_bytes"])))
                if "gtt_used_bytes" in memory:
                    text = "GTT : {} Mio utilisés".format(core.format_mib(memory["gtt_used_bytes"]))
                    if "gtt_total_bytes" in memory:
                        text += " / {} Mio".format(core.format_mib(memory["gtt_total_bytes"]))
                    memories.append(text)
            self.widgets["gpu_identity"].set_text(" ; ".join(descriptions))
            self.widgets["gpu_activity"].set_text(
                " · ".join(activities) if activities else "Compteurs non exposés par le pilote")
            self.widgets["gpu_memory"].set_text(
                " · ".join(memories) if memories else "Mémoire dédiée/partagée non exposée")
            self.widgets["gpu_note"].set_text(
                "Mesures DRM/sysfs. GTT indique des allocations adressables par le GPU, pas la quantité exacte de RAM physique occupée. Le moteur Render/3D est le meilleur indicateur de charge de jeu lorsqu’il est exposé. Le renderer OpenGL/Vulkan réellement utilisé devra être vérifié pendant un jeu.")
        except (OSError, ValueError) as error:
            self.widgets["gpu_note"].set_text("Diagnostic GPU indisponible : " + str(error))
        return GLib.SOURCE_CONTINUE


    def _refresh_graphics_api(self):
        try:
            status = core.detect_graphics_renderers()
            gl, vk = status["opengl"], status["vulkan"]
            self.widgets["gpu_opengl"].set_text(
                "{} · {} · {}".format(gl["renderer"] or gl["reason"],
                                      gl["vendor"] or "fabricant inconnu",
                                      gl["version"] or "version inconnue"))
            self.widgets["gpu_vulkan"].set_text(
                "{} · {}".format(vk["device"] or vk["reason"],
                                 vk["driver"] or "pilote non identifié"))
            software = [api for api, data in (("OpenGL", gl), ("Vulkan", vk))
                        if data["software_renderer"] is True]
            hardware = [api for api, data in (("OpenGL", gl), ("Vulkan", vk))
                        if data["software_renderer"] is False]
            if software:
                message = "Attention : rendu logiciel détecté pour " + " et ".join(software) + "."
            elif hardware:
                message = "Renderer matériel identifié pour " + " et ".join(hardware) + "."
            else:
                message = "Impossible de conclure : outils absents, session graphique indisponible ou renderer non identifié."
            self.widgets["gpu_rendering_status"].set_text(message)
        except (OSError, ValueError, KeyError) as error:
            self.widgets["gpu_rendering_status"].set_text("Diagnostic API indisponible : " + str(error))
        return GLib.SOURCE_CONTINUE

    def _refresh_performance_capabilities(self):
        capabilities = core.detect_performance_capabilities()
        self.performance_capabilities = capabilities
        plan = core.build_performance_plan(
            self._selected_performance_profile(), capabilities)
        backend = capabilities["selected_backend"] or "aucun"
        cpu_count = len(capabilities["cpufreq"])
        power_state = capabilities["power_profiles"].get("current") or "état inconnu"
        game_mode = "disponible" if capabilities["gamemode"]["available"] else "absent"
        message = "Détection : " + backend + " ; interfaces cpufreq : " + str(cpu_count)
        if capabilities["power_profiles"]["available"]:
            message += " ; profil énergétique : " + power_state
        message += " ; Feral GameMode : " + game_mode + ". "
        if plan["actions"]:
            message += "Plan indicatif : " + str(len(plan["actions"])) + " action(s) possible(s)."
        else:
            message += "Aucune action sûre identifiée pour ce profil."
        message += " Aucun changement appliqué."
        if self.performance_session.has_pending_session():
            message += " Une restauration est en attente."
        self.widgets["performance_capabilities"].set_text(message)
        can_apply = (capabilities["selected_backend"] == "cpufreq"
                     and bool(plan["actions"])
                     and not self.performance_session.has_pending_session()
                     and self.launch_pid is None)
        self.widgets["apply_performance"].set_sensitive(can_apply)
        self.widgets["restore_performance"].set_sensitive(
            self.performance_session.has_pending_session())

    def _on_apply_performance_clicked(self, _button):
        if self.launch_pid is not None:
            self._set_status(
                "Arrête le jeu avant de modifier le profil énergétique.")
            return
        profile_id = self._selected_performance_profile()
        plan = core.build_performance_plan(
            profile_id, getattr(self, "performance_capabilities", {}))
        if not plan["actions"] or plan["actions"][0].get("backend") != "cpufreq":
            self.widgets["status"].set_text(
                "Aucune optimisation cpufreq vérifiée n’est disponible.")
            return
        action = plan["actions"][0]
        message = (
            "Phoenix va modifier le gouverneur CPU sur "
            + ", ".join(action.get("cpus", [])) + " : "
            + action.get("target", "") + ".\n\n"
            "Les valeurs originales seront sauvegardées. Elles seront restaurées "
            "à la fin de la session ou à la fermeture de Gaming Mode. "
            "Si un autre programme ou toi-même changez le réglage entre-temps, "
            "Phoenix ne l’écrasera pas. Continuer ?"
        )
        self._present_confirmation(
            "Appliquer le profil de performances ?",
            message,
            "Appliquer temporairement",
            self._on_apply_performance_response,
            profile_id,
        )

    def _on_apply_performance_response(self, dialog, response, profile_id):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        try:
            result = self.performance_session.apply(profile_id)
            if result["status"] == "active":
                self.widgets["status"].set_text(
                    "Optimisation temporaire appliquée. Les réglages seront restaurés à la fin de la session.")
            else:
                self.widgets["status"].set_text(
                    "Le système utilise déjà le réglage demandé ; aucune modification nécessaire.")
        except (OSError, ValueError, RuntimeError) as error:
            self.widgets["status"].set_text(
                "Optimisation non appliquée : " + str(error))
        self._refresh_performance_capabilities()

    def _on_restore_performance_clicked(self, _button):
        self._confirm_performance_recovery()

    def _confirm_performance_recovery(self):
        inspection = self.performance_session.inspect_pending_session()
        if inspection["status"] == "none":
            self.widgets["status"].set_text("Aucune récupération en attente.")
            self._refresh_performance_capabilities()
            return
        if inspection["status"] == "invalid":
            self.widgets["status"].set_text(
                "État de récupération illisible ou non reconnu ; aucun réglage n’a été modifié. "
                "Le fichier est conservé pour diagnostic.")
            return
        details = (
            str(inspection["restorable"]) + " réglage(s) encore à la valeur appliquée par Phoenix ; "
            + str(inspection["already_original"]) + " déjà revenu(s) à l’ancienne valeur ; "
            + str(len(inspection["conflicts"])) + " conflit(s) ou interface(s) indisponible(s)."
        )
        if inspection["conflicts"]:
            details += "\nLes réglages divergents seront préservés, sans être écrasés."
        message = (
            "Une session temporaire de performances semble avoir été interrompue. "
            "Phoenix a inspecté l’état enregistré sans rien modifier.\n\n"
            + details
            + "\n\nSi tu confirmes, Phoenix restaurera uniquement les valeurs encore égales "
            "à celles qu’il avait appliquées. Les autres resteront inchangées."
        )
        self._present_confirmation(
            "Restaurer les réglages précédents ?",
            message,
            "Restaurer les valeurs sûres",
            self._on_performance_recovery_response,
        )

    def _on_performance_recovery_response(self, dialog, response):
        dialog.destroy()
        if response == Gtk.ResponseType.ACCEPT:
            self._restore_performance_session()

    def _restore_performance_session(self):
        try:
            result = self.performance_session.restore()
            if result["status"] == "needs-review":
                self.widgets["status"].set_text(
                    "Restauration partielle : réglages modifiés ailleurs préservés. Vérification requise pour : "
                    + ", ".join(result["conflicts"]))
            elif result["status"] == "restored":
                self.widgets["status"].set_text(
                    "Réglages CPU précédents restaurés.")
            else:
                self.widgets["status"].set_text(
                    "Aucun réglage temporaire à restaurer.")
        except (OSError, ValueError, RuntimeError) as error:
            self.widgets["status"].set_text(
                "Restauration impossible ; état conservé : " + str(error))
        self._refresh_performance_capabilities()

    def _selected_performance_profile(self):
        selected = self.widgets["performance_dropdown"].get_selected()
        return ("balanced", "performance", "economy")[selected]

    def _on_performance_profile_changed(self, _dropdown, _param):
        if "performance_policy" not in self.widgets:
            return
        self._refresh_performance_policy()
        if "performance_capabilities" in self.widgets:
            self._refresh_performance_capabilities()

    def _refresh_performance_policy(self, metrics=None):
        if metrics is None:
            metrics = getattr(self, "last_metrics", {})
        result = core.evaluate_performance_policy(
            self._selected_performance_profile(), metrics)
        profile_name = core.PERFORMANCE_PROFILES[result["requested_profile"]]["name"]
        message = profile_name + " — indicatif uniquement ; aucun réglage système modifié."
        if result["suggested_profile"] != result["requested_profile"]:
            suggested = core.PERFORMANCE_PROFILES[result["suggested_profile"]]["name"]
            message += " Conseil sécurité : passer sur " + suggested + "."
        if result["warnings"]:
            message += " " + " ".join(result["warnings"])
        self.widgets["performance_policy"].set_text(message)

    def _profile(self):
        index = self.widgets["profile_dropdown"].get_selected()
        return self.config["profiles"][index]

    def _on_profile_changed(self, _dropdown, _param):
        self._load_selected_profile()

    def _load_selected_profile(self):
        profile = self._profile()
        self.widgets["description"].set_text(profile["description"])
        self.widgets["command"].set_text(profile["command"])
        self.widgets["process_names"].set_text(
            ", ".join(profile.get("process_names", [])))

    def _save_profile(self, _button):
        profile = self._profile()
        profile["command"] = self.widgets["command"].get_text().strip()
        profile["process_names"] = [
            name.strip() for name in self.widgets["process_names"].get_text().split(",")
            if name.strip()
        ]
        try:
            core.save_config(self.config_path, self.config)
            self.widgets["status"].set_text(
                "Profil « " + profile["name"] + " » enregistré.")
        except (OSError, ValueError) as error:
            self.widgets["status"].set_text("Enregistrement impossible : " + str(error))


    def _on_focus_option_toggled(self, button, mode):
        if not button.get_active():
            return
        other_key = "fullscreen_notification_focus" if mode == "session" else "notification_focus"
        other = self.widgets.get(other_key)
        if other is not None and other.get_active():
            other.set_active(False)

    def _update_fullscreen_focus(self, snapshot):
        if not self.fullscreen_focus_requested:
            return
        profile = next(
            (item for item in self.config["profiles"] if item["id"] == self.session_profile),
            {"process_names": []})
        game_pids = core.collect_game_window_pids(
            snapshot, self.tracked_processes, profile.get("process_names", []),
            self.delegated_processes)
        transition = self.fullscreen_focus.update(game_pids)
        if transition is None:
            return
        event, result = transition
        if event == "entered":
            if result == "enabled":
                note = "Plein écran détecté : Ne pas déranger activé."
            else:
                note = "Plein écran détecté : Ne pas déranger était déjà actif."
            self.widgets["status"].set_text(note)
        elif event == "enter-error":
            self.widgets["status"].set_text(
                "Plein écran détecté, mais Ne pas déranger indisponible : " + result)
        elif event == "left":
            if result == "restored":
                self.widgets["status"].set_text(
                    "Sortie du plein écran : réglage Ne pas déranger précédent restauré.")
            elif result == "not-restored":
                self.widgets["status"].set_text(
                    "Sortie du plein écran : restauration Ne pas déranger à vérifier.")

    def _update_stop_launcher_sensitivity(self):
        button = self.widgets.get("stop_launcher")
        if button is None:
            return
        button.set_sensitive(
            self.launch_pid is not None
            and self.launch_starttime is not None
            and self.process is not None
            and not self.launcher_finished
            and self.session_profile != "steam"
        )

    def _on_stop_launcher_clicked(self, _button):
        if (self.launch_pid is None or self.launch_starttime is None
                or self.process is None or self.launcher_finished
                or self.session_profile == "steam"):
            self._set_status(
                "Arrêt indisponible : aucun lanceur non-Steam encore vérifié.",
                "warning")
            self._update_stop_launcher_sensitivity()
            return
        pid = self.launch_pid
        starttime = self.launch_starttime
        self._present_confirmation(
            "Arrêter ce lanceur ?",
            "Phoenix enverra SIGTERM uniquement au processus lanceur qu’il a démarré "
            "et dont l’identité sera revérifiée. Seul ce processus racine sera ciblé. "
            "Si la commande lancée est directement le jeu, celui-ci sera arrêté. "
            "Les processus enfants ne seront pas ciblés. Continuer ?",
            "Envoyer SIGTERM",
            self._on_stop_launcher_response,
            pid,
            starttime,
        )

    def _on_stop_launcher_response(self, dialog, response, pid, starttime):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        if (pid != self.launch_pid or starttime != self.launch_starttime
                or self.process is None or self.launcher_finished):
            self._set_status(
                "Arrêt annulé : le lanceur suivi a changé ou s’est déjà terminé.",
                "warning")
            self._update_stop_launcher_sensitivity()
            return
        result = core.terminate_process_if_identity(pid, starttime)
        messages = {
            "signalled": ("SIGTERM envoyé au processus racine. Les processus enfants ne sont pas ciblés.", "info"),
            "already-exited": ("Le lanceur est déjà terminé ; aucun autre processus n’a été touché.", "warning"),
            "identity-mismatch": ("Identité du processus différente ; aucun signal envoyé.", "error"),
            "unsupported": ("Arrêt sécurisé indisponible : le noyau ou Python ne fournit pas pidfd.", "error"),
            "unavailable": ("Impossible de vérifier le processus ; aucun signal envoyé.", "error"),
            "signal-failed": ("Le signal n’a pas pu être envoyé ; aucun autre processus n’a été touché.", "error"),
            "invalid-identity": ("Identité du lanceur invalide ; aucun signal envoyé.", "error"),
        }
        message, tone = messages.get(result, ("Arrêt sécurisé refusé ; aucun autre processus n’a été touché.", "error"))
        self._set_status(message, tone)
        self._update_stop_launcher_sensitivity()

    def _launch_game(self, _button):
        if self.process is not None or self.tracked_processes or self.delegated_processes:
            self.widgets["status"].set_text(
                "Une session lancée par Phoenix est encore active.")
            return
        profile = self._profile()
        command = self.widgets["command"].get_text().strip()
        try:
            argv = core.build_launch_argv(
                command,
                self.widgets["gamemode"].get_active(),
                self.widgets["mangohud"].get_active())
            flags = (Gio.SubprocessFlags.STDOUT_SILENCE |
                     Gio.SubprocessFlags.STDERR_SILENCE)
            # Capture a baseline before launch for games delegated to an existing Steam daemon.
            baseline_snapshot = core.read_process_snapshot()
            notification_note = ""
            self.fullscreen_focus_requested = self.widgets["fullscreen_notification_focus"].get_active()
            self.fullscreen_focus.stop()
            if self.widgets["notification_focus"].get_active():
                try:
                    focus_result = self.notification_focus.enable()
                    if focus_result == "enabled":
                        notification_note = " Ne pas déranger activé pour cette session."
                    else:
                        notification_note = " Ne pas déranger était déjà activé ; état conservé."
                except Exception as error:
                    notification_note = " Mode notifications non activé : " + str(error)
            self._set_session_state("preparing", "Préparation du lanceur « " + profile["name"] + " »…")
            self.process = Gio.Subprocess.new(argv, flags)
            self.process_baseline = {
                pid: item["starttime"] for pid, item in baseline_snapshot.items()
            }
            self.launch_pid = int(self.process.get_identifier())
            launched = core.read_process_snapshot().get(self.launch_pid)
            self.launch_starttime = launched["starttime"] if launched else None
            self.tracked_processes = {}
            self.launcher_finished = False
            self.session_profile = profile["id"]
            self._update_stop_launcher_sensitivity()
            self._set_session_state("preparing", "Lanceur « " + profile["name"] + " » démarré ; aucun jeu confirmé pour le moment.")
            self._set_status("Lanceur démarré. Surveillance des processus." + notification_note, "info")
            self._refresh_activity()
            GLib.timeout_add_seconds(1, self._refresh_activity)
            self.process.wait_async(None, self._on_process_finished, profile["name"])
        except (ValueError, GLib.Error, OSError) as error:
            self.notification_focus.restore()
            self.process = None
            self.launch_pid = None
            self.launch_starttime = None
            self._update_stop_launcher_sensitivity()
            self._set_session_state("inactive")
            self._set_status("Impossible de lancer : " + str(error), "error")

    def _refresh_activity(self):
        if self.launch_pid is None:
            return GLib.SOURCE_REMOVE
        try:
            snapshot = core.read_process_snapshot()
            self.tracked_processes, details = core.collect_process_tree(
                snapshot, self.launch_pid, self.tracked_processes)
        except OSError as error:
            self.widgets["activity"].set_text("Activité : surveillance indisponible — " + str(error))
            return GLib.SOURCE_CONTINUE
        root_alive = self.launch_pid in snapshot
        child_count = sum(1 for item in details if item["pid"] != self.launch_pid)
        profile = next(
            (item for item in self.config["profiles"] if item["id"] == self.session_profile),
            {"process_names": []})
        matches = core.match_profile_processes(
            details, profile.get("process_names", []))
        delegated_matches = []
        if self.session_profile == "steam" and profile.get("process_names"):
            delegated_matches = core.match_new_user_processes(
                snapshot, self.process_baseline, profile.get("process_names", []),
                os.getuid())
        self.delegated_processes = {
            item["pid"]: item["starttime"] for item in delegated_matches
        }
        if delegated_matches:
            self.steam_game_seen = True
        self._update_fullscreen_focus(snapshot)
        if matches:
            names = ", ".join(sorted({item["matched_name"] for item in matches}))[:160]
            self._set_session_state("running", "Jeu confirmé dans l’arbre de processus Phoenix : " + names)
            self.widgets["activity"].set_text(
                "Exécutable configuré détecté dans l’arbre Phoenix : " + names)
        elif delegated_matches:
            self._set_session_state("running", "Processus de jeu correspondant détecté après le lancement Steam : " + ", ".join(sorted({item["matched_name"] for item in delegated_matches}))[:160] + ". Association temporelle, non garantie.")
            self.delegated_processes = {
                item["pid"]: item["starttime"] for item in delegated_matches
            }
            names = ", ".join(sorted({item["matched_name"] for item in delegated_matches}))[:160]
            self.widgets["activity"].set_text(
                "Nouveau processus correspondant détecté hors arbre : " + names +
                " (même utilisateur, apparu après le lancement ; association non garantie).")
        elif child_count:
            if self.launcher_finished:
                self._set_session_state("closing", "Le lanceur est terminé ; processus associés encore actifs.")
            else:
                self._set_session_state("preparing", "Lanceur actif ; aucun exécutable de jeu configuré confirmé.")
            names = ", ".join(item["name"] for item in details if item["pid"] != self.launch_pid)[:160]
            self.widgets["activity"].set_text(
                "Processus associés actifs : {} — {}".format(child_count, names))
        elif root_alive:
            self._set_session_state("preparing", "Lanceur actif ; aucun processus de jeu confirmé.")
            self.widgets["activity"].set_text("Activité : lanceur actif, aucun processus enfant détecté.")
        elif details:
            self._set_session_state("closing" if self.launcher_finished else "preparing", "Processus associés encore observés ; jeu non confirmé.")
            self.widgets["activity"].set_text("Activité : processus associé encore actif.")
        elif self.launcher_finished and not self.delegated_processes:
            waiting_for_steam = (
                self.session_profile == "steam" and not self.steam_game_seen
                and self.launcher_finished_at is not None
                and time.monotonic() - self.launcher_finished_at < 90
            )
            if waiting_for_steam:
                self._set_session_state(
                    "preparing",
                    "Steam a été ouvert ; attente d’un processus de jeu correspondant (90 s).")
                self.widgets["activity"].set_text(
                    "Activité : attente d’un jeu lancé par Steam (fenêtre de détection de 90 s).")
                return GLib.SOURCE_CONTINUE
            restore_result = self.fullscreen_focus.stop()
            if restore_result == "restored":
                self.widgets["status"].set_text(
                    "Session terminée. Réglage Ne pas déranger précédent restauré.")
            elif restore_result == "not-restored":
                self.widgets["status"].set_text(
                    "Session terminée. Le réglage Ne pas déranger n’a pas pu être restauré automatiquement.")
            self._set_session_state("finished", "Session « " + str(self.session_profile or "jeu") + " » terminée ; processus suivis absents.")
            self.widgets["activity"].set_text("Activité : session terminée.")
            if self.performance_session.has_pending_session():
                self._restore_performance_session()
            self.fullscreen_focus_requested = False
            self.launch_pid = None
            self.launch_starttime = None
            self.tracked_processes = {}
            self.process_baseline = {}
            self.delegated_processes = {}
            self.session_profile = None
            self.steam_game_seen = False
            self.launcher_finished_at = None
            self._refresh_performance_capabilities()
            return GLib.SOURCE_REMOVE
        else:
            self._set_session_state("preparing", "En attente du premier relevé de processus.")
            self.widgets["activity"].set_text("Activité : attente du premier relevé de processus…")
        return GLib.SOURCE_CONTINUE
    def do_shutdown(self):
        # Never leave an opt-in notification change behind if the UI closes.
        self.fullscreen_focus.stop()
        self.fullscreen_focus_requested = False
        if self.performance_session.has_pending_session():
            try:
                self.performance_session.restore()
            except (OSError, ValueError, RuntimeError):
                pass
        Gtk.Application.do_shutdown(self)

    def _on_process_finished(self, process, result, profile_name):
        try:
            process.wait_finish(result)
            status = "terminé" if process.get_successful() else "s’est terminé avec une erreur"
        except GLib.Error as error:
            status = "surveillance interrompue : " + str(error)
        self.process = None
        if self.session_profile == "steam" and not self.steam_game_seen:
            self._set_session_state(
                "preparing",
                "Client Steam " + status + " ; attente d’un jeu correspondant.")
        else:
            self._set_session_state(
                "closing",
                "Lanceur « " + profile_name + " » " + status + " ; vérification des processus associés.")
        self.launcher_finished = True
        self.launcher_finished_at = time.monotonic()
        self._update_stop_launcher_sensitivity()
        self.widgets["status"].set_text(
            "Le lanceur de « " + profile_name + " » " + status +
            ". Vérification des processus enfants encore actifs.")

if __name__ == "__main__":
    GamingMode().run(None)
