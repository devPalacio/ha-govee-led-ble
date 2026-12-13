# Models

What a model is made of, and the evidence each part needs. Paths are relative to `custom_components/ha_govee_led_ble/`. The [architecture](rebuild/architecture.md) owns the
design; this page owns the files. Examples: `models/h617a/` (one rule), `models/h618a/` (a labelled
deviation), `models/h6199/` (protocol-ID rules, video and its own writers on protocol 1/1).

## A model's files

A model adds data only. Its files and discovery entries are listed below. The registry finds `models/<sku>/`
and `make protocol` finds its `.ksy`; no test or build list is edited.

| File | What it holds |
|---|---|
| `models/<sku>/__init__.py` | `MODEL`: typed data, no logic. Everything it may say is in `models/vocab.py`. |
| `models/<sku>/<sku>.ksy` | Every frame the lamp takes and sends, built from `protocol/blocks/`. |
| `models/<sku>/scenes.json` | Its scene catalogue, or none: `Scenes.catalogue` may name a model it shares one with. |
| `manifest.json` | Its Bluetooth name matchers. The discovery test in [`tests/models/test_models.py`](../tests/models/test_models.py) prints the exact lines. |
| `README.md` | Its row in the device table, added by hand when the model ships. |

Where the reference selects scenes by operation, declare `Scenes.operations` instead of `scene_formats`.
Plain and palette scenes use operations 0 and 1 regardless of command version; layered scenes use 2 for version zero
and 3 otherwise. Graffiti and native scenes use 4 and 5 respectively.

**Producing `scenes.json`.** Never copy it from `master`. Fetch the model's own catalogue, one SKU per run, after `make protocol`:

```sh
uv run --no-sync python -m tools.scene_catalogue --sku H6076
```

