#!/usr/bin/env python3
"""Phoenix Control Center: GTK4 interface for notifications and system controls."""
import json
import os
import re
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

import backend


PHOENIX_CSS = """
window { background: #15191F; color: #E8EDF3; }
headerbar { background: #202630; border: 0; }
.title-label { color: #E8EDF3; font-weight: 700; }
.subtitle { color: #AAB5C2; }
.card { background: #202630; border: 1px solid #303B49; border-radius: 10px; padding: 14px; }
.control-tile { padding: 12px; border-radius: 9px; }
.control-tile button { min-height: 34px; padding: 4px 12px; }
.section-heading { color: #E8EDF3; font-weight: 650; margin-top: 4px; }
.card-title { color: #E8EDF3; font-weight: 600; }
.status { color: #D8B66A; font-size: 0.85em; }
button { min-height: 36px; }
button.suggested-action { background: #F08A36; color: #15191F; }
scale trough { min-height: 6px; }
scale highlight { background: #F08A36; }
"""


class PhoenixControlCenter(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="org.phoenixos.ControlCenter",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.status_labels = {}
        self.action_buttons = {}
        self.window = None
        self.network_data = {}
        self.bluetooth_adapters = []
        self.audio_data = {}
        self.audio_widgets = {}
        self.application_rows = {}
        self._audio_update_source = None
        self._building_audio_ui = False
        self.display_widgets = {}
        self.display_choices = []
        self.display_outputs = []
        self._building_display_ui = False
        self.crop_widgets = {}
        self.crop_preview_data = None
        self.dnd_switch = None
        self._updating_dnd_switch = False
        self.gaming_mode_status = None

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        self.window = window
        window.set_title("Phoenix Control Center")
        window.set_default_size(760, 700)

        css = Gtk.CssProvider()
        css.load_from_data(PHOENIX_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            window.get_display(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        header = Gtk.HeaderBar()
        heading = Gtk.Label(label="Phoenix Control Center")
        heading.add_css_class("title-label")
        header.set_title_widget(heading)
        window.set_titlebar(header)

        tabs = Gtk.Stack()
        tabs.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        tabs.set_transition_duration(150)
        tabs.add_titled(self._notifications_page(), "notifications", "Notifications")
        tabs.add_titled(self._quick_controls_page(), "quick-controls", "Quick Controls")

        switcher = Gtk.StackSwitcher()
        switcher.set_stack(tabs)
        switcher.set_halign(Gtk.Align.CENTER)
        switcher.set_margin_top(12)
        switcher.set_margin_bottom(12)
        root.append(switcher)
        root.append(tabs)
        window.set_child(root)
        window.present()
        self.refresh_status()

    def _page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_margin_top(18)
        page.set_margin_bottom(22)
        page.set_margin_start(22)
        page.set_margin_end(22)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(page)
        scroll.set_vexpand(True)
        return scroll, page

    def _card(self, key, title, description, initial_status):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class("card")
        heading = Gtk.Label(label=title, xalign=0)
        heading.add_css_class("card-title")
        body = Gtk.Label(label=description, xalign=0, wrap=True)
        body.add_css_class("subtitle")
        state = Gtk.Label(label=initial_status, xalign=0, wrap=True)
        state.add_css_class("status")
        self.status_labels[key] = state
        card.append(heading)
        card.append(body)
        card.append(state)
        return card

    def _notifications_page(self):
        scroll, page = self._page()
        history_card = self._card(
            "notification-history", "Recent notifications",
            "Notification delivery and the recent-notification dropdown are provided by XFCE Notify Daemon. "
            "Use the notification icon on the taskbar to review its available history.",
            "History is managed by XFCE",
        )
        page.append(history_card)

        dnd_card = self._card(
            "do-not-disturb", "Do not disturb",
            "Suppress notification popups while keeping the daemon's notification handling active.",
            "Reading notification preference…",
        )
        self.dnd_switch = Gtk.Switch()
        self.dnd_switch.set_halign(Gtk.Align.START)
        self.dnd_switch.set_valign(Gtk.Align.CENTER)
        self.dnd_switch.connect("notify::active", self._on_dnd_changed)
        dnd_card.append(self.dnd_switch)
        page.append(dnd_card)

        button = Gtk.Button(label="Open notification settings")
        button.set_halign(Gtk.Align.START)
        button.add_css_class("suggested-action")
        button.connect("clicked", self._launch, ["xfce4-notifyd-config"])
        page.append(button)
        return scroll

    def _quick_controls_page(self):
        scroll, page = self._page()
        heading = Gtk.Label(label="Quick controls", xalign=0)
        heading.add_css_class("title-label")
        page.append(heading)

        refresh = Gtk.Button(label="Refresh status")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda _button: self.refresh_status())
        page.append(refresh)

        gaming_card = self._card(
            "gaming-mode", "Gaming Mode",
            "Open the game launcher and performance profiles. The status below reflects "
            "the saved CPU-tuning transaction, not whether a game is currently running.",
            "Checking Gaming Mode state…",
        )
        self.gaming_mode_status = self.status_labels["gaming-mode"]
        gaming_button = Gtk.Button(label="Open Gaming Mode")
        gaming_button.set_halign(Gtk.Align.START)
        gaming_button.add_css_class("suggested-action")
        gaming_button.connect(
            "clicked", self._launch,
            ["python3", "/usr/share/phoenix-game-mode/main.py"],
        )
        gaming_card.append(gaming_button)
        page.append(gaming_card)

        # Two compact, equal-width tiles for the most frequently used radios.
        grid = Gtk.Grid()
        grid.add_css_class("control-grid")
        grid.set_column_homogeneous(True)
        grid.set_row_homogeneous(False)
        grid.set_column_spacing(12)
        grid.set_row_spacing(12)
        grid.set_hexpand(True)

        network_card = self._card(
            "network", "Wi-Fi", "NetworkManager radio and connection state.",
            "Reading network status…",
        )
        network_card.add_css_class("control-tile")
        wifi_button = Gtk.Button(label="Wi-Fi")
        wifi_button.set_halign(Gtk.Align.START)
        wifi_button.connect("clicked", self._request_wifi_toggle)
        self.action_buttons["wifi"] = wifi_button
        network_card.append(wifi_button)
        grid.attach(network_card, 0, 0, 1, 1)

        bluetooth_card = self._card(
            "bluetooth", "Bluetooth", "BlueZ adapter and power state.",
            "Reading Bluetooth status…",
        )
        bluetooth_card.add_css_class("control-tile")
        bluetooth_button = Gtk.Button(label="Bluetooth")
        bluetooth_button.set_halign(Gtk.Align.START)
        bluetooth_button.connect("clicked", self._request_bluetooth_toggle)
        self.action_buttons["bluetooth"] = bluetooth_button
        bluetooth_card.append(bluetooth_button)
        grid.attach(bluetooth_card, 1, 0, 1, 1)
        page.append(grid)

        audio_heading = Gtk.Label(label="Audio", xalign=0)
        audio_heading.add_css_class("section-heading")
        page.append(audio_heading)
        audio_card = self._card(
            "audio", "Sound devices", "Output, microphone and per-application playback.",
            "Reading PipeWire audio devices…",
        )
        page.append(audio_card)
        self._build_audio_controls(audio_card)

        display_heading = Gtk.Label(label="Display", xalign=0)
        display_heading.add_css_class("section-heading")
        page.append(display_heading)
        display_card = self._card(
            "display", "Screens and brightness",
            "Connected screens, available modes and detected backlight devices.",
            "Reading X11 display configuration…",
        )
        page.append(display_card)
        self._build_display_controls(display_card)
        page.append(Gtk.Label(
            label="Brightness is available only when a detected backlight is writable by this user session. The slider never goes below 5%; no administrator privilege is requested.",
            wrap=True,
            xalign=0,
        ))
        note = Gtk.Label(
            label="Wi-Fi and Bluetooth changes require confirmation. Audio and display controls apply to the current user session; Phoenix does not use sudo or a privileged shell.",
            wrap=True,
            xalign=0,
        )
        note.add_css_class("status")
        page.append(note)
        return scroll


    def _build_display_controls(self, card):
        refresh = Gtk.Button(label="Refresh displays")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda _button: self._refresh_display_status())
        card.append(refresh)
        self.display_widgets["outputs"] = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=8
        )
        self.display_widgets["backlights"] = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=6
        )

        output_label = Gtk.Label(label="Display", xalign=0)
        output_label.add_css_class("subtitle")
        card.append(output_label)
        self.display_widgets["output_model"] = Gtk.StringList.new([])
        self.display_widgets["output_dropdown"] = Gtk.DropDown(
            model=self.display_widgets["output_model"]
        )
        self.display_widgets["output_dropdown"].connect(
            "notify::selected", self._on_display_output_selected
        )
        card.append(self.display_widgets["output_dropdown"])

        mode_label = Gtk.Label(label="Resolution / refresh rate", xalign=0)
        mode_label.add_css_class("subtitle")
        card.append(mode_label)
        self.display_widgets["mode_model"] = Gtk.StringList.new([])
        self.display_widgets["mode_dropdown"] = Gtk.DropDown(
            model=self.display_widgets["mode_model"]
        )
        card.append(self.display_widgets["mode_dropdown"])

        rotation_label = Gtk.Label(label="Orientation", xalign=0)
        rotation_label.add_css_class("subtitle")
        card.append(rotation_label)
        self.display_widgets["rotation_model"] = Gtk.StringList.new(
            ["Normal", "Left", "Right", "Inverted"]
        )
        self.display_widgets["rotation_dropdown"] = Gtk.DropDown(
            model=self.display_widgets["rotation_model"]
        )
        card.append(self.display_widgets["rotation_dropdown"])

        apply_button = Gtk.Button(label="Apply with automatic rollback")
        apply_button.add_css_class("suggested-action")
        apply_button.set_halign(Gtk.Align.START)
        apply_button.connect("clicked", self._apply_display_change)
        self.display_widgets["apply_button"] = apply_button
        card.append(apply_button)
        card.append(self.display_widgets["outputs"])
        card.append(self.display_widgets["backlights"])
        card.append(self._build_screen_cropper())

    def _build_screen_cropper(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        heading = Gtk.Label(label="Screen Cropper — preview only", xalign=0)
        heading.add_css_class("card-title")
        card.append(heading)
        card.append(Gtk.Label(
            label="Define a usable rectangle inside the current display. The schematic preview marks the retained area in orange and the excluded area in grey; it is not a live screenshot and does not crop the physical signal or change your display.",
            xalign=0, wrap=True,
        ))
        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        fields = [
            ("width", "Width (px)", "e.g. 1500"),
            ("height", "Height (px)", "e.g. 900"),
            ("x", "Left offset (px)", "0"),
            ("y", "Top offset (px)", "0"),
        ]
        for row, (key, label_text, placeholder) in enumerate(fields):
            label = Gtk.Label(label=label_text, xalign=0)
            entry = Gtk.Entry()
            entry.set_placeholder_text(placeholder)
            entry.set_input_purpose(Gtk.InputPurpose.DIGITS)
            grid.attach(label, 0, row, 1, 1)
            grid.attach(entry, 1, row, 1, 1)
            self.crop_widgets[key] = entry
        card.append(grid)
        preview = Gtk.DrawingArea()
        preview.set_content_width(320)
        preview.set_content_height(180)
        preview.set_hexpand(True)
        preview.set_draw_func(self._draw_crop_preview)
        self.crop_widgets["preview"] = preview
        card.append(preview)
        legend = Gtk.Label(
            label="Orange : zone conservée · Gris : zone exclue",
            xalign=0, wrap=True,
        )
        legend.add_css_class("subtitle")
        card.append(legend)
        analyze = Gtk.Button(label="Analyze crop area")
        analyze.set_halign(Gtk.Align.START)
        analyze.connect("clicked", self._analyze_screen_crop)
        card.append(analyze)
        result = Gtk.Label(label="Select a display, enter the usable rectangle and analyze it.", xalign=0, wrap=True)
        result.add_css_class("status")
        self.crop_widgets["result"] = result
        card.append(result)
        return card

    def _draw_crop_preview(self, _area, cr, width, height):
        """Draw a proportional, schematic preview of the selected crop rectangle."""
        cr.set_source_rgb(0.08, 0.10, 0.13)
        cr.paint()

        data = self.crop_preview_data
        if data:
            display_width = data["display_width"]
            display_height = data["display_height"]
        else:
            output = self._selected_display()
            mode = output.get("current_mode", "") if output else ""
            match = re.fullmatch(r"(\d+)x(\d+)", mode)
            if not match:
                cr.set_source_rgb(0.78, 0.82, 0.87)
                cr.select_font_face("Sans", 0, 0)
                cr.set_font_size(12)
                cr.move_to(16, height / 2)
                cr.show_text("Aucun écran actif à prévisualiser")
                return
            display_width, display_height = int(match.group(1)), int(match.group(2))
            if output.get("rotation") in {"left", "right"}:
                display_width, display_height = display_height, display_width

        margin = 18.0
        available_width = max(1.0, width - 2 * margin)
        available_height = max(1.0, height - 2 * margin)
        scale = min(available_width / display_width, available_height / display_height)
        screen_width = display_width * scale
        screen_height = display_height * scale
        left = (width - screen_width) / 2
        top = (height - screen_height) / 2

        cr.set_source_rgb(0.19, 0.23, 0.28)
        cr.rectangle(left, top, screen_width, screen_height)
        cr.fill()
        cr.set_source_rgb(0.48, 0.54, 0.61)
        cr.set_line_width(1.2)
        cr.rectangle(left, top, screen_width, screen_height)
        cr.stroke()

        if data:
            crop_left = left + data["x"] * scale
            crop_top = top + data["y"] * scale
            crop_width = data["width"] * scale
            crop_height = data["height"] * scale
            cr.set_source_rgba(0.94, 0.54, 0.21, 0.34)
            cr.rectangle(crop_left, crop_top, crop_width, crop_height)
            cr.fill()
            cr.set_source_rgb(0.98, 0.59, 0.25)
            cr.set_line_width(2.0)
            cr.rectangle(crop_left, crop_top, crop_width, crop_height)
            cr.stroke()
            if crop_width > 90 and crop_height > 24:
                cr.set_source_rgb(0.96, 0.96, 0.96)
                cr.select_font_face("Sans", 0, 0)
                cr.set_font_size(11)
                cr.move_to(crop_left + 8, crop_top + 17)
                cr.show_text("ZONE CONSERVÉE")
        else:
            cr.set_source_rgb(0.78, 0.82, 0.87)
            cr.select_font_face("Sans", 0, 0)
            cr.set_font_size(11)
            cr.move_to(left + 8, top + 18)
            cr.show_text("Écran complet")

    def _analyze_screen_crop(self, _button):
        output = self._selected_display()
        if output is None:
            self.crop_widgets["result"].set_text("No connected display is selected.")
            return
        values = {key: self.crop_widgets[key].get_text().strip() for key in ("width", "height", "x", "y")}
        values["x"] = values["x"] or "0"
        values["y"] = values["y"] or "0"
        result = backend.analyze_screen_crop(
            output["name"], values["width"], values["height"], values["x"], values["y"]
        )
        if not result.get("ok"):
            self.crop_preview_data = None
            self.crop_widgets["preview"].queue_draw()
            bounds = ""
            if result.get("display_width"):
                bounds = f" Current bounds: {result['display_width']} × {result['display_height']} px."
            self.crop_widgets["result"].set_text(result.get("error", "Analysis failed.") + bounds)
            return
        self.crop_preview_data = result
        self.crop_widgets["preview"].queue_draw()
        self.crop_widgets["result"].set_text(
            f"Valid rectangle: {result['width']} × {result['height']} px at "
            f"({result['x']}, {result['y']}). Remaining right: {result['right_remaining']} px; "
            f"bottom: {result['bottom_remaining']} px. Area retained: {result['retained_percent']}%. "
            "Geometry only — nothing has been applied."
        )

    def _refresh_display_status(self):
        display = backend.read_display_status()
        if not display.get("ok"):
            self.status_labels["display"].set_text(
                f"Unavailable: {display.get('error', 'unknown error')}"
            )
            self.display_widgets["apply_button"].set_sensitive(False)
            return
        self.display_outputs = display.get("outputs", [])
        self.status_labels["display"].set_text(
            f"{len(self.display_outputs)} connected display(s) · X11 RandR"
            if self.display_outputs else "No connected display detected"
        )

        output_model = self.display_widgets["output_model"]
        self._building_display_ui = True
        output_model.splice(
            0, output_model.get_n_items(),
            [item["name"] for item in self.display_outputs],
        )
        selected = next(
            (i for i, item in enumerate(self.display_outputs) if item["primary"]),
            0 if self.display_outputs else Gtk.INVALID_LIST_POSITION,
        )
        self.display_widgets["output_dropdown"].set_selected(selected)
        self._building_display_ui = False
        self._populate_display_modes()
        selected_output = self._selected_display()
        if selected_output and selected_output.get("current_mode"):
            dimensions = selected_output["current_mode"].split("x")
            if len(dimensions) == 2:
                if not self.crop_widgets["width"].get_text():
                    self.crop_widgets["width"].set_text(dimensions[0])
                if not self.crop_widgets["height"].get_text():
                    self.crop_widgets["height"].set_text(dimensions[1])

        outputs_box = self.display_widgets["outputs"]
        while child := outputs_box.get_first_child():
            outputs_box.remove(child)
        for output in self.display_outputs:
            primary = " · Primary" if output["primary"] else ""
            outputs_box.append(Gtk.Label(
                label=f"{output['name']} · {output['current_mode'] or 'No active mode'} · "
                      f"{output['geometry']}{primary} · {output.get('rotation', 'normal')}",
                xalign=0,
                wrap=True,
            ))

        backlights_box = self.display_widgets["backlights"]
        while child := backlights_box.get_first_child():
            backlights_box.remove(child)
        backlights = display.get("backlights", [])
        if backlights:
            for device in backlights:
                device_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                can_write = bool(device.get("writable") and device.get("tool_available"))
                access_text = "Available in this session" if can_write else "Read-only: permission or brightnessctl unavailable"
                device_box.append(Gtk.Label(
                    label=f"Backlight {device['name']} · {device['percent']}% ({device['current']}/{device['maximum']}) · {access_text}",
                    xalign=0, wrap=True,
                ))
                control_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 1)
                scale.set_hexpand(True)
                scale.set_draw_value(False)
                scale.set_value(max(5, min(100, device["percent"])))
                scale.set_sensitive(can_write)
                apply_button = Gtk.Button(label="Apply brightness")
                apply_button.set_sensitive(can_write)
                apply_button.connect("clicked", self._apply_backlight_change, device["name"], scale)
                control_row.append(scale)
                control_row.append(apply_button)
                device_box.append(control_row)
                backlights_box.append(device_box)
        else:
            backlights_box.append(Gtk.Label(
                label="No readable backlight device detected. Brightness controls are unavailable.",
                xalign=0, wrap=True,
            ))

    def _apply_backlight_change(self, _button, device_name, scale):
        result = backend.set_backlight_percent(device_name, round(scale.get_value()))
        if not result.get("ok"):
            self._show_error("Brightness could not be changed", result.get("error", "Unknown error"))
        self._refresh_display_status()

    def _selected_display(self):
        index = self.display_widgets["output_dropdown"].get_selected()
        return self.display_outputs[index] if index < len(self.display_outputs) else None

    def _populate_display_modes(self):
        output = self._selected_display()
        self.display_choices = []
        labels = []
        if output:
            for mode in output["modes"]:
                if mode["refresh_rates"]:
                    for rate in mode["refresh_rates"]:
                        labels.append(f"{mode['resolution']} · {rate['hz']:g} Hz")
                        self.display_choices.append({
                            "resolution": mode["resolution"],
                            "rate": rate["hz"],
                        })
                else:
                    labels.append(mode["resolution"])
                    self.display_choices.append({
                        "resolution": mode["resolution"], "rate": None,
                    })

        self._building_display_ui = True
        model = self.display_widgets["mode_model"]
        model.splice(0, model.get_n_items(), labels)
        selected_mode = 0
        if output and self.display_choices:
            selected_mode = next(
                (
                    i for i, choice in enumerate(self.display_choices)
                    if choice["resolution"] == output["current_mode"]
                    and (
                        choice["rate"] is None
                        or output.get("current_refresh") is not None
                        and abs(choice["rate"] - output["current_refresh"]) < 0.02
                    )
                ),
                0,
            )
        self.display_widgets["mode_dropdown"].set_selected(
            selected_mode if self.display_choices else Gtk.INVALID_LIST_POSITION
        )
        rotation_names = ["normal", "left", "right", "inverted"]
        rotation = output.get("rotation", "normal") if output else "normal"
        self.display_widgets["rotation_dropdown"].set_selected(
            rotation_names.index(rotation) if rotation in rotation_names else 0
        )
        self.display_widgets["apply_button"].set_sensitive(bool(output and self.display_choices))
        self._building_display_ui = False

    def _on_display_output_selected(self, _dropdown, _property):
        if not self._building_display_ui:
            self._populate_display_modes()
            self.crop_preview_data = None
            if "preview" in self.crop_widgets:
                self.crop_widgets["preview"].queue_draw()

    def _apply_display_change(self, _button):
        output = self._selected_display()
        mode_index = self.display_widgets["mode_dropdown"].get_selected()
        rotation_index = self.display_widgets["rotation_dropdown"].get_selected()
        if not output or mode_index >= len(self.display_choices):
            return
        choice = self.display_choices[mode_index]
        rotations = ["normal", "left", "right", "inverted"]
        rotation = rotations[rotation_index] if rotation_index < len(rotations) else "normal"
        result = backend.begin_display_change(
            output["name"], choice["resolution"], choice["rate"], rotation
        )
        if not result.get("ok"):
            self._show_error(
                "Display change was not applied",
                result.get("error", "Unknown error"),
            )
            self._refresh_display_status()
            return
        if result.get("unchanged"):
            return
        self.pending_display_token = result["token"]
        dialog = Gtk.AlertDialog()
        dialog.set_message("Is the display still usable?")
        dialog.set_detail(
            "Phoenix will restore the previous display settings automatically in "
            f"{result['timeout_seconds']} seconds. Choose Keep only if the picture "
            "is clear and usable. If you do nothing or close this window, it will revert."
        )
        dialog.set_buttons(["Revert now", "Keep this display"])
        dialog.set_cancel_button(0)
        dialog.set_default_button(0)
        dialog.set_modal(True)
        dialog.choose(
            self.window, None, self._on_display_confirmation,
            self.pending_display_token,
        )

    def _on_display_confirmation(self, dialog, result, token):
        try:
            choice = dialog.choose_finish(result)
        except GLib.Error:
            return
        keep = choice == 1
        outcome = backend.resolve_display_change(token, keep)
        if not outcome.get("ok"):
            self._show_error(
                "Display confirmation expired",
                outcome.get("error", "The previous layout is being restored."),
            )
        elif keep:
            self.status_labels["display"].set_text("Display layout confirmed")
        else:
            self.status_labels["display"].set_text("Restoring previous display layout…")
            GLib.timeout_add(500, self._refresh_display_after_rollback)

    def _refresh_display_after_rollback(self):
        self._refresh_display_status()
        return GLib.SOURCE_REMOVE

    def _build_audio_controls(self, card):
        self._building_audio_ui = True

        output_label = Gtk.Label(label="Output device", xalign=0)
        output_label.add_css_class("subtitle")
        card.append(output_label)
        output_model = Gtk.StringList.new([])
        output_dropdown = Gtk.DropDown(model=output_model)
        output_dropdown.set_hexpand(True)
        output_dropdown.connect("notify::selected", self._on_output_selected)
        self.audio_widgets["output_model"] = output_model
        self.audio_widgets["output_dropdown"] = output_dropdown
        card.append(output_dropdown)

        output_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        output_volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        output_volume.set_hexpand(True)
        output_volume.set_draw_value(False)
        output_volume.connect("value-changed", self._on_output_volume_changed)
        output_value = Gtk.Label(label="—", width_chars=5)
        output_mute = Gtk.Button(label="Mute")
        output_mute.connect("clicked", self._on_output_mute)
        self.audio_widgets["output_volume"] = output_volume
        self.audio_widgets["output_value"] = output_value
        self.audio_widgets["output_mute"] = output_mute
        output_row.append(output_volume)
        output_row.append(output_value)
        output_row.append(output_mute)
        card.append(output_row)

        input_label = Gtk.Label(label="Microphone", xalign=0)
        input_label.add_css_class("subtitle")
        card.append(input_label)
        input_model = Gtk.StringList.new([])
        input_dropdown = Gtk.DropDown(model=input_model)
        input_dropdown.set_hexpand(True)
        input_dropdown.connect("notify::selected", self._on_input_selected)
        self.audio_widgets["input_model"] = input_model
        self.audio_widgets["input_dropdown"] = input_dropdown
        card.append(input_dropdown)

        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        input_volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        input_volume.set_hexpand(True)
        input_volume.set_draw_value(False)
        input_volume.connect("value-changed", self._on_input_volume_changed)
        input_value = Gtk.Label(label="—", width_chars=5)
        input_mute = Gtk.Button(label="Mute mic")
        input_mute.connect("clicked", self._on_input_mute)
        self.audio_widgets["input_volume"] = input_volume
        self.audio_widgets["input_value"] = input_value
        self.audio_widgets["input_mute"] = input_mute
        input_row.append(input_volume)
        input_row.append(input_value)
        input_row.append(input_mute)
        card.append(input_row)

        apps_label = Gtk.Label(label="Application volumes", xalign=0)
        apps_label.add_css_class("subtitle")
        card.append(apps_label)
        self.audio_widgets["apps_box"] = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=8
        )
        card.append(self.audio_widgets["apps_box"])
        self._building_audio_ui = False

    @staticmethod
    def _format_result(result, formatter):
        if not result.get("ok"):
            return f"Unavailable: {result.get('error', 'unknown error')}"
        return formatter(result)

    def refresh_status(self):
        network = backend.read_network_status()
        self.network_data = network
        self.status_labels["network"].set_text(self._format_result(
            network,
            lambda data: (
                f"{data['state']} · Wi-Fi "
                f"{'On' if data['wifi_enabled'] else 'Off'} · "
                f"hardware {'available' if data['wifi_hardware'] else 'blocked'}"
            ),
        ))
        self.action_buttons["wifi"].set_label(
            "Turn Wi-Fi off" if network.get("ok") and network.get("wifi_enabled")
            else "Turn Wi-Fi on"
        )
        self.action_buttons["wifi"].set_sensitive(
            bool(network.get("ok") and (network.get("wifi_hardware") or network.get("wifi_enabled")))
        )

        bluetooth = backend.read_bluetooth_status()
        self.bluetooth_adapters = bluetooth.get("adapters", [])
        self.status_labels["bluetooth"].set_text(self._format_result(
            bluetooth, lambda data: data["summary"]
        ))
        self.action_buttons["bluetooth"].set_sensitive(
            bool(bluetooth.get("ok") and self.bluetooth_adapters)
        )
        if self.bluetooth_adapters:
            first = self.bluetooth_adapters[0]
            self.action_buttons["bluetooth"].set_label(
                "Turn Bluetooth off" if first["powered"] else "Turn Bluetooth on"
            )
        else:
            self.action_buttons["bluetooth"].set_label("Bluetooth unavailable")

        audio = backend.read_audio_status()
        self.audio_data = audio
        self.status_labels["audio"].set_text(self._format_result(
            audio,
            lambda data: f"{data['server']} · {len(data['sinks'])} output(s), "
                         f"{len(data['sources'])} input(s)",
        ))
        self._refresh_audio_widgets(audio)
        self._refresh_display_status()
        self._refresh_notification_status()
        self._refresh_gaming_mode_status()

    def _refresh_gaming_mode_status(self):
        state_home = os.environ.get("XDG_STATE_HOME") or str(
            Path(os.environ.get("HOME", str(Path.home()))) / ".local" / "state"
        )
        state_path = Path(state_home) / "phoenix-os" / "gaming-mode-performance.json"
        if not state_path.exists():
            self.gaming_mode_status.set_text(
                "No temporary CPU tuning is awaiting restoration."
            )
            return
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.gaming_mode_status.set_text(
                "Recovery state is unreadable; the file has been preserved."
            )
            return
        if (not isinstance(state, dict) or state.get("version") != 1
                or state.get("backend") != "cpufreq"
                or not isinstance(state.get("entries"), list)):
            self.gaming_mode_status.set_text(
                "Unrecognized recovery state; no system setting was changed."
            )
            return
        status = state.get("status")
        count = len(state["entries"])
        if status == "active":
            message = f"Temporary CPU tuning active · {count} CPU interface(s) recorded."
        elif status == "needs-review":
            message = "Restoration needs review · external changes were preserved."
        elif status == "prepared":
            message = "A performance change was interrupted; recovery may be needed."
        else:
            message = "A recovery record exists · open Gaming Mode to review it."
        self.gaming_mode_status.set_text(message)

    def _refresh_notification_status(self):
        state = backend.read_do_not_disturb()
        if not state.get("ok"):
            self.status_labels["do-not-disturb"].set_text(
                f"Unavailable: {state.get('error', 'unknown error')}"
            )
            self.dnd_switch.set_sensitive(False)
            return
        self._updating_dnd_switch = True
        self.dnd_switch.set_active(state["enabled"])
        self.dnd_switch.set_sensitive(True)
        self._updating_dnd_switch = False
        self.status_labels["do-not-disturb"].set_text(
            "Do Not Disturb is on" if state["enabled"] else "Notifications are allowed"
        )

    def _on_dnd_changed(self, switch, _param):
        if self._updating_dnd_switch:
            return
        enabled = switch.get_active()
        result = backend.set_do_not_disturb(enabled)
        if not result.get("ok"):
            self._updating_dnd_switch = True
            switch.set_active(not enabled)
            self._updating_dnd_switch = False
            self._show_error(
                "Do Not Disturb could not be changed",
                result.get("error", "Unknown error"),
            )
        self._refresh_notification_status()

    def _replace_dropdown_items(self, model, items, selected_name):
        self._building_audio_ui = True
        model.splice(0, model.get_n_items(), [
            item["description"] for item in items
        ])
        selected = next(
            (i for i, item in enumerate(items) if item["name"] == selected_name),
            Gtk.INVALID_LIST_POSITION,
        )
        model_owner = (
            self.audio_widgets["output_dropdown"]
            if model is self.audio_widgets["output_model"]
            else self.audio_widgets["input_dropdown"]
        )
        model_owner.set_selected(selected)
        self._building_audio_ui = False

    def _refresh_audio_widgets(self, audio):
        if not audio.get("ok"):
            for key in ("output_volume", "output_mute", "input_volume", "input_mute"):
                self.audio_widgets[key].set_sensitive(False)
            return

        sinks = audio["sinks"]
        sources = audio["sources"]
        self._replace_dropdown_items(
            self.audio_widgets["output_model"], sinks, audio["default_sink"]
        )
        self._replace_dropdown_items(
            self.audio_widgets["input_model"], sources, audio["default_source"]
        )

        current_sink = next(
            (item for item in sinks if item["name"] == audio["default_sink"]), None
        )
        current_source = next(
            (item for item in sources if item["name"] == audio["default_source"]), None
        )
        self._building_audio_ui = True
        for key in ("output_volume", "output_mute", "input_volume", "input_mute"):
            self.audio_widgets[key].set_sensitive(True)
        if current_sink:
            self.audio_widgets["output_volume"].set_value(current_sink["volume"])
            self.audio_widgets["output_value"].set_text(f"{current_sink['volume']}%")
            self.audio_widgets["output_mute"].set_label(
                "Unmute" if current_sink["mute"] else "Mute"
            )
        if current_source:
            self.audio_widgets["input_volume"].set_value(current_source["volume"])
            self.audio_widgets["input_value"].set_text(f"{current_source['volume']}%")
            self.audio_widgets["input_mute"].set_label(
                "Unmute mic" if current_source["mute"] else "Mute mic"
            )
        self._building_audio_ui = False
        self._refresh_application_rows(audio["applications"])

    def _refresh_application_rows(self, applications):
        box = self.audio_widgets["apps_box"]
        while child := box.get_first_child():
            box.remove(child)
        self.application_rows.clear()
        if not applications:
            box.append(Gtk.Label(
                label="No active application audio streams.",
                xalign=0,
            ))
            return

        for app in applications:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            name = Gtk.Label(label=app["name"], xalign=0)
            name.set_hexpand(True)
            name.set_ellipsize(3)
            scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
            scale.set_hexpand(True)
            scale.set_draw_value(False)
            scale.set_value(app["volume"])
            scale.connect("value-changed", self._on_application_volume_changed, app["index"])
            mute = Gtk.Button(label="Unmute" if app["mute"] else "Mute")
            mute.connect("clicked", self._on_application_mute, app["index"], app["mute"])
            row.append(name)
            row.append(scale)
            row.append(mute)
            box.append(row)
            self.application_rows[app["index"]] = {
                "scale": scale, "mute": mute, "muted": app["mute"]
            }

    def _schedule_audio_refresh(self):
        if self._audio_update_source is not None:
            GLib.source_remove(self._audio_update_source)
        self._audio_update_source = GLib.timeout_add(250, self._finish_audio_change)

    def _finish_audio_change(self):
        self._audio_update_source = None
        self.refresh_status()
        return GLib.SOURCE_REMOVE

    def _handle_audio_result(self, result, refresh=True):
        if not result.get("ok"):
            self._show_error("Audio setting could not be changed", result.get("error", "Unknown error"))
        elif refresh:
            self._schedule_audio_refresh()

    def _on_output_volume_changed(self, scale):
        if self._building_audio_ui:
            return
        value = round(scale.get_value())
        self.audio_widgets["output_value"].set_text(f"{value}%")
        self._handle_audio_result(backend.set_output_volume(value), refresh=False)

    def _on_output_mute(self, _button):
        current = next(
            (item for item in self.audio_data.get("sinks", [])
             if item["name"] == self.audio_data.get("default_sink")),
            None,
        )
        if current:
            self._handle_audio_result(backend.set_output_mute(not current["mute"]))

    def _on_output_selected(self, dropdown, _property):
        if self._building_audio_ui:
            return
        index = dropdown.get_selected()
        items = self.audio_data.get("sinks", [])
        if index < len(items):
            self._handle_audio_result(backend.set_default_output(items[index]["name"]))

    def _on_input_volume_changed(self, scale):
        if self._building_audio_ui:
            return
        value = round(scale.get_value())
        self.audio_widgets["input_value"].set_text(f"{value}%")
        self._handle_audio_result(backend.set_input_volume(value), refresh=False)

    def _on_input_mute(self, _button):
        current = next(
            (item for item in self.audio_data.get("sources", [])
             if item["name"] == self.audio_data.get("default_source")),
            None,
        )
        if current:
            self._handle_audio_result(backend.set_input_mute(not current["mute"]))

    def _on_input_selected(self, dropdown, _property):
        if self._building_audio_ui:
            return
        index = dropdown.get_selected()
        items = self.audio_data.get("sources", [])
        if index < len(items):
            self._handle_audio_result(backend.set_default_input(items[index]["name"]))

    def _on_application_volume_changed(self, scale, stream_id):
        if self._building_audio_ui:
            return
        self._handle_audio_result(
            backend.set_application_volume(stream_id, round(scale.get_value())),
            refresh=False,
        )

    def _on_application_mute(self, _button, stream_id, currently_muted):
        self._handle_audio_result(
            backend.set_application_mute(stream_id, not currently_muted)
        )

    def _confirm(self, title, message, callback):
        dialog = Gtk.AlertDialog()
        dialog.set_message(title)
        dialog.set_detail(message)
        dialog.set_buttons(["Cancel", "Confirm"])
        dialog.set_cancel_button(0)
        dialog.set_default_button(0)
        dialog.set_modal(True)
        dialog.choose(self.window, None, self._on_confirmation_choice, callback)

    @staticmethod
    def _on_confirmation_choice(dialog, result, callback):
        try:
            choice = dialog.choose_finish(result)
        except GLib.Error:
            return
        if choice == 1:
            callback()

    def _request_wifi_toggle(self, _button):
        if not self.network_data.get("ok"):
            return
        target = not self.network_data.get("wifi_enabled", False)
        action = "disable" if not target else "enable"
        self._confirm(
            f"{'Turn off' if not target else 'Turn on'} Wi-Fi?",
            f"Phoenix will ask NetworkManager to {action} the Wi-Fi radio. "
            "Your current wireless connection may be interrupted.",
            lambda: self._apply_wifi_toggle(target),
        )

    def _apply_wifi_toggle(self, enabled):
        result = backend.set_wifi_enabled(enabled)
        if not result.get("ok"):
            self._show_error("Wi-Fi could not be changed", result.get("error", "Unknown error"))
        self.refresh_status()

    def _request_bluetooth_toggle(self, _button):
        if not self.bluetooth_adapters:
            return
        adapter = self.bluetooth_adapters[0]
        target = not adapter["powered"]
        self._confirm(
            f"{'Turn on' if target else 'Turn off'} Bluetooth?",
            f"Change Bluetooth power for adapter {adapter.get('alias') or adapter.get('address') or adapter['path']}?",
            lambda: self._apply_bluetooth_toggle(adapter["path"], target),
        )

    def _apply_bluetooth_toggle(self, adapter_path, enabled):
        result = backend.set_bluetooth_enabled(adapter_path, enabled)
        if not result.get("ok"):
            self._show_error("Bluetooth could not be changed", result.get("error", "Unknown error"))
        self.refresh_status()

    def _show_error(self, title, message):
        dialog = Gtk.AlertDialog()
        dialog.set_message(title)
        dialog.set_detail(message)
        dialog.set_buttons(["OK"])
        dialog.set_modal(True)
        dialog.show(self.window)

    @staticmethod
    def _launch(_button, argv):
        try:
            Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error as error:
            print(f"Unable to launch settings: {error}")


if __name__ == "__main__":
    PhoenixControlCenter().run()
