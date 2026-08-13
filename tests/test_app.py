import json

import pytest

import app


def test_bridge_status_requires_matching_timestamp(tmp_path, monkeypatch):
    bridge_file = tmp_path / "premiere_cmd.json"
    monkeypatch.setattr(app, "BRIDGE_FILE", bridge_file)
    bridge_file.write_text(json.dumps({"timestamp": 12.5, "status": "processing"}), encoding="utf-8")

    assert app.read_bridge_status(12.5) == "processing"
    assert app.read_bridge_status(12.6) is None


def test_send_command_returns_written_timestamp(tmp_path, monkeypatch):
    bridge_file = tmp_path / "premiere_cmd.json"
    monkeypatch.setattr(app, "BRIDGE_FILE", bridge_file)

    timestamp = app.send_command({"name": "Test Effect", "type": "video"})
    payload = json.loads(bridge_file.read_text(encoding="utf-8"))

    assert timestamp == payload["timestamp"]
    assert payload["status"] == "pending"
    assert payload["command"] == "applyEffect"


def test_parse_premiere_nest_shortcut(tmp_path):
    kys_file = tmp_path / "Custom.kys"
    kys_file.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<keysets>
  <item>
    <virtualkey>2147483726</virtualkey>
    <modifier.ctrl>false</modifier.ctrl>
    <modifier.alt>false</modifier.alt>
    <modifier.shift>true</modifier.shift>
    <commandname>cmd.clip.nestify</commandname>
  </item>
