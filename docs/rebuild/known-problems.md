# Known problems

What is missing, where we deliberately differ from the reference, and what has not been tested on hardware.
Remove a defect or gap when it is fixed. Keep decisions and test limits until the evidence changes.

Migration from master is deferred and no model carries any of it: see [migration](../migration.md).

## Unbuilt features and known defects

- **Live cannot restore values the lamp does not report in a writable form.** A preview can leave changed white
  balance when the original gains have no writable position. Where scene speed or music settings are not
  reported, restarting the effect uses defaults rather than the unknown values. H6139's single-mode music reply
  does report writable sensitivity and colour; Live uses that observation, not saved defaults.
- **Ceiling point-group and multi-part authoring have no Studio screen.** H60A6 has its scenes in Studio and its
  native effects defined in Python, but no editor for point-group DIY or Paint.
- **H6020 custom music modes (`0x13` codes `56..79`) and matrix graffiti DIY authoring are not built.** H6020
  exposes power, brightness, static colour and Kelvin, six segments, gradual control and its 107 stock scenes.
  Custom `0x41` music bodies and matrix graffiti DIY need shared codecs for H6020, H6022 and H6079.
- **Scenes that share a selector are told apart only by what was asked.** On the early H6199 command set, uploaded
  scenes of one type share a start code. The light shows the scene it last asked for. After restart or a change
  made elsewhere, it shows the code but no effect name.
- **Whole-strip video brightness is not offered.** H6199 lamps without per-zone brightness accept one brightness
  value for the whole strip in Video mode.
- **The white-balance reply's reset gains are unused.** The reply carries the reset gains and the gains in use.
  Only the second is read, and no reset is offered.
- **No protocol ID query is implemented.** Identity uses advertisements only. There is no check for a query reply
  that disagrees with the advertisement.
- **Additional identity inputs and rule conditions are not built:** identity from the encryption handshake or
  format-2 protocol ID marker, Bluetooth-name rule conditions, user-configured values, protocol type or code
  ranges, same-family firmware and hardware, and tests for whether a value is known.
  `Model.protocol_id_names` already filters which names may supply an advertised protocol ID.
- **The encryption flag comes from advertisements and markers only.** The reference also sets it from the cloud
  and a server SKU list, and keeps it across restarts. We keep it only in memory, so a lamp that advertises no
  flag and declares no version 1 or 2 marker connects as plaintext until it advertises the flag again.
- **H7020 uses the bundled stock-scene bodies unchanged at either string count.** The earlier integration fitted
  some layered scenes to the installed geometry or refused them without a measured layout. The reference sends the
  prepared body unchanged; count-specific catalogue variants and scene sound options remain unverified.

## Deliberate deviations and scope decisions

- **H60A1 without a protocol ID has one qualified colour identity, write-only panel brightness, and no segment
  brightness.** Firmware 1.02.20 on hardware 1.04.03 gets fourteen sections, matching
  owner sessions; other version pairs without an ID keep power, brightness, scenes and palette effects only.
  Panel brightness is write-only (`ACK`), and per-segment brightness is withheld because owner sessions showed
  acknowledgement without visible dimming.
- **H60A6 without a protocol ID has one qualified colour identity.** Firmware 1.00.41 on hardware 1.04.03 gets
  thirteen sections, matching the owner-qualified identity. Other version pairs without an
  ID keep scenes, native effects, the panel/ring switches and power-on behaviour (the reference offers those to the
  product type), but no colour. This exact-pair qualification is a deliberate deviation from the protocol-ID checks, not a version range.
  With no colour to write back, effect off there is refused: it cannot leave a scene. What those lamps should really
  take is `unchecked`.
- **H618A format-1 scenes on protocol 3/1 hardware 3.x deviate from the reference's firmware threshold.** The reference
  checks firmware at least 1.06.00 and hardware at least 1.00.02 across chip families; a real H618A on protocol 3/1
  with hardware 3.08.01 and firmware 1.00.11 accepted and reported format-1 scenes (codes 2184 and 10005), so protocol
  3/1 on hardware 3.00.00 or later gets format 1 regardless of firmware number.
- **H6139 unlisted IDs use the newest listed controller.** Only a `GBK_` name supplies an advertised ID. For
  parsed type-39 pairs the reference opens the ordinary editor only for 10/1 and 10/2. For 1/1 and 10/0 it
  refuses to open it; rebuild instead applies its experimental 10/2 fallback. This is not hardware evidence.
  A null cached protocol bypasses the reference's pair comparison; this does not establish an editor dialect.
  Rebuild resolves an absent ID separately from an unlisted pair, using its no-ID rules.
