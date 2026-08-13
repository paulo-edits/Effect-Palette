# FX.palette — Codex Handoff

Read this file completely before changing the project. It captures the state of the project on 2026-08-13.

## Product

FX.palette is a floating Windows palette for Adobe Premiere Pro. The main application is Python/PySide6; Premiere integration currently uses a headless CEP extension (`bridge.js` + `scripts/host.jsx`). The palette searches and applies video/audio effects, presets, transitions, project/template items, Labels and Nest operations.

The user explicitly asked **not to use Lazyweb** for this project.

## Repositories

- DEV remote: `https://github.com/paulo-edits/Effect-Palette_DEV.git`
- Public remote: `https://github.com/paulo-edits/Effect-Palette.git`
- Branch: `main`
- Latest pushed commit at handoff creation: `6fcd0dc Add Windows-native window effects and animations`

Both remotes were synchronized at that commit. Check `git status`, `git log -5 --oneline` and both remotes before starting.

## Important workspace migration

The original repository was accidentally used directly as the installed CEP directory:

`%APPDATA%\Adobe\CEP\extensions\EffectPalette`

The new canonical repository should live in a normal development directory. Do not develop directly inside the CEP installation directory again.

After cloning/moving to the safe folder, deploy the CEP portion with:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\deploy_cep_dev.ps1
```

The deploy script:

- refuses to run when source and destination are the same directory;
- requires Premiere to be closed;
- copies only `bridge.js`, `index.html`, `worker.html`, `CSXS`, `lib` and `scripts`;
- preserves `settings.json`, runtime data, logs and generated Premiere catalogs;
- seeds generic templates only when missing.

Run the Python palette from the safe repository during development. Its Premiere runtime data intentionally remains under the installed CEP directory because `EXT_DATA` points there.

## Current architecture

Read `ARCHITECTURE.md`. The intended layers are:

1. Product model: search, actions, shortcuts, future aliases/history/macros.
2. Execution adapter: `PremiereExecutionAdapter` and `execute_effect_through_adapter()`.
3. Host backend: CEP today; UXP later.

New product features should emit serializable action dictionaries and use the adapter. Do not add new direct CEP writes from product-level code.

## Completed functionality

- Qt is the default renderer; Tk remains as a legacy fallback.
- Single-instance process protection.
- Floating palette near the pointer with focus restoration.
- Windows 11 DWM rounded corners, dark border and compositor shadow.
- Animated open/close, result-area resizing, row appearance and selection feedback.
- Effect, preset, transition, project item and favorite search/application.
- Nest workflow with automatic routing between Premiere-native and API implementations.
- Nest naming and organization under `Nested Sequences`.
- Label workflow driven by the active Premiere `.kys` profile and current custom Label names/colors.
- Label aliases: `Label`, `/label`, `L`, `/l`, `/L`, etc.
- Select-current-Label-group action.
- Searchable keyboard-shortcut catalog; project items intentionally excluded.
- Shortcut actions for search/apply, Nest, Labels, Label group and prepared search.
- Letters, digits, punctuation, Space and F1–F24; F13–F24 recommended for Stream Deck.
- Premiere `.kys` conflict warning.
- Live hotkey reload after saving; no app restart required.
- Installer `0.3.0-beta`, PyInstaller + Inno Setup, under ignored `release/`.
- Installer configures PlayerDebugMode, safely adds missing Nest/Label `.kys` commands with backup, preserves settings and can start with Windows.
- Public and DEV repositories were previously kept synchronized.

## Uncommitted work at handoff creation

Inspect the actual worktree; at creation time these changes were not committed:

- `ARCHITECTURE.md` — CEP/UXP migration boundaries and phases.
- Central Qt settings window with General, Shortcuts and Diagnostics tabs.
- General settings: language, animations and Windows startup. Nest mode was deliberately removed from UI; routing is always automatic.
- Diagnostics for Premiere, catalog, CEP Bridge, `.kys`, global shortcuts and active executor.
- `PremiereExecutionAdapter` boundary wired into normal and shortcut actions.
- Bounded Python logs in `beta_report.py`.
- Reduced `worker.log` cap and suppression of routine 45-second success messages in `bridge.js`.
- Tests for preference preservation and execution adapter usage.
- This handoff and `scripts/deploy_cep_dev.ps1`.

Before moving to the new workspace, commit and push these changes to both remotes or transfer the dirty worktree safely.

## Logging diagnosis

At handoff inspection:

- `data/worker.log` was about 201 KB and mostly contained repetitive project/favorites/sequences refresh messages every 45 seconds.
- It already had a 256 KB startup trim; current uncommitted changes lower it to 128 KB, trim during runtime and silence successful routine refreshes.
- `%USERPROFILE%\Documents\FX.palette_Beta_Report\telemetry_events.jsonl` and `effect_palette_app.log` previously had no limit; current changes cap them at 512 KB and 256 KB respectively.
- `data/premiere_presets.json` was about 26 MB. It is not a log; it is the serialized catalog for roughly 1,833 presets. Do not delete it as part of log cleanup.

## Validation status

Common checks:

```powershell
python -m py_compile app.py beta_report.py tests/test_app.py
node --check bridge.js
git diff --check
```

`pytest` was not installed in the original environment. Equivalent manual tests were run for settings persistence, the adapter, settings/diagnostic UI, animation lifecycle and bounded log rotation.

The installer profile configurator was tested twice against a fake `.kys`: first run added 18 missing commands and one backup; second run added no duplicates and no new backup.

## Product decisions

- Do not expose Premiere/API Nest mode to ordinary users. Automatic routing is the product behavior.
- Keep ordinary global shortcuts even if an optional WebSocket integration is contributed later.
- WebSocket, if added by a contributor, must be optional, localhost-only, token-authenticated and must never execute arbitrary commands.
- Do not include volatile project items in the shortcut catalog.
- Preserve current UI direction for now; a larger rework should happen after the UXP proof of concept establishes which UI belongs in the Windows companion versus the Premiere panel.
- UXP is important: Adobe made it official for Premiere 25.6+ and announced CEP supersession. Do a staged migration, not a rewrite.

## Agreed roadmap

1. Finish central settings and actionable diagnostics.
2. Aliases shared by search, shortcuts and future macros.
3. Recent successful actions and “repeat last action”; do not record raw searches.
4. Visual macro editor using the same action catalog, delays and stop/continue-on-error behavior.
5. UXP proof of concept for catalog, selection, effects/presets, Labels and Nest.
6. Create a capability matrix: UXP vs CEP vs native shortcut fallback.
7. Hybrid period: UXP for modern Premiere, CEP compatibility only where needed.
8. Updater using GitHub releases, changelog, hash verification and the existing installer.
9. Larger UI rework after UXP surface ownership is understood.

## Immediate recommended next steps

1. Verify dirty changes and commit them in one coherent commit.
2. Push the same commit to `origin main` (DEV) and `public main`.
3. Clone DEV into the safe directory.
4. Open the new Codex project and ask it to read this file and `ARCHITECTURE.md` completely.
5. Run the deploy script from the safe clone with Premiere closed.
6. Confirm Premiere loads the CEP worker and the Python palette reads the installed `data/` catalogs.
7. Continue by finishing central diagnostics, then implement aliases.