</keysets>
""",
        encoding="utf-8",
    )

    shortcut = app.parse_premiere_command_shortcut(kys_file, "cmd.clip.nestify")

    assert shortcut == app.PremiereCommandShortcut(vk=ord("N"), shift=True)



def test_parse_premiere_shortcut_normalizes_lowercase_virtual_key(tmp_path):
    kys_file = tmp_path / "Custom.kys"
    kys_file.write_text(
        """<keysets><item><virtualkey>2147483760</virtualkey><modifier.ctrl>true</modifier.ctrl><modifier.alt>true</modifier.alt><modifier.shift>true</modifier.shift><commandname>cmd.sequence.edit.label.0</commandname></item></keysets>""",
        encoding="utf-8",
    )

    shortcut = app.parse_premiere_command_shortcut(kys_file, "cmd.sequence.edit.label.0")

    assert shortcut == app.PremiereCommandShortcut(vk=ord("P"), ctrl=True, alt=True, shift=True)


def test_native_nest_dialog_fills_custom_name(monkeypatch):
    sent = []
    monkeypatch.setattr(
        app,
        "send_native_shortcut",
        lambda shortcut: sent.append(("key", shortcut)) or True,
    )
    monkeypatch.setattr(
        app,
        "send_native_unicode_text",
        lambda text: sent.append(("text", text)) or True,
    )

    assert app.fill_and_confirm_native_nest_dialog("Cena São João")
    assert sent == [
        ("key", app.PremiereCommandShortcut(vk=0x41, ctrl=True)),
        ("text", "Cena São João"),
        ("key", app.PremiereCommandShortcut(vk=0x0D)),
    ]


def test_native_nest_dialog_without_name_only_confirms(monkeypatch):
    sent = []
    monkeypatch.setattr(
        app,
        "send_native_shortcut",
        lambda shortcut: sent.append(shortcut) or True,
    )

    assert app.fill_and_confirm_native_nest_dialog("")
    assert sent == [app.PremiereCommandShortcut(vk=0x0D)]


def test_native_nest_dialog_falls_back_to_keyboard_text(monkeypatch):
    sent = []
    monkeypatch.setattr(app, "send_native_shortcut", lambda shortcut: sent.append(("key", shortcut.vk)) or True)
    monkeypatch.setattr(app, "send_native_unicode_text", lambda _text: False)
    monkeypatch.setattr(app, "send_native_keyboard_text", lambda text: sent.append(("fallback", text)) or True)

    assert app.fill_and_confirm_native_nest_dialog("My Custom Nest")
    assert sent == [("key", 0x41), ("key", 0x41), ("fallback", "My Custom Nest"), ("key", 0x0D)]

def test_send_nest_command(tmp_path, monkeypatch):
    bridge_file = tmp_path / "premiere_cmd.json"
    monkeypatch.setattr(app, "BRIDGE_FILE", bridge_file)

    timestamp = app.send_command({
        "name": "Nest / Aninhar clipes",
        "category": "Timeline",
        "type": "timeline_action",
        "action": "nest",
        "nestMode": "premiere",
        "nestName": "Interview selects",
        "nestBin": "Nested Sequences",
    })
    payload = json.loads(bridge_file.read_text(encoding="utf-8"))

    assert timestamp == payload["timestamp"]
    assert payload["status"] == "pending"
    assert payload["command"] == "nestSelection"
    assert payload["action"] == "nest"
    assert payload["nestName"] == "Interview selects"
    assert payload["nestBin"] == "Nested Sequences"


def test_send_nest_api_command(tmp_path, monkeypatch):
    bridge_file = tmp_path / "premiere_cmd.json"
    monkeypatch.setattr(app, "BRIDGE_FILE", bridge_file)

    timestamp = app.send_command({
        "name": "Nest / Aninhar clipes",
        "category": "Timeline",
        "type": "timeline_action",
        "action": "nest",
        "nestMode": "api",
        "nestName": "",
        "nestBin": "Organizacao/Nests",
    })
    payload = json.loads(bridge_file.read_text(encoding="utf-8"))

    assert timestamp == payload["timestamp"]
    assert payload["status"] == "pending"
    assert payload["command"] == "nestSelectionApi"
    assert payload["action"] == "nest"
    assert payload["nestBin"] == "Nested Sequences"


def test_label_command_accepts_slash_and_plain_aliases():
    assert app.parse_label_command("/label") == ""
    assert app.parse_label_command("/l") == ""
    assert app.parse_label_command("/L pink") == "pink"
    assert app.parse_label_command("L") == ""
    assert app.parse_label_command("label") == ""
    assert app.parse_label_command("labels crimson") == "crimson"
    assert app.parse_label_command("etiqueta pink") == "pink"
    assert app.parse_label_command("rótulos cyan") == "cyan"
    assert app.parse_label_command("color") is None


def test_nest_action_is_searchable(tmp_path):
    loader = app.EffectsLoader(app.DataPaths(
        effects_file=tmp_path / "effects.json",
        presets_file=tmp_path / "presets.json",
        project_items_file=tmp_path / "project_items.json",
        favorites_file=tmp_path / "favorites.json",
    ))

    assert loader.search("nest").items[0]["action"] == "nest"
    assert loader.search("aninhar").items[0]["action"] == "nest"
    assert len([item for item in app.TIMELINE_ACTIONS if item["action"] == "nest"]) == 1


def test_automatic_nest_prefers_api_for_multiple_audio_tracks(tmp_path, monkeypatch):
    selection_file = tmp_path / "selection.json"
    selection_file.write_text(json.dumps([
        {"isAudio": False, "trackIndex": 0},
        {"isAudio": True, "trackIndex": 0},
        {"isAudio": True, "trackIndex": 2},
    ]), encoding="utf-8")
    monkeypatch.setattr(app, "SELECTION_FILE", selection_file)
    monkeypatch.setattr(app, "find_premiere_command_shortcut", lambda _command: (app.PremiereCommandShortcut(vk=78), None))

    assert app.resolve_nest_mode("auto") == "api"


def test_automatic_nest_prefers_native_for_simple_selection(tmp_path, monkeypatch):
    selection_file = tmp_path / "selection.json"
    selection_file.write_text(json.dumps([
        {"isAudio": False, "trackIndex": 0},
        {"isAudio": True, "trackIndex": 0},
    ]), encoding="utf-8")
    monkeypatch.setattr(app, "SELECTION_FILE", selection_file)
    monkeypatch.setattr(app, "find_premiere_command_shortcut", lambda _command: (app.PremiereCommandShortcut(vk=78), None))

    assert app.resolve_nest_mode("auto") == "premiere"


def test_nest_preferences_preserve_language(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt"}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    app.save_nest_preferences("api")

    assert json.loads(settings_file.read_text(encoding="utf-8")) == {
        "language": "pt",
        "nest": {"mode": "api"},
    }


def test_bridge_terminal_statuses():
    assert not app.bridge_status_is_terminal("pending")
    assert not app.bridge_status_is_terminal("processing")
    assert app.bridge_status_is_terminal("done")
    assert app.bridge_status_is_terminal("error_no_selection")
    assert app.bridge_status_is_success("done")
    assert not app.bridge_status_is_success("error")


class FakeRoot:
    def __init__(self):
        self.posts = []
        self.after_calls = []

    def winfo_exists(self):
        return True

    def post(self, callback):
        self.posts.append(callback)

    def after(self, delay, callback):
        self.after_calls.append((delay, callback))
        return len(self.after_calls)


class FakePalette:
    def __init__(self):
        self.root = FakeRoot()
        self.toggles = []

    def toggle(self, **kwargs):
        self.toggles.append(kwargs)

    def request_exit(self):
        pass


class FakeDebug:
    def toggle(self):
        pass


def test_hotkey_dispatch_uses_direct_post(monkeypatch):
    palette = FakePalette()
    listener = app.HotkeyListener(palette, FakeDebug())
    spec = next(spec for spec in listener._specs if spec.name == "quit")

    listener._schedule_dispatch(spec)

    assert len(palette.root.posts) == 1
    assert palette.root.after_calls == []


def test_main_hotkey_is_ignored_when_premiere_is_not_focused(monkeypatch):
    palette = FakePalette()
    listener = app.HotkeyListener(palette, FakeDebug())
    spec = next(spec for spec in listener._specs if spec.name == "toggle_palette")
    monkeypatch.setattr(app, "premiere_is_focused", lambda: False)

    listener._dispatch_hotkey(spec)

    assert palette.toggles == []


def test_native_activation_does_not_restore_maximized_window(monkeypatch):
    calls = []

    class FakeUser32:
        def ShowWindow(self, *args):
            calls.append(("restore", args))

        def BringWindowToTop(self, *args):
            calls.append(("top", args))

        def SetForegroundWindow(self, *args):
            calls.append(("foreground", args))

        def SetActiveWindow(self, *args):
            calls.append(("active", args))

        def SetFocus(self, *args):
            calls.append(("focus", args))

    monkeypatch.setattr(app, "USER32", FakeUser32())
    monkeypatch.setattr(app, "window_is_minimized_native", lambda hwnd: False)

    app.activate_window_handle_native(123)

    assert not any(kind == "restore" for kind, _args in calls)
    assert {kind for kind, _args in calls} == {"top", "foreground", "active", "focus"}


@pytest.mark.skipif(not app.HAS_QT, reason="PySide6 is not installed")
def test_qt_root_post_runs_on_application_thread():
    qt_app = app.QtWidgets.QApplication.instance() or app.QtWidgets.QApplication([])
    root = app.QtRootAdapter(qt_app)
    calls = []

    root.post(lambda: calls.append("called"))
    qt_app.processEvents()

    assert calls == ["called"]
    root._destroyed = True


def test_parse_custom_hotkey_shortcuts():
    assert app.parse_hotkey_shortcut("Ctrl+Alt+B") == (
        app.MOD_CONTROL | app.MOD_ALT | app.MOD_NOREPEAT,
        ord("B"),
    )
    assert app.parse_hotkey_shortcut("ctrl+shift+F12") == (
        app.MOD_CONTROL | app.MOD_SHIFT | app.MOD_NOREPEAT,
        0x7B,
    )
    assert app.parse_hotkey_shortcut("F13") == (app.MOD_NOREPEAT, 0x7C)
    assert app.parse_hotkey_shortcut("F17") == (app.MOD_NOREPEAT, 0x80)
    assert app.parse_hotkey_shortcut("F24") == (app.MOD_NOREPEAT, 0x87)
    assert app.parse_hotkey_shortcut("F25") is None
    assert app.parse_hotkey_shortcut("alt+space") == (app.MOD_ALT | app.MOD_NOREPEAT, app.VK_SPACE)
    assert app.parse_hotkey_shortcut("Ctrl+Shift+]") == (
        app.MOD_CONTROL | app.MOD_SHIFT | app.MOD_NOREPEAT,
        0xDD,
    )
    assert app.parse_hotkey_shortcut("ctrl+unknown") is None


def test_load_premiere_shortcut_conflicts(tmp_path, monkeypatch):
    kys_dir = tmp_path / "Documents" / "Adobe" / "Premiere Pro" / "26.0" / "Profile-Test" / "Win"
    kys_dir.mkdir(parents=True)
    (kys_dir / "Custom.kys").write_text("""
        <shortcuts><item><commandname>cmd.test</commandname><virtualkey>221</virtualkey>
        <modifier.ctrl>true</modifier.ctrl><modifier.alt>false</modifier.alt><modifier.shift>true</modifier.shift>
        </item></shortcuts>
    """, encoding="utf-8")
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    conflicts = app.load_premiere_shortcut_conflicts()

    assert conflicts[app.parse_hotkey_shortcut("Ctrl+Shift+]")] == ("cmd.test",)


def test_load_custom_hotkeys_from_settings(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({
        "hotkeys": [
            {"name": "Nest", "shortcut": "ctrl+alt+n", "action": {"type": "nest"}},
            {"name": "Disabled", "shortcut": "ctrl+alt+x", "enabled": False, "action": {"type": "nest"}},
            {"name": "Broken", "shortcut": "nope", "action": {"type": "nest"}},
        ]
    }), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    specs = app.load_custom_hotkey_specs()

    assert len(specs) == 1
    assert specs[0].name == "Nest"
    assert specs[0].callback_name == "custom_action"
    assert specs[0].action == {"type": "nest"}
    assert app.hotkey_spec_to_pynput(specs[0]) == "<ctrl>+<alt>+n"


def test_hotkey_listener_reload_rebuilds_specs(monkeypatch):
    listener = app.HotkeyListener(FakePalette(), FakeDebug())
    replacement = app.HotkeySpec(
        id=100,
        name="Stream Deck F17",
        modifiers=app.MOD_NOREPEAT,
        vk=0x80,
        requires_premiere_focus=True,
        callback_name="custom_action",
        action={"type": "nest"},
    )
    calls = []
    monkeypatch.setattr(listener, "stop", lambda: calls.append("stop"))
    monkeypatch.setattr(listener, "start", lambda: calls.append("start"))
    monkeypatch.setattr(listener, "_build_specs", lambda: [replacement])

    failures = listener.reload()

    assert calls == ["stop", "start"]
    assert listener._specs == [replacement]
    assert listener._specs_by_id == {100: replacement}
    assert failures == ()


def test_save_custom_hotkeys_preserves_other_settings(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt", "nest": {"mode": "auto"}}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    entries = [{"name": "Nest", "shortcut": "Ctrl+Alt+N", "action": {"type": "nest"}}]
    app.save_custom_hotkey_entries(entries)

    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "pt"
    assert saved["nest"] == {"mode": "auto"}
    assert saved["hotkeys"] == entries


def test_save_app_preferences_preserves_other_settings(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt", "hotkeys": [{"name": "Test"}]}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    app.save_app_preferences(animations=False)

    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "pt"
    assert saved["hotkeys"] == [{"name": "Test"}]
    assert app.load_app_preferences() == {"animations": False}


def test_execution_adapter_is_used_for_effect_commands(monkeypatch):
    calls = []

    class Adapter:
        def execute(self, effect):
            calls.append(effect)
            return 123.0

    palette = type("Palette", (), {"execution_adapter": Adapter()})()
    effect = {"name": "Gaussian Blur", "type": "video"}

    timestamp = app.execute_effect_through_adapter(palette, effect)

    assert timestamp == 123.0
    assert calls == [effect]


def test_collect_diagnostics_reports_actionable_failures(tmp_path, monkeypatch):
    snapshot = type("Snapshot", (), {
        "source": "fallback", "count": 5, "load_issues": ("invalid catalog",),
    })()
    listener = type("Listener", (), {"_registered_hotkey_ids": {1}, "_specs": (1, 2)})()
    adapter = type("Adapter", (), {"diagnostics": lambda self: {
        "backend": "cep", "bridge_exists": False,
    }})()
    palette = type("Palette", (), {
        "loader": type("Loader", (), {"snapshot": snapshot})(),
        "hotkey_listener": listener,
        "execution_adapter": adapter,
    })()
    monkeypatch.setattr(app, "premiere_is_running", lambda: False)
    monkeypatch.setattr(app, "find_premiere_command_shortcut", lambda _command: (None, None))
    monkeypatch.setattr(app, "BRIDGE_FILE", tmp_path / "missing_cmd.json")

    diagnostics = {item["key"]: item for item in app.collect_diagnostics(palette)}

    assert diagnostics["premiere"]["action"] == "start_premiere"
    assert diagnostics["catalog"]["healthy"] is False
    assert diagnostics["catalog"]["action"] == "refresh_catalog"
    assert diagnostics["cep_bridge"]["healthy"] is False
    assert diagnostics["shortcut_profile"]["action"] == "open_shortcut_folder"
    assert diagnostics["global_shortcuts"]["details"] == "1/2 registered"
    assert diagnostics["executor"]["healthy"] is False


def test_alias_settings_preserve_other_preferences(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt", "hotkeys": [{"name": "Test"}]}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    app.save_alias_entries([{"alias": "blur", "target": "Gaussian Blur"}])

    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "pt"
    assert saved["hotkeys"] == [{"name": "Test"}]
    assert app.load_alias_entries() == [{"alias": "blur", "target": "Gaussian Blur"}]


def test_alias_resolution_supports_chains_and_normalization():
    entries = [
        {"alias": "desfoque rápido", "target": "blur"},
        {"alias": "BLUR", "target": "Gaussian Blur"},
    ]

    assert app.resolve_alias_query("Desfoque Rapido", entries) == "Gaussian Blur"
    assert app.resolve_alias_query("unmapped", entries) == "unmapped"


def test_alias_validation_rejects_duplicates_incomplete_rows_and_cycles():
    errors = app.validate_alias_entries([
        {"alias": "blur", "target": "shake"},
        {"alias": "BLUR", "target": "Gaussian Blur"},
        {"alias": "shake", "target": "blur"},
        {"alias": "missing", "target": ""},
    ])

    assert any("duplicate alias" in error for error in errors)
    assert any("cycle" in error for error in errors)
    assert any("required" in error for error in errors)


def test_alias_action_query_resolves_label_commands(monkeypatch):
    labels = ({"name": "Red", "type": "label_color", "labelIndex": 3},)
    monkeypatch.setattr(app, "load_alias_entries", lambda: [{"alias": "red", "target": "L Red"}])
    monkeypatch.setattr(app, "load_premiere_label_preferences", lambda: labels)
    loader = type("Loader", (), {"search": lambda self, query, limit=1: None})()

    items = app.resolve_action_query_items(loader, "red", limit=1)

    assert items == labels


def test_alias_target_catalog_excludes_volatile_project_items(monkeypatch):
    monkeypatch.setattr(app, "load_premiere_label_preferences", lambda: ())
    snapshot = type("Snapshot", (), {"all_items": (
        {"name": "Gaussian Blur", "type": "video", "category": "Video"},
        {"name": "Scene 01", "type": "project_item", "category": "Project"},
    )})()
    loader = type("Loader", (), {"snapshot": snapshot})()

    catalog = app.build_alias_target_catalog(loader)

    assert any(item["query"] == "Gaussian Blur" for item in catalog)
    assert next(item for item in catalog if item["query"] == "Gaussian Blur")["kind"] == "video_effects"
    assert any(item["query"] == "Nest" for item in catalog)
    assert next(item for item in catalog if item["query"] == "Nest")["kind"] == "actions"
    assert not any(item["query"] == "Scene 01" for item in catalog)


def test_recent_actions_store_stable_actions_and_deduplicate(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt"}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)

    app.record_successful_action({"name": "Gaussian Blur", "type": "video"}, confirmed_by="cep")
    app.record_successful_action({"name": "Crop", "type": "video"}, confirmed_by="cep")
    app.record_successful_action({"name": "Gaussian Blur", "type": "video"}, confirmed_by="cep")

    recent = app.load_recent_actions()
    assert [entry["name"] for entry in recent] == ["Gaussian Blur", "Crop"]
    assert recent[0]["action"] == {"type": "apply_search", "query": "Gaussian Blur"}
    assert "search" not in recent[0]
    assert app.last_successful_action() == {"type": "apply_search", "query": "Gaussian Blur"}


def test_recent_actions_exclude_raw_searches_and_project_items(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "SETTINGS_FILE", tmp_path / "settings.json")

    assert app.record_successful_action({"name": "Scene 01", "type": "project_item"}, confirmed_by="cep") is None
    assert app.load_recent_actions() == []


def test_repeat_last_action_uses_saved_product_action(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "SETTINGS_FILE", tmp_path / "settings.json")
    app.record_successful_action({"name": "Gaussian Blur", "type": "video"}, confirmed_by="cep")
    calls = []
    palette = type("Palette", (), {
        "execution_adapter": type("Adapter", (), {"execute": lambda self, effect: calls.append(effect) or 42.0})(),
        "loader": type("Loader", (), {"search": lambda self, query, limit=1: type("Result", (), {"items": ({"name": query, "type": "video"},)})()})(),
    })()

    assert app.execute_configured_hotkey_action(palette, {"type": "repeat_last_action"}) is True
    assert calls == [{"name": "Gaussian Blur", "type": "video"}]


def test_recent_action_items_are_ready_for_empty_palette(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "SETTINGS_FILE", tmp_path / "settings.json")
    app.record_successful_action({"name": "Gaussian Blur", "type": "video"}, confirmed_by="cep")

    items = app.build_recent_action_items()

    assert items[0]["name"] == "Gaussian Blur"
    assert items[0]["action"] == "execute_recent"
    assert items[0]["productAction"] == {"type": "apply_search", "query": "Gaussian Blur"}


def test_host_effect_application_verifies_component_after_qe_exception():
    host_source = (app.APP_DIR / "scripts" / "host.jsx").read_text(encoding="utf-8")

    assert "var addError = null;" in host_source
    assert "afterComponents.length > beforeComponents.length" in host_source
    assert "if (confirmed)" in host_source


def test_recent_label_preserves_premiere_window_while_palette_has_focus(monkeypatch):
    calls = []
    palette = type("Palette", (), {
        "_previous_foreground_hwnd": 1234,
        "_execute_label_action": lambda self, effect: calls.append(effect) or True,
    })()
    monkeypatch.setattr(app, "foreground_window_handle_native", lambda: 9999)
    monkeypatch.setattr(app, "premiere_is_focused", lambda: False)
    monkeypatch.setattr(app, "load_premiere_label_preferences", lambda: tuple(
        {"name": f"Label {index}", "type": "label_color", "labelIndex": index}
        for index in range(app.LABEL_COLOR_COUNT)
    ))

    executed = app.execute_configured_hotkey_action(palette, {"type": "label", "labelIndex": 3})

    assert executed is True
    assert palette._previous_foreground_hwnd == 1234
    assert calls[0]["labelIndex"] == 3


def test_infinite_duration_items_span_a_single_selected_clip():
    host_source = (app.APP_DIR / "scripts" / "host.jsx").read_text(encoding="utf-8")

    assert "count < 1" in host_source
    assert "count < 2" not in host_source


def test_native_nest_renames_timeline_instances_by_project_item():
    host_source = (app.APP_DIR / "scripts" / "host.jsx").read_text(encoding="utf-8")

    assert "function _renameNestedSequenceInstances" in host_source
    assert "clip.name = finalName" in host_source
    assert 'instances=" + renamedInstances' in host_source


def test_native_nest_unique_name_excludes_target_by_stable_ids():
    host_source = (app.APP_DIR / "scripts" / "host.jsx").read_text(encoding="utf-8")

    assert "targetSequenceId" in host_source
    assert "targetProjectNodeId" in host_source
    assert "sequenceId === targetSequenceId" in host_source
    assert "projectNodeId === targetProjectNodeId" in host_source


def test_macro_settings_preserve_other_preferences(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"language": "pt", "aliases": [{"alias": "blur", "target": "Gaussian Blur"}]}), encoding="utf-8")
    monkeypatch.setattr(app, "SETTINGS_FILE", settings_file)
    macros = [{"name": "Finish", "steps": [
        {"type": "apply_search", "query": "Gaussian Blur"},
        {"type": "apply_search", "query": "L Blue"},
    ]}]

    app.save_macro_entries(macros)

    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "pt"
    assert saved["aliases"] == [{"alias": "blur", "target": "Gaussian Blur"}]
    assert app.load_macro_entries() == macros
    assert app.find_macro("finish") == macros[0]


def test_macro_validation_rejects_empty_duplicate_and_unsupported_actions():
    errors = app.validate_macro_entries([
        {"name": "Look", "steps": []},
        {"name": "LOOK", "steps": [{"type": "nest"}]},
    ])

    assert any("at least one" in error for error in errors)
    assert any("duplicate" in error for error in errors)
    assert any("unsupported" in error for error in errors)


def test_macro_runner_waits_for_cep_done_before_next_step(monkeypatch):
    callbacks = []
    statuses = iter(("processing", "done", "done"))
    executed = []

    class Root:
        def after(self, _delay, callback):
            callbacks.append(callback)

    palette = type("Palette", (), {
        "root": Root(), "_macro_runner": None,
        "loader": type("Loader", (), {"search": lambda self, query, limit=1: type("Result", (), {"items": ({"name": query, "type": "video"},)})()})(),
        "execution_adapter": type("Adapter", (), {"execute": lambda self, effect: executed.append(effect["name"]) or float(len(executed))})(),
    })()
    monkeypatch.setattr(app, "read_bridge_status", lambda _timestamp: next(statuses))
    monkeypatch.setattr(app, "record_successful_action", lambda *_args, **_kwargs: None)
    runner = app.MacroRunner(palette, {"name": "Look", "steps": [
        {"type": "apply_search", "query": "Gaussian Blur"},
        {"type": "apply_search", "query": "Crop"},
    ]})

    assert runner.start() is True
    while callbacks:
        callbacks.pop(0)()

    assert executed == ["Gaussian Blur", "Crop"]
    assert palette._macro_runner is None


def test_completed_macro_becomes_one_repeatable_recent_action(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "SETTINGS_FILE", tmp_path / "settings.json")
    entry = app.record_successful_action({
        "name": "Finish look", "type": "macro_action", "macroName": "Finish look",
    }, confirmed_by="macro")

    assert entry["action"] == {"type": "run_macro", "name": "Finish look"}
    assert app.last_successful_action() == {"type": "run_macro", "name": "Finish look"}
