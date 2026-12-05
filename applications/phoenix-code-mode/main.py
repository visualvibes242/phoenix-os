#!/usr/bin/env python3
"""Phoenix Code Mode: lightweight, on-demand GTK4 workspace launcher."""
from __future__ import annotations

import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from core import (ToolCatalog, WorkspaceCatalog, WorkspaceSpec, DEFAULT_WORKSPACES, analyze_project_directory, inspect_project_environment, build_preparation_actions, start_preparation, launch_tool, validate_project_directory)
from history import ProjectHistory
from custom_profiles import CustomWorkspaceStore
from tool_settings import ToolSettingsStore

CSS = """
window { background: #15191F; color: #E8EDF3; }
headerbar { background: #202630; border: 0; min-height: 48px; }
.sidebar { background: #1A2028; border-right: 1px solid #303B49; }
.sidebar button { min-height: 42px; border-radius: 9px; margin: 2px 10px; }
.sidebar button:checked { background: #303B49; color: #F08A36; }
.page-title { color: #E8EDF3; font-size: 1.55em; font-weight: 700; }
.page-subtitle, .muted { color: #AAB5C2; }
.card { background: #202630; border: 1px solid #303B49; border-radius: 13px; padding: 16px; }
.card-title { color: #E8EDF3; font-weight: 650; font-size: 1.05em; }
.accent { color: #F08A36; font-weight: 700; }
.status-ok { color: #75B99A; }
.status-missing { color: #D8B66A; }
button.suggested-action { background: #F08A36; color: #15191F; font-weight: 650; }
button { min-height: 36px; }
"""

CATEGORY_LABELS = {
    "editor": "Éditeurs", "terminal": "Terminal", "language": "Langages",
    "version-control": "Versionnement", "remote-access": "Accès distant",
    "network": "Réseaux", "network-lab": "Laboratoires réseau", "3d": "Création 3D",
}
GUI_LAUNCHABLE = {"vscode", "terminal", "wireshark", "gns3", "packet-tracer", "blender"}