This is the only network call the tool makes (the vendor's per-SKU catalogue download). It writes `models/<sku>/scenes.json` and
keeps the raw response in `.build/scene_responses/<SKU>.json`, which git ignores. `--replay` rebuilds the file from that saved
response without the network, so audits can rerun it. The tool refuses a non-200 response, duplicate scene identities, scene types
the loader lacks and speed metadata that does not fit the scene body. Obtain approval before the first live run
unless the operator has already approved it for that SKU. Review the diff. A catalogue proves scene identity only,
not transport, activation or readback.

A refresh over an existing file keeps its hand-set `shared_identity` and `music_code` while the entry's downloaded content is
unchanged. Where a held entry's content changed upstream, or the download drops scenes the file has, the tool writes nothing and says
which entries, until a reviewer passes `--allow-override-loss` or `--allow-removals`. A missing, invalid, empty or unreachable
response also writes nothing and leaves the saved response alone. The weekly
[scene catalogue workflow](../.github/workflows/scene-catalogues.yml) runs `scripts/refresh-scene-catalogues.sh`: one request per
committed `scenes.json`. It opens one pull request only when every SKU refreshed; if any failed, it proposes nothing and fails the run.

There is no Studio file: its screens follow from the mapping ([architecture §5.1](rebuild/architecture.md#51-what-studio-knows-about-a-lamp)).

A change outside the listed model files and entries is a **shared change**. This describes where it belongs,
not how many models use it or whether it needs approval. The [layer guide](rebuild/architecture.md#2-layers) identifies the layer.
Make it generic and name it for what it does, never for a model. No SKU appears in `protocol/`, `runtime/`,
`effects/`, `studio/`, the HA layer or the panel. Shared changes a model commonly needs land as their own small
commits, each with its test, without approval: Kaitai blocks (`protocol/blocks/`), writers (`protocol/writers/`),
converters (`protocol/converters.py`), `models/` presets, translations (`strings.json`, `translations/en.json`) and
`services.yaml` entries for existing entity kinds and services, `tests/fake_lamp.py` support, and a
[known problem](rebuild/known-problems.md) for each deviation.

**Changes that need approval.** Stop and confirm before adding a `Model` field, a `Control` or `Register` entry, an
intent kind, an effect kind, a Studio editor or panel screen, an entity platform or service, a geometry source or
an identity input. Approval is also required for new behaviour in `runtime/`, `effects/`, `studio/`, `frontend/`
or integration-root Python, and for changes to framing (`protocol/frame.py`), multi-frame transport
(`protocol/transport.py`), connection, identity or confirmation handling. See the
[migration baseline rules](migration.md#moving-a-model-over-from-master) for `UNGRADED` approval.

**Start with a declaration.** [H617A](../custom_components/ha_govee_led_ble/models/h617a) illustrates the normal
shape: a model schema, a typed declaration selecting building blocks, and its scene catalogue. It is an example of
composition, not evidence that another model behaves like it. A different value, gate or combination expressible
in the declaration is model data, not a reason to change a building block.

**Map to existing vocabulary first.** Before changing a shared block or asking for approval, map the feature to existing vocabulary
by what it means. Different names, opcodes, selectors or encodings alone do not make a new setting: use an
evidence-backed dialect of an existing setting or geometry source (its own writer, query or schema). Ask before adding
user-visible behaviour, changing a control's supported options, entity kind or confirmation, or making another change
listed above. Never invent options the reference lacks to fit an existing control.

For a proposed gap, explain the mismatch in the existing findings: what the reference requires, what the closest
block expresses, and where the two differ. If the block already fits, use it; if it was hard to find, improve
the pointer rather than duplicating it. If ordinary variation needs another conditional, first consider whether
composing simpler blocks removes that branch. A shared implementation does not replace evidence for each model.

## Reference code that counts

**Start with the reference, not a guess.** Trace what it reads, writes and accepts as confirmation.
When evidence disagrees, prefer observed behaviour on a real lamp, then reachable code in the reference, then our
code and tests. A passing test proves what we send or read, not what a lamp does. Compare the bytes before calling
anything a match; without evidence, report `unchecked`. State how and why any deliberate change from the reference
helps users.

Only code the reference reaches for the lamp is evidence. A check in a family helper does not show that the
reference calls it for this model. For every check a model cites:

1. **Find what the lamp reaches.** Start from how the reference picks the lamp's entry from its product type or SKU,
   and note every condition that sends a lamp elsewhere (firmware, hardware or protocol ID); each is a check of its own.
2. **Follow the calls** from that entry, and from the other entry points that act on the lamp (connect and
   background reads, groups and automations, multi-lamp control), down to the check.
3. **Prove the check decides.** It counts only if a call chain reaches it for this product type, and no earlier check
   answers first. Otherwise it is *unreachable for this product type*; say so, never "older".
4. **Check the grouping of conditions.** In a chained conditional expression, verify which values each branch returns
   and which checks apply to it.

The operator's private guidance says where to start in the reference and how to find an entry; it is never a limit,
and you extend it with what you learn. It stays outside the repository.

## Evidence for each part

- **Protocol IDs:** every one the reference lists for the model's product type.
- **Rules:** one per reachable check that changes what the lamp takes. A rule sets only the **facets** that check
  decides: a whole setting, a field (`setting.field`), a mapping entry, or a set member such as
  `capabilities.segment_brightness`. Derive values that follow from another setting. `mirrors`
  names the check concisely without repeating the `When(...)` thresholds. Where we follow a real lamp against the
  reference, the text includes "Deviation:" with the evidence, and `known-problems.md` lists it.
- **Capabilities:** granted only by evidence, listed explicitly. One that some lamps lack is withheld by the rule of
  the check that decides it.
- **Connect reads:** `StandardStatus.connect` lists what a new connection reads once. Use the reference's add and
  control-page reads that supply identity or state, in [our standard order](rebuild/architecture.md#31-identity-and-rules):
  `VERSION_READS`, any extra identity reads (such as `WIFI_VERSION_READS` or `Read.PHYSICAL_IC_COUNT`), then
  `STATE_READS` and `SEGMENT_READS`. Use `optional=True` only where the reference goes on without a reply, as for
  Wi-Fi versions. A required identity read whose opcode must answer but whose value can be empty declares a finite,
  positive `reply_interval` in seconds. It repeats on the same connection at that interval; an empty payload version
  preserves the last known identity. Use `standard_status::payload_version_body` only for versions read from the entire reply payload.
  A model on `STANDARD_READS` needs no declaration. Controls in `Model.setting_reads` are read
  automatically after `connect`; do not list them there. Trace the reachable add and control-page paths, and label
  each read BLE or Wi-Fi; do not infer Wi-Fi reads from a generic provisioning flow. Do not query unused values,
  such as a Wi-Fi MAC, serial numbers, schedules, timers or Wi-Fi versions no rule checks.
- **Combined reads:** a lamp whose reference asks for several values in one request names what that reply carries
  in `StandardStatus.bulk` (settings, part flags, segment pages). Its mode read asks for them together.
  By default a combined read requires mode, all declared segment colours, and any gradual value declared in `bulk`;
  other records are optional. `bulk_partial=True` accepts a well-framed reply with missing records and leaves those
  fields unchanged. Confirmation still requires fresh matching values. Each identity declares its own set, as the
  reference asks it.
- **Kept up to date:** `StandardStatus.polled`, what a held connection asks again and on which clock, and `reread_on`,
  the events after which the connect reads are made again. Both are `STANDARD_POLLED` and today's events unless the
  evidence says otherwise; they are separate from the connect reads, and a value may be in either or both.
- **Confirmation:** `STANDARD_CONFIRM` unless the lamp differs. Prefer a read the lamp answers; `ACK` only for
  write-only values or where a read costs too much (one comment says why). Segment colour temperature is confirmed
  by segment pages, except when a paired mode reply carries each section's colour and Kelvin. Where
  `StandardStatus.kelvin_bars` names two groups of sections, read the mode first:
  its nonzero per-bar Kelvin values override those sections' rendered page colours, as the reference does.
- **DreamView:** set `DreamView.module_addressed=True` only for lamps that address the existing settings through
  module `60`. Use `dreamview_module::command`, `::query` and `::reply` in the corresponding model schema branches.
  The switch query includes group `01`; it does not switch the group on. A write acknowledgement matches its
  selector, not a member or transaction, so late acknowledgements for the same selector are indistinguishable.
  An unanswered write that requires acknowledgement retires its subscription before a retry.
  With no evidenced group capacity or member roster, set `max_members=None`: only group settings and brightness
  position zero are writable. Each requires a matching acknowledgement and fresh readback; connection status bytes
  are not evidence of a member's identity or presence. Direct-command lamps keep their existing schema and dialect.
- **Blank-screen timers:** select `Video.blank_screen_timer_choices` only where the reachable editor offers those
  delays. This limits explicit profile authoring, not observed values or restoration.
- **White balance calibration:** `Model.calibrate_white_balance` exposes a one-shot configuration button.
  A write acknowledgement is not completion; only the separate completion report finishes the request.
  With no completion after 30 seconds, the result remains unknown and the action is not replayed.
  Gate `Control.WHITE_BALANCE_CALIBRATED` separately for lamps that can report their calibration status.
  An unanswered first diagnostic read is unknown, not a negative result.
- **HDR contrast:** `VideoSetting.HDR_CONTRAST` admits four active positions (1–4) on `a9/11`.
  Profiles leave it unchanged unless selected. Disabled or out-of-range reports cannot confirm a write or supply a restorable position.
- **Black-border removal:** declare `VideoSetting.BLACK_BORDER` in `Video.registers` only where the reference
  exposes it, with any Wi-Fi-firmware gate as a separate rule. It uses the shared `a9/0b` boolean setting,
  independent of blank-screen detection. Studio profiles leave it unchanged when omitted; explicit choices
  require fresh matching readback. Live restores a known reported value, never an assumed off default.
- **White-balance positions:** `Video.white_balance` keeps a real gain table or declares `WhiteBalanceScale.DIRECT_POSITION`
  for the direct 1–100 scale. Bounds, the write/query selector and status interpretation follow that shape.
  Direct positions use `a9/06`, require fresh matching readback and have no assumed initial position or endpoint labels.
  Direct writes require matching post-write query evidence, not queued or unsolicited replies.
  Omitted profile and restore values remain unchanged; Live changes a direct position only when its original observed position is known and no request remains pending or unconfirmed,
  so Cancel restores that value rather than fabricated gains.
- **Relative brightness:** when `Video.preserve_edge_pair` is set, the four edge levels share `ae/01` with two other bytes.
  Read the pair before each write and confirm all six bytes with a new query. Never substitute cached values or zeros.
  An unanswered or incomplete pre-write read stops the command before that write or any later profile settings.
  Ordinary edge registers write directly and use acknowledgement rather than a confirmation query.
- **Picture/capture video:** `Video.layout` selects the finite picture-first six-byte selector, retaining the
  existing Movie/Game and full-screen choices.
  `PICTURE_CAPTURE` preserves raw reported capture values; `PICTURE_CAPTURE_NORMALISED` treats only 9 as All and
  everything else as Part, while keeping the raw value in diagnostics.
  `FOUR_STYLE` keeps Movie/Game (0/1) independent of the picture style: Solid (9), Vivid (8), Smooth (10) or Delicate (11).
  Its signed reported style is clamped to 8..11; partial edits preserve that style unless the profile supplies `capture_mode`.
  The reply's fixed byte remains uninterpreted; softness is not brightness.
  Partial changes require a fresh usable current mode, with a known picture, capture and softness in 1..100.
  A complete explicit selection may replace unknown settings; no default is written on connection or refresh.
  Every write needs fresh matching mode readback, not acknowledgement or remembered parameters.
  Studio Live preserves omitted fields until that read, even when the lamp has cached or saved settings.
  Template Save and Live Auto Save validate partial content without filling or storing omitted fields; resetting
  the template also preserves current physical settings.
  Selecting the named Movie/Game effect intentionally recalls its saved explicit choices.
  Omitted fields still come only from the fresh lamp reply; ordinary explicit requests and Studio Live do not
  inherit saved choices.
- **Paired static colour:** `mode_pair_colour` names a two-section identity whose mode reply carries one RGB and
  Kelvin record per section. Use `paired_colour::ambiguous_reply` when the same selector has a different layout on
  another identity. It preserves both interpretations; the resolved identity chooses one. Its segment writes use
  `segment_mask_pair` and the paired-colour writer. Confirm each declared segment RGB and segment colour temperature
  capability through `Read.COLOUR_MODE`, even when segment pages are not read. Paired mode colours and per-bar Kelvin
  currently require standalone mode replies, not bulk reads.
- **Whole-light colour replies:** when tags `02` and `0d` can both carry either colour layout, map both to
  a sized `whole_colour::ambiguous_reply` as `whole_static` and select `status.mode_colour_layout` by identity.
  This requires standalone `Read.COLOUR_MODE` and `mode_colour`. `FLAGGED` looks up the companion RGB only when
  the flag is 1; an unknown companion yields no colour. `SIGNED_KELVIN` uses its explicit signed value unless it is zero.
- **Upload acknowledgement:** migrated models wait for the final upload acknowledgement before sending the start
  command; a refused or unanswered upload is never started. A1 waits 120 ms before each upload frame and again
  before starting the item. The trailer waits for a 20-byte `a1 02` acknowledgement with status `00` for success.
- **Writers and queries:** where a command or standalone read has more than one frame layout, pick its writer in
  `commands.writers` (`Writers`) or its query in `status.queries` (`Queries`). Both default to standard layouts.
  A rule changes the individual writer or query, not a bundled set of commands. Combined reads use `status.bulk`;
  uploaded effects name their transfer and start in `EffectRoute`. Trace effect entry points separately: a normal
  editor apply and shared or guide content may use different wire forms. Record which entry point selects each form,
  and model only paths the integration supports.
  `PLAIN_MUSIC` uses selector `01`, with RGB only for Spectrum and Rolling and no fixed-colour flag.
  `MASKED_MUSIC` uses selector `11`, with a style byte only for mode `17`, then a fixed-colour flag and optional RGB.
  Neither writer establishes a corresponding receive selector; the model's reply schema follows its separate evidence.
- **Native families:** a lamp with its own effect bodies names each family in `native_families`: body format,
  transfer and upload subtype, as the reference routes it. Its own scenes need only that. Content authored for a
  family is offered only where the family's body format is also in `effects`, with its start; Studio's categories for
  it come from the templates whose family the identity runs, never granted wholesale.
  For `EffectKind.SIZED_PALETTE`, the family instead lists its named `SizedPaletteVariant` options and minimum palette
  sizes. Studio derives speed and conditional direction from the sized format; the lamp's schema still admits the
  upload and its selector independently.
- **Schema:** `write` admits the commands and `Read` queries the model may send (as `guard()` enforces it); standalone
  `0xaa` `status_reply` reuses `standard_status::domain` and `standard_status::colour_mode_body` for the domains the
  model reads, and `notify` documents the lamp's unsolicited `lamp_reports` and combined `bulk_status` records (leaving
  non-goal records inside bulk streams opaque). `doc:` describes wire framing, never model rules. Unknown bytes stay
  opaque (`unknown_*`), with no invented validation. Never edit `protocol/generated/`.
- **Controls and registers:** a configuration or diagnostic control is declared in `Model.controls` from the closed
  `Control` vocabulary. `Model.control_spec` resolves each control's register or read, options and defaults from
  `CONTROL_SPECS`; register write limits derive from those same resolved specs. `CAMERA_CONTROLS` is shorthand
  for a camera lamp's four controls. A control's read follows `status.bulk` or
  `Queries` like any other value, and `tests/models/check.py` enforces what each control requires of the model.
  Every member of `Model.controls` requires direct evidence from a reachable screen or device-settings page for
  that product type in the reference. Match a reference setting to a `Control` as
  [map to existing vocabulary first](#a-models-files) says.
- **Parts:** only lamps built from physically separate lights the reference switches one by one. Each `Part` key is
  the entity's existing translation key; its segments are the lamp's numbers.
  A combined part writer uses `Part.enable` as a bit position and requires a standalone `Read.PARTS`: each write reads
  all part flags under the device lock, refuses unknown masks and confirms every flag afterwards.
  `StandardStatus.part_dialect=PartDialect.INDEXED` uses `Part.enable` as an individual head index with
  `parts.indexed_enable`, not a bit position.  Its optional standalone `Read.PARTS` reads three independent flags
  through `aa 36`; silence leaves them unknown.  A successful `33 36` opcode acknowledgement confirms only the
  addressed request's current generation, without a fresh read or an observed-state update.
  Its `ee 30` packed report carries whole power and the three head flags independently.
  An unanswered write is not replayed and retires its subscription before another indexed write, because a late
  acknowledgement carries no head index.
  A relative swap writer exposes the `swap_light_bars` service; it is sent once, invalidates the remembered appearance
  and refreshes it even when the acknowledgement is missing.
- **Geometry and recipes:** `Model.geometry` holds `Geometry(sections, lights, fit_layered, configured_strings)`, where
  `sections` is a fixed count or a `SectionLayout` resolved from the installed light count or configured strings times
  lights per string. `lights` is the nominal physical light count, and `fit_layered` fits authored layered uploads to
  the resolved light count. Light-dependent music modes and
  layered presets declare a closed `Recipe` (`Music(recipe=Recipe.RGBIC)`, `layered_recipe=Recipe.RGBIC`) rather than
  pre-building factory values; `resolve()` builds them for the resolved light count alongside any fixed `music.modes`.
  For the distinction between the ordinary recipe, normal templates and grouped seeds, see [Tracing preset ownership](#tracing-preset-ownership).
- **Music variations:** `Music.rgbic.scaled_piano` selects the count-dependent piano key and speed behaviour, and
  `scaled_day_and_night` selects its count, speed and speed limit. Add `positional_day_and_night` when the segment
  picker sets wire speed (clamped to the speed range), the speed picker enables fade only at one, and the gradient
  picker has no wire effect. The piece count stays at its installed-count default. `Music.mode_overrides` changes a selected mode's
  code, without adding modes or requiring a recipe or physical light count. Membership and ordering remain in
  `Music.modes`, so an independent rule can own the roster. Overrides must target the resolved fixed/generated roster,
  whose slugs and composed codes must be unique. Classic colour overrides remain limited to generated inline-colour
  modes; fixed modes accept code overrides only. Selectors declared in `Music.modes` also override recipe selectors,
  with an explicit `mode_overrides` code taking precedence and a colour-only override retaining the inferred code.
  A declaration duplicating a recipe mode must otherwise match it,
  and unchanged standard modes must be the shared `STANDARD_MUSIC_MODES` objects. `MusicMode.palette_range` gives a
  companion mode's editable colour limits;
  its preset, runtime, effects compiler and Studio all use them. A mode's slug names the effect independently of a
  selector that another model may use for a differently named effect.
- **Music colour targets:** `MusicMode.colour_targets` maps each evidenced single-light target to its selector mask.
  Declare it separately for each supported mode and identity, with a matching mask-capable music writer and schema.
  A missing target addresses the whole light; fixed colour is required for a selected target.
- **Palette multi admission:** `PaletteFamily.supports_multi` defaults to fixed `True`; fixed `False` remains
  unsupported. Only `None` takes admission from `PaletteSpec.multi_families`, an optional set of existing family
  byte codes. A gated family requires a non-`None` set; an empty set or omitted code means `False`. Fixed `True`
  codes are permitted no-ops, while fixed `False`, absent or invalid codes are rejected. Family codes must be unique.
  Hardware can own `palette.families`, firmware can own `palette.multi_families`, and protocol can independently
  own the existing single and combined routes. `build()` resolves gated flags after all rules. Only an opted-in
  profile with no effective multi support loses an existing combined route; resolution never inserts a route,
  inherits a transfer or changes fixed profiles that retain the default `multi_families=None`.
  Resolved families retain their original gated policy through dataclass copies and repeated identity builds;
  equally displayed fixed and gated families remain distinct because their future admission differs.
  Targeted edits are independent requests, not an automatic multi-colour transaction.
- **Shared pieces come from `vocab`** (`STANDARD_CONFIRM`, `STANDARD_MUSIC_MODES`, `MUSIC_PALETTE`); never copy them.
  Keep a model-specific spec or preset in `models/<sku>/__init__.py` (using `vocab` constructors) until a second model
  uses it unchanged.  H66A0's grouped presets and editor rules may live together in a sibling module under
  `models/h66a0/`: both online preview and offline save need the same rules, but they serve one model contract.
  A second caller is not necessarily a second model.  If another model needs the same pattern but a different
  menu or editor, reuse the pattern rather than importing H66A0's catalogue.

## Tracing preset ownership

1. Start with the vocabulary and the route.  For a layered preset, find where the model selects its recipe,
   how its light count reaches the builder, and which route uploads and starts the result.
2. Find the nearest implementation.  The ordinary RGBIC layered recipe is one reusable menu: a model explicitly
   selects it and it resolves at that model's light count.  Reuse it when the whole contract matches.
3. Follow consumers and tests before sharing a smaller piece.  Trace a fresh Studio draft through offline
   create/update, then follow an expanded saved record through reopen and apply.  Check model byte records
   for what the lamp receives; the Studio contract tests show what can be saved without a lamp.
4. Compare what can vary independently.  H6117's ordered normal templates (IDs 20–32) use a normal scene start;
   offering the menu for an identity does not itself grant BLE upload.  H66A0's grouped seeds (17–25) instead
   select editor families, colour targets, bounds and defaults.  Fresh grouped input expands at the draft's
   geometry; reopening expanded layers does not reconstruct grouped controls.  Applying still requires the
   target's grant and compatible geometry.  Share identical pattern construction, not either menu's choices.

## Layout of `__init__.py`

Write `MODEL = Model(...)` directly: its keyword arguments (`geometry=Geometry(sections=15, lights=30, fit_layered=True)`,
`kelvin=KelvinRange(2000, 9000)`, `effects=STANDARD_EFFECTS`) already name each value, so single-use values are inlined
rather than bound to module constants.

Bind a private `_NAME` above `MODEL` only when the same value is referenced two or more times (for example `_SEGMENTS`
shared across `geometry`, `_PARTS` and rules, or `_COMMANDS`, `_STATUS` and rule conditions shared across
cases), ordered logically before `MODEL`:

1. Protocol IDs and shared rule conditions (`_PROTOCOL_IDS`, `_CHIP_3`).
2. Geometry, parts and shared capabilities (`_SEGMENTS`, `_PARTS`, `_CAPABILITIES`).
3. Shared command, status, music or route values (`_COMMANDS`, `_STATUS`, `_MUSIC_EARLY`, `_PALETTE_ROUTE`).
4. `MODEL`: `sku`, `protocol_ids`, `capabilities`, `geometry`, `commands`, `status`, then `music`, `scenes`, `effects`, `video`,
   `rules` and the rest. Effect Studio's categories follow from `effects`.

## Named fields, not byte strings

Every value sent to a lamp is a named setting; never a hex or byte string to decode, and a comment does not count as
naming it. Colours are named (`RED`, `MUSIC_PALETTE`). A music preset gives its palette and its settings by the names
the music body's schema uses:

```python
MusicMode("piano_keys", 0x34, MusicPreset(MUSIC_PALETTE, {"gradient": 0, "key_count": 15, "speed": 10, ...}))
```

`Music.body_format` selects the body and selector dialect for the resolved identity.
Set `MusicMode.counted_palette` when just that mode uses the counted-palette dialect.
Compact and counted-palette select parameters declare wire values in option order.
Counted-palette presets write their counted RGB palette followed by settings in declaration order;
RGB settings expand to three bytes.  The counted-palette selector carries only mode and sensitivity:
declare no inline colour modes, default colour mode or calm style.  For selector-only modes, omit the preset,
parameters and palette range.
Each editable counted setting must name a preset field and its default must encode the same byte or non-null RGB colour.

The schema owns the layout and writes the bytes. A field the schema lacks is a schema change first. A scene
catalogue (`scenes.json`) keeps the reference's own encoded scene bodies as data.

Native `0x58` uploads can carry layers or a single palette effect.
The single-effect bodies use either a direct variant with named parameters or a length-prefixed variant with conditional direction.
Sharing the upload subtype does not make these bodies interchangeable; the model's declaration must limit the reachable variants and editor values.

## Writing rules

- Only one rule sets a facet. Leave that facet at its default in `Model(...)`: omit a set member or mapping key,
  or use the declared field default. Where a field has no default, use one of the rule's outcomes as the starting
  value. Every case must be reached by some identity, and each facet must vary between cases. What rules may not
  change is in [identity and rules](rebuild/architecture.md#31-identity-and-rules).
- A rule mentions only what matters to it. Its `otherwise` is a real outcome, never a catch-all for unknown lamps.
- Names say what a thing is ("scene format 1", "segment read-back"), never a version label or a model.
- Tables of wire values are data. Comments only for a why the data cannot show.

## Done

The checks in [CONTRIBUTING](../CONTRIBUTING.md#development) pass, and `tests/models` (the checker and its byte records)
passes for the model. A `tests/models/check.py` failure is an evidence alarm (usually an unrouted screen or `master`
holdover); never relax `check.py` or `Model` invariants unless a real lamp or a reachable reference call chain proves a
lamp breaks them.