- **DreamView uses existing groups.** Home Assistant can change settings, switch DreamView on or off, and connect
  or disconnect existing members. It cannot build, clear or delete a group: adding a member needs a command version
  only the cloud supplies. Remove member lamps from Home Assistant to avoid competing for their connections.
  H66A0 reports ten raw connection slots but not a member roster or effective capacity. Its individual member
  brightness and connection writes are unavailable, even after reading the slots; group brightness remains usable.
- **Turning sound effects off is accepted on a lamp without that feature.** Off is already its behaviour.
- **A version 1 handshake step is not retried within a connection.** The reference retries a step up to three
  times, 300 ms apart; we fail the connection and rely on reconnecting.

## Hardware evidence and limits

- **Type-3 scene uploads have no hardware qualification.** Their body walk, framing and activation have structural
  tests only; rendering, acknowledgement and device-specific catalogue availability remain unverified.
- **H6046 noncanonical bar flags have no device evidence.** The reference reads any flags other than `00`, `01`,
  `10` or `11` as both bars off; the integration does the same. Their physical meaning is unverified.
- **H60A6 native uploads have no new hardware qualification.** The message definitions and byte records cover
  their layer fields, A4 framing and acknowledgement. Rendering, timing and upload refusals have only fake-lamp
  coverage.
- **H618A segment reads have been tested on one layout.** A real 3/1 lamp on hardware 3.08.01 returned four
  segments per page, although the reference reads three per page on every H618A. Three per page is unobserved.
- **H6199 on protocol 1/1 has no device evidence.** Its brightness register, colour and music selectors, A1
  uploads and acknowledgement, and colour-only pages match the byte baseline, but the underlying layouts were
  never confirmed on hardware. The `0xfe` before each A1 palette DIY body is unexplained. Do not copy it to
  another model.
- **H6139 has no device evidence.** Its product type 0 register brightness, flagged `0x02` colour, single-mode
  `0x03` music (read back as its only mode), A1 Basic/Mixed palette uploads with a `0xfe` prefix, and product type 39
  companion colour and `0x13` music follow the reference but were never confirmed on hardware. New Basic/Mixed effects start with the authored code (1 through 240), not the A1 prefix.
- **DreamView member connections were tested on one H6199** (firmware 1.10.04, hardware 3.02.01) with one H617A
  member. The member reports 0 when disconnected by command, 1 when wanted but not connected, and 2 while driven.
  A lamp takes one connection, so Home Assistant in Hold mode can keep DreamView from taking the member.
  When Home Assistant released it, the H6199 took it within seconds. Disconnecting one member returned it to
  Home Assistant while DreamView kept running.
- **Camera controls are tested on one identity.** Every H6199 whose command language is known gets them, as the
  reference offers them; only firmware 1.10.04 on hardware 3.02.01 has been tried. Absent and incompatible camera
  states have never been seen. Not a template for any other model.
- **Video settings read-back is tested on one lamp.** The mode reply's settings, white balance, blank screen and brightness zones
  decode on an H6199 with firmware 1.10.04 and hardware 3.02.01, which reports a video mode brightness of 0; a mode
  write there kept the lamp's own softness and brightness. A lamp reports them only while a video mode runs, so a
  mode write uses what it last reported, kept across restarts, and otherwise the reference's values.
  White balance gains outside the model's scale show as unknown.
- **Inline four-zone video is untested on a lamp.** Partial writes require a complete current video reply; a complete
  explicit request can enter video from a fresh non-video reply. Both require matching read-back.
  Live refuses a preview from inline video on a lamp marked restorable because no safe snapshot exists.
  On a non-restorable lamp Live can run, but Cancel leaves the
  current appearance in place and reports `live_only`, even if a newer foreground command has taken ownership.
  Replies have no transaction ID. Another controller can change the lamp between the read and write; the integration's
  lock cannot prevent that protocol race.
- **Picture/capture video has no new hardware qualification or exact Live snapshot.**
  Its six-byte selector and raw versus normalised capture policies have fake-lamp coverage only.
  Unknown picture or out-of-range softness prevents a partial write; only a complete explicit selection can
  replace unknown parameters.
  The fixed byte's meaning, physical defaults and persistence remain unknown.
  Like inline video, Live cannot promise an exact restoration snapshot while this mode is running.
- **What a lamp reports unasked is untested.** The brightness report and the H6199's power report come from the
  reference alone. Power is the lowest bit of the light-status detail, as the reference reads it, and other lamps'
  captures show the same frame start (`ee 30 01`). An H6199 (firmware 1.10.04) sent neither when the integration
  changed power and brightness; changes made at the lamp or by its remote are untried.