class PhoenixCodeMode(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="org.phoenixos.CodeMode",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.catalog = ToolCatalog()
        self.custom_profile_store = CustomWorkspaceStore()
        self.tool_settings_store = ToolSettingsStore()
        self.profile_load_error = None
        self.workspace_catalog = WorkspaceCatalog(self.catalog)
        self._reload_workspace_catalog()
        self.project_history = ProjectHistory()
        self.history_container = None
        self.active_workspace_id = None
        self.workspace_container = None
        self.custom_profile_container = None
        self.profile_name_entry = None
        self.profile_id_entry = None
        self.profile_description_entry = None
        self.profile_tool_checks = {}
        self.editing_profile_id = None
        self.project_path: Path | None = None
        self.analysis_container = None
        self.environment_container = None
        self.preparation_process = None
        self.preparation_cancel_button = None
        self.window = None
        self.content_stack = None
        self.status_label = None
        self.project_labels = []
        self.nav_buttons = {}
        self.tool_cards = {}

    def _reload_workspace_catalog(self):
        try:
            custom = self.custom_profile_store.list_profiles()
            self.workspace_catalog = WorkspaceCatalog(
                self.catalog, (*DEFAULT_WORKSPACES, *custom)
            )
            self.profile_load_error = None
        except (OSError, ValueError) as error:
            self.workspace_catalog = WorkspaceCatalog(self.catalog)
            self.profile_load_error = str(error)

    def do_activate(self):
        if self.window is not None:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("Phoenix Code Mode")
        self.window.set_default_size(1040, 720)
        self.window.set_size_request(760, 560)
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            self.window.get_display(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        shell = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        shell.append(self._build_sidebar())
        main_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        header = Gtk.HeaderBar()
        heading = Gtk.Label(label="PHOENIX  /  CODE MODE")
        heading.add_css_class("card-title")
        header.set_title_widget(heading)
        main_area.append(header)

        self.content_stack = Gtk.Stack()
        self.content_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.content_stack.set_transition_duration(130)
        self.content_stack.add_named(self._build_home_page(), "home")
        self.content_stack.add_named(self._build_projects_page(), "projects")
        self.content_stack.add_named(self._build_tools_page(), "tools")
        main_area.append(self.content_stack)

        self.status_label = Gtk.Label(label="Prêt · aucun outil lancé", xalign=0)
        self.status_label.set_margin_start(20)
        self.status_label.set_margin_end(20)
        self.status_label.set_margin_top(9)
        self.status_label.set_margin_bottom(9)
        self.status_label.add_css_class("muted")
        main_area.append(self.status_label)
        shell.append(main_area)
        self.window.set_child(shell)
        self.window.present()
        self.refresh_tools()

    def _build_sidebar(self):
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sidebar.set_size_request(205, -1)
        sidebar.add_css_class("sidebar")
        brand = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        brand.set_margin_top(22)
        brand.set_margin_start(18)
        brand.set_margin_bottom(18)
        logo = Gtk.Label(label="PHOENIX", xalign=0)
        logo.add_css_class("accent")
        sub = Gtk.Label(label="CODE MODE", xalign=0)
        sub.add_css_class("muted")
        brand.append(logo)
        brand.append(sub)
        sidebar.append(brand)
        for key, label in (
            ("home", "⌂   Vue d'ensemble"),
            ("projects", "▣   Projets"),
            ("tools", "⌘   Outils"),
        ):
            button = Gtk.ToggleButton(label=label)
            button.set_halign(Gtk.Align.FILL)
            button.connect("toggled", self._on_navigation, key)
            self.nav_buttons[key] = button
            sidebar.append(button)
        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)
        note = Gtk.Label(
            label="Les outils sont chargés uniquement à la demande.",
            wrap=True, xalign=0,
        )
        note.set_margin_start(16)
        note.set_margin_end(16)
        note.set_margin_bottom(18)
        note.add_css_class("muted")
        sidebar.append(note)
        self.nav_buttons["home"].set_active(True)
        return sidebar

    def _on_navigation(self, button, page_name):
        if not button.get_active():
            return
        for key, other in self.nav_buttons.items():
            if key != page_name:
                other.set_active(False)
        if self.content_stack is not None:
            self.content_stack.set_visible_child_name(page_name)

    def _show_page(self, name):
        self.nav_buttons[name].set_active(True)

    def _page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        page.set_margin_top(24)
        page.set_margin_bottom(24)
        page.set_margin_start(26)
        page.set_margin_end(26)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(page)
        scroll.set_vexpand(True)
        return scroll, page

    def _heading(self, parent, title, subtitle):
        title_label = Gtk.Label(label=title, xalign=0)
        title_label.add_css_class("page-title")
        parent.append(title_label)
        description = Gtk.Label(label=subtitle, xalign=0, wrap=True)
        description.add_css_class("page-subtitle")
        parent.append(description)

    def _card(self, title, description):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        card.add_css_class("card")
        heading = Gtk.Label(label=title, xalign=0)
        heading.add_css_class("card-title")
        body = Gtk.Label(label=description, xalign=0, wrap=True)
        body.add_css_class("muted")
        card.append(heading)
        card.append(body)
        return card

    def _build_home_page(self):
        scroll, page = self._page()
        self._heading(
            page, "Votre espace de développement",
            "Un point d'entrée léger pour coder, administrer et construire vos laboratoires réseau.",
        )
        welcome = self._card(
            "Construisez quelque chose.",
            "Ouvrez un projet existant ou choisissez un outil. Code Mode ne démarre aucun IDE, "
            "serveur ou environnement en arrière-plan.",
        )
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        open_project = Gtk.Button(label="Ouvrir un projet")
        open_project.add_css_class("suggested-action")
        open_project.connect("clicked", self._choose_project)
        actions.append(open_project)
        browse = Gtk.Button(label="Parcourir les outils")
        browse.connect("clicked", lambda _button: self._show_page("tools"))
        actions.append(browse)
        welcome.append(actions)
        page.append(welcome)

        project_card = self._card(
            "Projet actif",
            "Le dossier choisi reste dans cette session. Aucun fichier n'est analysé ou exécuté automatiquement.",
        )
        self._add_project_label(project_card)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        choose = Gtk.Button(label="Choisir un dossier")
        choose.connect("clicked", self._choose_project)
        row.append(choose)
        terminal = Gtk.Button(label="Ouvrir le terminal ici")
        terminal.connect("clicked", self._launch_by_id, "terminal")
        row.append(terminal)
        project_card.append(row)
        page.append(project_card)

        workspace = self._card(
            "Espaces de travail",
            "Choisissez un profil pour voir les outils utiles à votre activité. "
            "La sélection ne lance et n'installe aucun programme.",
        )
        self.workspace_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        workspace.append(self.workspace_container)
        self._render_workspace_profiles()
        page.append(workspace)

        custom_card = self._card(
            "Créer un profil personnalisé",
            "Compose un espace de travail avec les outils installés ou à installer plus tard. "
            "Enregistrer un profil ne lance aucun outil.",
        )
        self.profile_name_entry = Gtk.Entry()
        self.profile_name_entry.set_placeholder_text("Nom du profil (ex. Développement Cisco)")
        custom_card.append(self.profile_name_entry)
        self.profile_id_entry = Gtk.Entry()
        self.profile_id_entry.set_placeholder_text("Identifiant (ex. cisco-dev)")
        custom_card.append(self.profile_id_entry)
        self.profile_description_entry = Gtk.Entry()
        self.profile_description_entry.set_placeholder_text("Description courte")
        custom_card.append(self.profile_description_entry)
        tools_heading = Gtk.Label(label="Outils inclus", xalign=0)
        tools_heading.add_css_class("card-title")
        custom_card.append(tools_heading)
        self.profile_tool_checks = {}
        for spec in self.catalog.list_tools():
            check = Gtk.CheckButton(label=spec.name)
            self.profile_tool_checks[spec.tool_id] = check
            custom_card.append(check)
        save_profile = Gtk.Button(label="Enregistrer ce profil")
        save_profile.add_css_class("suggested-action")
        save_profile.set_halign(Gtk.Align.START)
        save_profile.connect("clicked", self._save_custom_profile)
        self.save_profile_button = save_profile
        custom_card.append(save_profile)
        profile_file_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        export_profiles = Gtk.Button(label="Exporter les profils…")
        export_profiles.connect("clicked", self._choose_profile_export)
        import_profiles = Gtk.Button(label="Importer des profils…")
        import_profiles.connect("clicked", self._choose_profile_import)
        profile_file_actions.append(export_profiles)
        profile_file_actions.append(import_profiles)
        custom_card.append(profile_file_actions)
        cancel_edit = Gtk.Button(label="Annuler la modification")
        cancel_edit.set_halign(Gtk.Align.START)
        cancel_edit.connect("clicked", self._reset_custom_profile_form)
        self.cancel_profile_edit_button = cancel_edit
        cancel_edit.set_visible(False)
        custom_card.append(cancel_edit)
        self.custom_profile_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        custom_card.append(self.custom_profile_container)
        self._render_custom_profiles()
        page.append(custom_card)
        if self.profile_load_error:
            warning = Gtk.Label(
                label=f"Profils personnalisés non chargés : {self.profile_load_error}",
                xalign=0, wrap=True,
            )
            warning.add_css_class("status-missing")
            page.append(warning)
        return scroll

    def _render_workspace_profiles(self):
        while self.workspace_container.get_first_child() is not None:
            self.workspace_container.remove(self.workspace_container.get_first_child())
        for workspace in self.workspace_catalog.list_workspaces():
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            card.add_css_class("card")
            title = Gtk.Label(label=workspace.name, xalign=0)
            title.add_css_class("card-title")
            description = Gtk.Label(label=workspace.description, xalign=0, wrap=True)
            description.add_css_class("muted")
            select = Gtk.Button(label="Afficher ce profil")
            select.set_halign(Gtk.Align.START)
            select.connect("clicked", self._select_workspace, workspace.workspace_id)
            card.append(title)
            card.append(description)
            card.append(select)
            self.workspace_container.append(card)

    def _render_custom_profiles(self):
        if self.custom_profile_container is None:
            return
        while self.custom_profile_container.get_first_child() is not None:
            self.custom_profile_container.remove(self.custom_profile_container.get_first_child())
        try:
            profiles = self.custom_profile_store.list_profiles()
        except (OSError, ValueError) as error:
            label = Gtk.Label(
                label=f"Impossible de lire les profils : {error}. Le fichier est conservé.",
                xalign=0, wrap=True,
            )
            label.add_css_class("status-missing")
            self.custom_profile_container.append(label)
            return
        heading = Gtk.Label(label="Mes profils personnalisés", xalign=0)
        heading.add_css_class("card-title")
        self.custom_profile_container.append(heading)
        if not profiles:
            self.custom_profile_container.append(Gtk.Label(label="Aucun profil personnalisé.", xalign=0))
        for profile in profiles:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            label = Gtk.Label(label=f"{profile.name} · {profile.workspace_id}", xalign=0)
            label.set_hexpand(True)
            label.set_wrap(True)
            show = Gtk.Button(label="Afficher")
            show.connect("clicked", self._select_workspace, profile.workspace_id)
            edit = Gtk.Button(label="Modifier")
            edit.connect("clicked", self._edit_custom_profile, profile.workspace_id)
            remove = Gtk.Button(label="Supprimer")
            remove.connect("clicked", self._confirm_remove_custom_profile, profile.workspace_id)
            row.append(label)
            row.append(show)
            row.append(edit)
            row.append(remove)
            self.custom_profile_container.append(row)

    def _save_custom_profile(self, _button):
        name = self.profile_name_entry.get_text().strip()
        workspace_id = self.profile_id_entry.get_text().strip()
        description = self.profile_description_entry.get_text().strip()
        tool_ids = tuple(
            tool_id for tool_id, check in self.profile_tool_checks.items()
            if check.get_active()
        )
        try:
            profile = WorkspaceSpec(workspace_id, name, description, tool_ids)
            valid_tools = {item.tool_id for item in self.catalog.list_tools()}
            if self.editing_profile_id:
                if workspace_id != self.editing_profile_id:
                    raise ValueError("L'identifiant d'un profil existant ne peut pas être modifié")
                self.custom_profile_store.update_profile(profile, valid_tools)
            else:
                self.custom_profile_store.save_profile(profile, valid_tools)
            self._reload_workspace_catalog()
            self._render_workspace_profiles()
            self._render_custom_profiles()
            self._reset_custom_profile_form()
            self._set_status(f"Profil « {name} » enregistré localement.")
        except (OSError, ValueError) as error:
            self._set_status(f"Profil non enregistré : {error}")

    def _profile_file_chooser(self, title, action, accept_label):
        dialog = Gtk.FileChooserNative.new(
            title, self.window, action, accept_label, "Annuler"
        )
        file_filter = Gtk.FileFilter()
        file_filter.set_name("Profils Phoenix (*.json)")
        file_filter.add_pattern("*.json")
        dialog.add_filter(file_filter)
        return dialog

    def _choose_profile_export(self, _button):
        dialog = self._profile_file_chooser(
            "Exporter les profils personnalisés", Gtk.FileChooserAction.SAVE, "Exporter"
        )
        dialog.set_current_name("phoenix-profils.json")
        dialog.connect("response", self._on_profile_export_selected)
        dialog.show()

    def _on_profile_export_selected(self, dialog, response):
        target = dialog.get_file()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT or target is None or target.get_path() is None:
            return
        try:
            count = self.custom_profile_store.export_profiles(
                target.get_path(), self.tool_settings_store
            )
            settings_count = sum(
                len(items) for items in self.tool_settings_store.export_for_profiles(
                    {item.workspace_id for item in self.custom_profile_store.list_profiles()}
                ).values()
            )
            self._set_status(
                f"{count} profil(s) et {settings_count} réglage(s) exportés dans {target.get_path()}"
            )
        except (OSError, ValueError) as error:
            self._set_status(f"Export impossible : {error}")

    def _choose_profile_import(self, _button):
        dialog = self._profile_file_chooser(
            "Importer des profils personnalisés", Gtk.FileChooserAction.OPEN, "Vérifier"
        )
        dialog.connect("response", self._on_profile_import_selected)
        dialog.show()

    def _on_profile_import_selected(self, dialog, response):
        source = dialog.get_file()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT or source is None or source.get_path() is None:
            return
        source_path = source.get_path()
        try:
            profiles, imported_settings = self.custom_profile_store.preview_import_bundle(
                source_path,
                {item.tool_id for item in self.catalog.list_tools()},
                self.tool_settings_store,
            )
        except (OSError, ValueError) as error:
            self._set_status(f"Import refusé : {error}")
            return
        names = "\n".join(f"• {profile.name}" for profile in profiles)
        confirmation = Gtk.MessageDialog(
            transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=f"Importer {len(profiles)} profil(s) ?",
        )
        settings_count = len(imported_settings)
        confirmation.set_secondary_text(
            f"{names}\n\n{settings_count} réglage(s) d'outil seront également importés. "
            "Les profils et réglages existants ne seront jamais remplacés. "
            "En cas de conflit ou de donnée invalide, l'importation entière sera refusée. "
            "Les dossiers de travail absents sur cet ordinateur seront conservés comme chemins "
            "personnalisés ; modifie-les dans les paramètres si nécessaire."
        )
        confirmation.add_button("Annuler", Gtk.ResponseType.CANCEL)
        confirmation.add_button("Importer", Gtk.ResponseType.ACCEPT)
        confirmation.connect(
            "response", self._on_profile_import_confirmed, source_path
        )
        confirmation.present()

    def _on_profile_import_confirmed(self, dialog, response, source_path):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            self._set_status("Importation annulée.")
            return
        try:
            count = self.custom_profile_store.import_profiles(
                source_path,
                {item.tool_id for item in self.catalog.list_tools()},
                self.tool_settings_store,
            )
            self._reload_workspace_catalog()
            self._render_workspace_profiles()
            self._render_custom_profiles()
            self._set_status(f"{count} profil(s) et leurs réglages compatibles importés avec succès.")
        except (OSError, ValueError) as error:
            self._set_status(f"Import refusé : {error}")

    def _edit_custom_profile(self, _button, workspace_id):
        try:
            profile = next(
                item for item in self.custom_profile_store.list_profiles()
                if item.workspace_id == workspace_id
            )
        except (OSError, ValueError, StopIteration) as error:
            self._set_status(f"Impossible de charger ce profil : {error}")
            return
        self.editing_profile_id = workspace_id
        self.profile_name_entry.set_text(profile.name)
        self.profile_id_entry.set_text(profile.workspace_id)
        self.profile_id_entry.set_sensitive(False)
        self.profile_description_entry.set_text(profile.description)
        for tool_id, check in self.profile_tool_checks.items():
            check.set_active(tool_id in profile.tool_ids)
        self.save_profile_button.set_label("Enregistrer les modifications")
        self.cancel_profile_edit_button.set_visible(True)
        self._set_status(f"Modification du profil « {profile.name} ».")

    def _reset_custom_profile_form(self, _button=None):
        self.editing_profile_id = None
        if self.profile_name_entry is not None:
            self.profile_name_entry.set_text("")
            self.profile_id_entry.set_text("")
            self.profile_id_entry.set_sensitive(True)
            self.profile_description_entry.set_text("")
            for check in self.profile_tool_checks.values():
                check.set_active(False)
            self.save_profile_button.set_label("Enregistrer ce profil")
            self.cancel_profile_edit_button.set_visible(False)

    def _confirm_remove_custom_profile(self, _button, workspace_id):
        dialog = Gtk.MessageDialog(
            transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text="Supprimer ce profil personnalisé ?",
        )
        dialog.set_secondary_text(
            "Seule la définition locale du profil sera supprimée. "
            "Les projets, fichiers et outils ne seront pas touchés."
        )
        dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialog.add_button("Supprimer", Gtk.ResponseType.ACCEPT)
        dialog.connect("response", self._on_remove_custom_profile_response, workspace_id)
        dialog.present()

    def _on_remove_custom_profile_response(self, dialog, response, workspace_id):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        try:
            self.custom_profile_store.remove_profile(workspace_id)
            if self.active_workspace_id == workspace_id:
                self.active_workspace_id = None
            self._reload_workspace_catalog()
            self._render_workspace_profiles()
            self._render_custom_profiles()
            self._set_status("Profil personnalisé supprimé.")
        except (OSError, ValueError) as error:
            self._set_status(f"Suppression impossible : {error}")

    def _select_workspace(self, _button, workspace_id):
        try:
            workspace = self.workspace_catalog.get(workspace_id)
            availability = self.workspace_catalog.inspect(workspace_id)
        except ValueError as error:
            self._set_status(f"Profil indisponible : {error}")
            return

        self.active_workspace_id = workspace_id
        if self.project_path is not None:
            try:
                self.project_history.record(self.project_path, workspace_id)
                self._render_project_history()
            except (OSError, ValueError) as error:
                self._set_status(f"Profil sélectionné, historique non enregistré : {error}")
        while self.workspace_container.get_first_child() is not None:
            self.workspace_container.remove(self.workspace_container.get_first_child())

        heading = Gtk.Label(label=f"Profil actif · {workspace.name}", xalign=0)
        heading.add_css_class("accent")
        self.workspace_container.append(heading)
        description = Gtk.Label(label=workspace.description, xalign=0, wrap=True)
        description.add_css_class("muted")
        self.workspace_container.append(description)

        for item in availability:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            name = Gtk.Label(label=item.spec.name, xalign=0)
            name.set_hexpand(True)
            status = Gtk.Label(
                label="Disponible" if item.available else "Absent",
                xalign=1,
            )
            status.add_css_class("status-ok" if item.available else "status-missing")
            row.append(name)
            row.append(status)
            if item.available and item.spec.tool_id in GUI_LAUNCHABLE:
                launch = Gtk.Button(label="Ouvrir")
                launch.connect("clicked", self._launch_by_id, item.spec.tool_id)
                row.append(launch)
                settings = Gtk.Button(label="Paramètres")
                settings.connect(
                    "clicked", self._edit_tool_settings,
                    workspace_id, item.spec.tool_id, item.spec.name
                )
                row.append(settings)
            elif item.available:
                hint = Gtk.Label(label="CLI · ouverture dédiée à venir")
                hint.add_css_class("muted")
                row.append(hint)
            self.workspace_container.append(row)

        back = Gtk.Button(label="Voir les autres profils")
        back.set_halign(Gtk.Align.START)
        back.connect("clicked", self._show_workspace_profiles)
        self.workspace_container.append(back)
        available_count = sum(1 for item in availability if item.available)
        self._set_status(
            f"Profil « {workspace.name} » sélectionné · "
            f"{available_count}/{len(availability)} outils détectés · aucun outil lancé"
        )

    def _show_workspace_profiles(self, _button):
        self.active_workspace_id = None
        while self.workspace_container.get_first_child() is not None:
            self.workspace_container.remove(self.workspace_container.get_first_child())
        self._render_workspace_profiles()
        self._set_status("Choisissez un profil · aucun outil lancé")

    def _build_projects_page(self):
        scroll, page = self._page()
        self._heading(
            page, "Projets",
            "Sélectionnez un dossier de travail. Phoenix ne lance pas les scripts et ne modifie pas le projet.",
        )
        card = self._card(
            "Dossier de projet",
            "Les raccourcis d'outils utiliseront ce dossier comme argument ou répertoire de travail.",
        )
        self._add_project_label(card)
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        choose = Gtk.Button(label="Parcourir les dossiers…")
        choose.add_css_class("suggested-action")
        choose.set_halign(Gtk.Align.START)
        choose.connect("clicked", self._choose_project)
        actions.append(choose)
        analyze = Gtk.Button(label="Analyser le projet")
        analyze.set_halign(Gtk.Align.START)
        analyze.connect("clicked", self._analyze_selected_project)
        analyze.set_sensitive(False)
        self.analyze_project_button = analyze
        actions.append(analyze)
        inspect = Gtk.Button(label="Vérifier les environnements")
        inspect.set_halign(Gtk.Align.START)
        inspect.connect("clicked", self._inspect_selected_environment)
        inspect.set_sensitive(False)
        self.inspect_environment_button = inspect
        actions.append(inspect)
        card.append(actions)
        self.analysis_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.append(self.analysis_container)
        self.environment_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.append(self.environment_container)
        page.append(card)

        history_card = self._card(
            "Projets récents",
            "Reprenez un dossier déjà ouvert. L'historique reste local à cet utilisateur et ne lit pas le contenu des projets.",
        )
        self.history_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        history_card.append(self.history_container)
        page.append(history_card)
        self._render_project_history()
        return scroll

    def _add_project_label(self, parent):
        label = Gtk.Label(label="Aucun projet sélectionné", xalign=0, wrap=True)
        label.add_css_class("accent")
        parent.append(label)
        self.project_labels.append(label)

    def _render_project_history(self):
        if self.history_container is None:
            return
        while self.history_container.get_first_child() is not None:
            self.history_container.remove(self.history_container.get_first_child())
        try:
            projects = self.project_history.list_projects()
            exclusions = self.project_history.list_exclusions()
        except (OSError, ValueError) as error:
            warning = Gtk.Label(
                label=f"Historique indisponible : {error}. Le fichier n'a pas été réécrit.",
                xalign=0, wrap=True,
            )
            warning.add_css_class("status-missing")
            self.history_container.append(warning)
            return
        if not projects:
            empty = Gtk.Label(label="Aucun projet récent.", xalign=0)
            empty.add_css_class("muted")
            self.history_container.append(empty)
        valid_profiles = {item.workspace_id: item.name for item in self.workspace_catalog.list_workspaces()}
        for item in projects:
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            name = Gtk.Label(label=item["name"], xalign=0)
            name.add_css_class("card-title")
            path = Gtk.Label(label=item["path"], xalign=0, wrap=True)
            path.add_css_class("muted")
            profile = valid_profiles.get(item["workspace_id"], "Aucun profil enregistré")
            meta = Gtk.Label(label=f"Dernier accès : {item['last_opened']} · Profil : {profile}", xalign=0, wrap=True)
            meta.add_css_class("muted")
            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=7)
            resume = Gtk.Button(label="Reprendre")
            resume.connect("clicked", self._resume_recent_project, item["path"], item["workspace_id"])
            remove = Gtk.Button(label="Retirer")
            remove.connect("clicked", self._remove_recent_project, item["path"])
            exclude = Gtk.Button(label="Exclure ce dossier…")
            exclude.connect("clicked", self._confirm_exclude_project, item["path"])
            actions.append(resume)
            actions.append(remove)
            actions.append(exclude)
            row.append(name)
            row.append(path)
            row.append(meta)
            row.append(actions)
            self.history_container.append(row)
        if exclusions:
            heading = Gtk.Label(label="Dossiers exclus de l'historique", xalign=0)
            heading.add_css_class("card-title")
            self.history_container.append(heading)
            for folder in exclusions:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=7)
                label = Gtk.Label(label=folder, xalign=0, wrap=True)
                label.set_hexpand(True)
                label.add_css_class("muted")
                restore = Gtk.Button(label="Réautoriser")
                restore.connect("clicked", self._unexclude_project_folder, folder)
                row.append(label)
                row.append(restore)
                self.history_container.append(row)

    def _resume_recent_project(self, _button, path, workspace_id):
        try:
            self.project_path = validate_project_directory(path)
            for label in self.project_labels:
                label.set_text(str(self.project_path))
            if hasattr(self, "analyze_project_button"):
                self.analyze_project_button.set_sensitive(True)
                self.inspect_environment_button.set_sensitive(True)
            if self.analysis_container is not None:
                self._clear_analysis()
            if workspace_id:
                self.active_workspace_id = workspace_id
            self.project_history.record(self.project_path, workspace_id)
            self._render_project_history()
            self._show_page("projects")
            self._set_status("Projet repris · aucun outil ni script lancé automatiquement")
        except (OSError, ValueError) as error:
            self._set_status(f"Impossible de reprendre ce projet : {error}")

    def _remove_recent_project(self, _button, path):
        try:
            self.project_history.remove(path)
            self._render_project_history()
            self._set_status("Projet retiré de l'historique ; le dossier n'a pas été supprimé.")
        except (OSError, ValueError) as error:
            self._set_status(f"Retrait impossible : {error}")

    def _confirm_exclude_project(self, _button, path):
        dialog = Gtk.MessageDialog(
            transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text="Exclure ce dossier de l'historique ?",
        )
        dialog.set_secondary_text(
            f"{path}\n\nLes projets situés dans ce dossier ne seront plus enregistrés. "
            "L'entrée sera retirée de l'historique ; aucun fichier du dossier ne sera supprimé."
        )
        dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialog.add_button("Exclure", Gtk.ResponseType.ACCEPT)
        dialog.connect("response", self._on_exclude_project_response, path)
        dialog.present()

    def _on_exclude_project_response(self, dialog, response, path):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        try:
            self.project_history.exclude(path)
            self._render_project_history()
            self._set_status("Dossier exclu de l'historique local.")
        except (OSError, ValueError) as error:
            self._set_status(f"Exclusion impossible : {error}")

    def _unexclude_project_folder(self, _button, path):
        try:
            self.project_history.unexclude(path)
            self._render_project_history()
            self._set_status("Dossier de nouveau autorisé dans l'historique.")
        except (OSError, ValueError) as error:
            self._set_status(f"Modification des exclusions impossible : {error}")

    def _build_tools_page(self):
        scroll, page = self._page()
        self._heading(
            page, "Catalogue des outils",
            "La disponibilité est détectée localement. Un outil absent ne bloque pas Code Mode.",
        )
        refresh = Gtk.Button(label="Actualiser la disponibilité")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda _button: self.refresh_tools())
        page.append(refresh)

        for category, label in CATEGORY_LABELS.items():
            section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
            title = Gtk.Label(label=label, xalign=0)
            title.add_css_class("card-title")
            section.append(title)
            self.tool_cards[category] = {}
            for spec in self.catalog.list_tools():
                if spec.category != category:
                    continue
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
                card.add_css_class("card")
                name = Gtk.Label(label=spec.name, xalign=0)
                name.add_css_class("card-title")
                card.append(name)
                description = Gtk.Label(label=spec.description, xalign=0, wrap=True)
                description.add_css_class("muted")
                card.append(description)
                status = Gtk.Label(label="Non vérifié", xalign=0, wrap=True)
                status.add_css_class("muted")
                card.append(status)
                launch = None
                if spec.tool_id in GUI_LAUNCHABLE:
                    launch = Gtk.Button(label="Ouvrir")
                    launch.add_css_class("suggested-action")
                    launch.set_halign(Gtk.Align.START)
                    launch.connect("clicked", self._launch_by_id, spec.tool_id)
                    launch.set_sensitive(False)
                    card.append(launch)
                else:
                    hint = Gtk.Label(
                        label="Outil en ligne de commande · lancement spécialisé à venir",
                        xalign=0, wrap=True,
                    )
                    hint.add_css_class("muted")
                    card.append(hint)
                section.append(card)
                self.tool_cards[category][spec.tool_id] = (status, launch)
            page.append(section)
        return scroll

    def _choose_project(self, _button):
        dialog = Gtk.FileChooserNative.new(
            "Choisir un dossier de projet", self.window,
            Gtk.FileChooserAction.SELECT_FOLDER, "Sélectionner", "Annuler",
        )
        dialog.connect("response", self._on_project_selected)
        dialog.show()

    def _on_project_selected(self, dialog, response):
        if response == Gtk.ResponseType.ACCEPT:
            selected = dialog.get_file()
            try:
                self.project_path = validate_project_directory(selected.get_path())
                if hasattr(self, 'analyze_project_button'):
                    self.analyze_project_button.set_sensitive(True)
                    self.inspect_environment_button.set_sensitive(True)
                if self.analysis_container is not None:
                    self._clear_analysis()
                for label in self.project_labels:
                    label.set_text(str(self.project_path))
                try:
                    self.project_history.record(self.project_path, self.active_workspace_id)
                    self._render_project_history()
                    self._set_status("Projet sélectionné et ajouté à l'historique local · aucun fichier exécuté")
                except (OSError, ValueError) as error:
                    self._set_status(f"Projet sélectionné · historique non enregistré : {error}")
            except (AttributeError, OSError, ValueError) as error:
                self._set_status(f"Dossier invalide : {error}")
        dialog.destroy()


    def _clear_analysis(self):
        while self.analysis_container.get_first_child() is not None:
            self.analysis_container.remove(self.analysis_container.get_first_child())

    def _analyze_selected_project(self, _button):
        if self.project_path is None:
            self._set_status("Choisissez d'abord un dossier de projet.")
            return
        try:
            analysis = analyze_project_directory(self.project_path)
        except (OSError, ValueError) as error:
            self._set_status(f"Analyse impossible : {error}")
            return

        self._clear_analysis()
        title = Gtk.Label(label="Résultat de l'analyse locale", xalign=0)
        title.add_css_class("card-title")
        self.analysis_container.append(title)
        detected_text = (
            "Types détectés : " + " · ".join(analysis.project_types)
            if analysis.project_types else "Type non reconnu · projet générique"
        )
        detected = Gtk.Label(label=detected_text, xalign=0, wrap=True)
        detected.add_css_class("accent")
        self.analysis_container.append(detected)

        if analysis.markers:
            markers = Gtk.Label(label="Marqueurs : " + ", ".join(analysis.markers),
                                xalign=0, wrap=True)
            markers.add_css_class("muted")
            self.analysis_container.append(markers)

        suggestion_title = Gtk.Label(label="Outils suggérés", xalign=0)
        suggestion_title.add_css_class("card-title")
        self.analysis_container.append(suggestion_title)
        if not analysis.suggested_tool_ids:
            empty = Gtk.Label(label="Aucune suggestion spécifique pour ce dossier.", xalign=0)
            empty.add_css_class("muted")
            self.analysis_container.append(empty)

        for tool_id in analysis.suggested_tool_ids:
            spec = self.catalog.get(tool_id)
            available = self.catalog.detect(tool_id)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            name = Gtk.Label(label=spec.name, xalign=0)
            name.set_hexpand(True)
            status = Gtk.Label(label="Disponible" if available.available else "Absent", xalign=1)
            status.add_css_class("status-ok" if available.available else "status-missing")
            row.append(name)
            row.append(status)
            if available.available and tool_id in GUI_LAUNCHABLE:
                launch = Gtk.Button(label="Ouvrir")
                launch.connect("clicked", self._launch_by_id, tool_id)
                row.append(launch)
            self.analysis_container.append(row)

        for note in analysis.notes:
            label = Gtk.Label(label=note, xalign=0, wrap=True)
            label.add_css_class("muted")
            self.analysis_container.append(label)

        self._set_status(
            f"Analyse terminée · {len(analysis.project_types)} type(s) détecté(s) · "
            "aucun fichier lu, exécuté ou modifié"
        )


    def _inspect_selected_environment(self, _button):
        if self.project_path is None:
            self._set_status("Choisissez d'abord un dossier de projet.")
            return
        while self.environment_container.get_first_child() is not None:
            self.environment_container.remove(self.environment_container.get_first_child())
        try:
            result = inspect_project_environment(self.project_path)
        except (OSError, ValueError) as error:
            self._set_status(f"Vérification impossible : {error}")
            return

        heading = Gtk.Label(label="Environnements et versions", xalign=0)
        heading.add_css_class("card-title")
        self.environment_container.append(heading)
        for label, value in (
            ("Python", result.python_version or "Indisponible"),
            ("Node.js", result.node_version or "Indisponible"),
            ("npm", result.npm_version or "Indisponible"),
            ("Manifeste Python", result.python_manifest or "Non détecté"),
            ("Environnement Python", result.python_environment or "Aucun détecté"),
            ("Manifeste Node.js", result.node_manifest or "Non détecté"),
            ("Fichier de verrouillage", result.node_lockfile or "Aucun détecté"),
            ("node_modules", "Présent" if result.node_modules_present else "Absent"),
        ):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            name = Gtk.Label(label=label, xalign=0)
            name.set_hexpand(True)
            value_label = Gtk.Label(label=value, xalign=1, wrap=True)
            value_label.add_css_class("muted")
            row.append(name)
            row.append(value_label)
            self.environment_container.append(row)

        recommendation_heading = Gtk.Label(label="Préparation recommandée", xalign=0)
        recommendation_heading.add_css_class("card-title")
        self.environment_container.append(recommendation_heading)
        for recommendation in result.recommendations:
            note = Gtk.Label(label=recommendation, xalign=0, wrap=True)
            note.add_css_class("muted")
            self.environment_container.append(note)
        safety = Gtk.Label(
            label="Diagnostic en lecture seule. Les préparations ci-dessous ne démarrent qu'après confirmation.",
            xalign=0, wrap=True,
        )
        safety.add_css_class("status-ok")
        self.environment_container.append(safety)
        try:
            actions = build_preparation_actions(self.project_path)
        except (OSError, ValueError) as error:
            self._set_status(f"Préparation indisponible : {error}")
            return
        if actions:
            action_heading = Gtk.Label(label="Actions de préparation disponibles", xalign=0)
            action_heading.add_css_class("card-title")
            self.environment_container.append(action_heading)
            for action in actions:
                action_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
                title = Gtk.Label(label=action.title, xalign=0, wrap=True)
                title.add_css_class("card-title")
                detail = Gtk.Label(label=action.explanation, xalign=0, wrap=True)
                detail.add_css_class("muted")
                run_button = Gtk.Button(label="Préparer…")
                run_button.set_halign(Gtk.Align.START)
                run_button.connect("clicked", self._confirm_preparation, action)
                action_box.append(title)
                action_box.append(detail)
                action_box.append(run_button)
                self.environment_container.append(action_box)
        else:
            none = Gtk.Label(label="Aucune action de préparation sûre n'est actuellement proposée pour ce dossier.", xalign=0, wrap=True)
            none.add_css_class("muted")
            self.environment_container.append(none)
        self._set_status("Environnements vérifiés · aucune préparation lancée")


    def _confirm_preparation(self, _button, action):
        if self.preparation_process is not None:
            self._set_status("Une préparation est déjà en cours.")
            return
        dialog = Gtk.MessageDialog(
            transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text=f"Confirmer : {action.title} ?",
        )
        dialog.set_secondary_text(
            f"{action.explanation}\\n\\n"
            f"Dossier : {action.working_directory}\\n"
            f"Commande : {' '.join(action.command)}\\n\\n"
            "Cette opération peut télécharger des fichiers et modifier le dossier du projet. "
            "Les paquets installés et les fichiers créés ne seront pas automatiquement supprimés en cas d'annulation."
        )
        dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialog.add_button("Confirmer et exécuter", Gtk.ResponseType.ACCEPT)
        dialog.connect("response", self._on_preparation_confirmed, action)
        dialog.present()

    def _on_preparation_confirmed(self, dialog, response, action):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            self._set_status("Préparation annulée avant exécution.")
            return
        try:
            self.preparation_process = start_preparation(action)
        except (OSError, ValueError) as error:
            self._set_status(f"Impossible de démarrer la préparation : {error}")
            return
        self._set_status(f"Préparation en cours · journal : {self.preparation_process.log_path}")
        self.preparation_cancel_button = Gtk.Button(label="Annuler la préparation")
        self.preparation_cancel_button.add_css_class("destructive-action")
        self.preparation_cancel_button.set_halign(Gtk.Align.START)
        self.preparation_cancel_button.connect("clicked", self._cancel_preparation)
        self.environment_container.append(self.preparation_cancel_button)
        GLib.timeout_add(500, self._poll_preparation)

    def _cancel_preparation(self, _button):
        if self.preparation_process is not None:
            self.preparation_process.cancel()
            self._set_status("Demande d'annulation envoyée…")

    def _poll_preparation(self):
        if self.preparation_process is None:
            return GLib.SOURCE_REMOVE
        code = self.preparation_process.poll()
        if code is None:
            return GLib.SOURCE_CONTINUE
        log_path = self.preparation_process.log_path
        self.preparation_process = None
        if self.preparation_cancel_button is not None:
            self.preparation_cancel_button.set_sensitive(False)
            self.preparation_cancel_button = None
        if code == 0:
            self._set_status(f"Préparation terminée avec succès · journal : {log_path}")
        elif code < 0:
            self._set_status(f"Préparation interrompue (signal {-code}) · journal : {log_path}")
        else:
            self._set_status(f"Échec de la préparation (code {code}) · journal : {log_path}")
        return GLib.SOURCE_REMOVE

    def refresh_tools(self):
        checked = 0
        for spec in self.catalog.list_tools():
            try:
                availability = self.catalog.detect(spec.tool_id)
                checked += 1
                status_label, launch_button = self.tool_cards[spec.category][spec.tool_id]
                if availability.available:
                    status_label.set_text(f"Détecté · {availability.resolved_executable}")
                    status_label.remove_css_class("status-missing")
                    status_label.add_css_class("status-ok")
                else:
                    status_label.set_text("Non installé ou absent du PATH")
                    status_label.remove_css_class("status-ok")
                    status_label.add_css_class("status-missing")
                if launch_button is not None:
                    launch_button.set_sensitive(availability.available)
            except (OSError, ValueError) as error:
                self._set_status(f"Détection impossible : {error}")
        self._set_status(f"{checked} outils vérifiés · aucun outil lancé")

    def _edit_tool_settings(self, _button, workspace_id, tool_id, tool_name):
        try:
            settings = self.tool_settings_store.get(workspace_id, tool_id)
        except (OSError, ValueError) as error:
            self._set_status(f"Réglages illisibles : {error}")
            return
        dialog = Gtk.Dialog(
            title=f"Paramètres · {tool_name}",
            transient_for=self.window,
            modal=True,
        )
        dialog.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialog.add_button("Enregistrer", Gtk.ResponseType.ACCEPT)
        content = dialog.get_content_area()
        content.set_spacing(10)
        content.set_margin_top(14)
        content.set_margin_bottom(14)
        content.set_margin_start(14)
        content.set_margin_end(14)
        explanation = Gtk.Label(
            label=f"Ces réglages s'appliquent uniquement à « {tool_name} » dans le profil sélectionné.",
            xalign=0, wrap=True,
        )
        explanation.add_css_class("muted")
        content.append(explanation)
        args_label = Gtk.Label(label="Arguments supplémentaires (facultatifs)", xalign=0)
        content.append(args_label)
        args_entry = Gtk.Entry()
        args_entry.set_placeholder_text('--new-window --disable-extensions')
        args_entry.set_text(__import__("shlex").join(settings["arguments"]))
        content.append(args_entry)
        cwd_label = Gtk.Label(label="Dossier de travail personnalisé (facultatif)", xalign=0)
        content.append(cwd_label)
        cwd_entry = Gtk.Entry()
        cwd_entry.set_placeholder_text("/home/utilisateur/projets")
        cwd_entry.set_text(settings["working_directory"])
        content.append(cwd_entry)
        note = Gtk.Label(
            label="Les arguments sont séparés sans shell. Le dossier doit déjà exister. "
                  "Laisser les deux champs vides rétablit le comportement par défaut.",
            xalign=0, wrap=True,
        )
        note.add_css_class("muted")
        content.append(note)
        dialog.connect(
            "response", self._on_tool_settings_response,
            workspace_id, tool_id, args_entry, cwd_entry,
        )
        dialog.present()

    def _on_tool_settings_response(
        self, dialog, response, workspace_id, tool_id, args_entry, cwd_entry
    ):
        arguments = args_entry.get_text()
        working_directory = cwd_entry.get_text().strip()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        try:
            self.tool_settings_store.set(
                workspace_id, tool_id, arguments, working_directory
            )
            self._set_status(
                f"Réglages enregistrés pour {tool_id} dans le profil {workspace_id}."
            )
        except (OSError, ValueError) as error:
            self._set_status(f"Réglages non enregistrés : {error}")

    def _launch_by_id(self, _button, tool_id):
        try:
            spec = self.catalog.get(tool_id)
            extra_arguments = ()
            working_directory = None
            if self.active_workspace_id is not None:
                preferences = self.tool_settings_store.get(
                    self.active_workspace_id, tool_id
                )
                extra_arguments = preferences["arguments"]
                working_directory = preferences["working_directory"] or None
            if tool_id == "terminal" and self.project_path is None and working_directory is None:
                self._set_status("Choisissez un dossier de projet ou définissez un dossier de travail dans les paramètres.")
                self._show_page("projects")
                return
            process = launch_tool(
                spec,
                project_directory=self.project_path,
                extra_arguments=extra_arguments,
                working_directory=working_directory,
            )
            pid = getattr(process, "pid", None)
            self._set_status(f"{spec.name} lancé" + (f" · PID {pid}" if pid else ""))
        except (FileNotFoundError, OSError, ValueError) as error:
            self._set_status(f"Impossible d'ouvrir l'outil : {error}")

    def _set_status(self, message):
        if self.status_label is not None:
            self.status_label.set_text(message)


def main():
    return PhoenixCodeMode().run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
