# FX.palette Architecture and UXP Migration

## Runtime boundaries

The product is split into three conceptual layers:

1. **Product layer** — search, labels, Nest intent, custom shortcuts, future aliases, recent actions and macros.
2. **Execution adapter** — translates one product action into a host request. The current adapter is `PremiereExecutionAdapter` with the `cep` backend.
3. **Host integration** — currently `bridge.js` + `host.jsx`; a future UXP adapter will use the Premiere UXP DOM without changing product actions.

New user-facing features should produce serializable action dictionaries and execute them through `execute_effect_through_adapter()`. They should not write directly to the CEP bridge.

## Migration phases

### Phase 1 — shared product model

- Central settings and diagnostics.
- Stable action schema for shortcuts, aliases, recent actions and macros.
- Automatic Nest routing; Premiere/API selection stays behind the execution boundary rather than becoming a user preference.
- No new feature should depend directly on ExtendScript.

### Phase 2 — UXP proof of concept

- Create a Premiere UXP plugin targeting Premiere 25.6 or newer.
- Validate catalog refresh, selection, effect/preset application, Labels and Nest.
- Record missing API capabilities and required fallbacks.

### Phase 3 — hybrid release

- Prefer UXP on supported Premiere versions.
- Retain CEP temporarily for older versions or operations without UXP parity.
- Keep the Python companion for the floating palette, global shortcuts, Stream Deck, installer/update and Windows integration.

### Phase 4 — CEP retirement

- Remove CEP only after the UXP adapter passes feature-parity tests.
- Package the Premiere component as `.ccx` while preserving user settings in the companion app.

## UI rework constraint

The large UI rework should begin after the UXP proof of concept determines which surfaces live in the Windows companion and which belong in a Premiere panel. Small native-Windows refinements can continue independently.

Official references:

- https://developer.adobe.com/premiere-pro/uxp/
- https://developer.adobe.com/premiere-pro/uxp/changelog/
- https://developer.adobe.com/premiere-pro/uxp/plugins/distribution/overview/
