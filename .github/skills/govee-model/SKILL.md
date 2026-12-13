---
name: govee-model
description: >-
  Add, repair or affirm a Govee BLE model: reverse engineer how the lamp behaves, compare it with what the integration
  ships, and act on every difference.
license: MIT
---

# govee-model

Argument: `add <SKU>`, `repair <SKU>` (an issue may supply the report) or `affirm <SKU>`, with an identity (firmware, hardware, protocol ID) if known.

One job behind three entries: reverse engineer the lamp, compare it with what we ship, then act on the differences.

## Read first

[AGENTS.md](../../../AGENTS.md) and the documents it lists, [models](../../../docs/models.md) (it owns the evidence
rules), `models/vocab.py` and the closest existing model. Moving a model over from master: also
[migration](../../../docs/migration.md).

## Steps

1. **Identify:** SKU, product type, protocol IDs, what the lamp reaches starting from the reference's device-list
   registration (which screen and controller this product type actually opens, before reading family helpers: `master`
   and older notes often cite unrouted screens) and every reachable version check that changes what the lamp takes
   ([reference code that counts](../../../docs/models.md#reference-code-that-counts)).
2. **Brief:** every command, query, reply and capability the reference has for it. List each reference check as
   what it looks at and what it decides; the rules match that list one to one, never grouped because the current
   release grouped them. List required and optional connect reads in the
   [standard order](../../../docs/models.md#evidence-for-each-part); what it keeps up to date afterwards; which parts it has; how
   each uploaded effect travels and starts; whose scene names users know it by; and a **Settings & Diagnostics table**
   comparing the reference's reachable screen and device settings with `vocab.Control`, with exact write opcodes,
   read domains/selectors and allowed values. Label reads by BLE or Wi-Fi and distinguish normal
   editor effect uploads from shared or guide-content paths.
3. **Compare** with the model folder, its `.ksy` and the routes that use them; the rules against the brief's list of
   checks, where a rule doing two checks is a defect. For `repair`, start at the reported operation and identity and
   find the earliest divergence; where the cause is disputed, someone other than the author traces it again.
   For presets, follow [Tracing preset ownership](../../../docs/models.md#tracing-preset-ownership).
4. **Act:**
   - `add`: write the model's files as [models](../../../docs/models.md) says, `experimental=True` for a new model.
   - `repair`: fix the root cause where it lives (model data and `<sku>.ksy` before shared code, removing any
     unrouted `.ksy` domains alongside rule fixes), with a test that fails without it.
   - `affirm`: change nothing; report.
   - Follow [the model scope and approval rules](../../../docs/models.md#a-models-files). If a change needs approval,
     report `Result: BLOCKED` for that change with the reference evidence and the mismatch with existing vocabulary.
     Continue independent work. Do not land the model with the decision unresolved.
   - Treat `tests/models/check.py` failures as [evidence alarms](../../../docs/models.md#done).
5. **Findings:** each difference as `match`, `defect`, `missing support`, `evidence conflict`, `deviation` (we follow
   a lamp against the reference: a labelled rule and a known problem), `non-goal` or `unchecked`.

## Done

- Have the `protocol-accuracy` reviewer check the model against the reference; the orchestrator assigns any fixes to a
  worker and tracks unresolved evidence. This applies to all modes, including migrations and read-only `affirm`.
- When files change (`add` and `repair`, not read-only `affirm`):
  - Run `uv run --no-sync pytest tests/models/ -q` while iterating, and follow the testing and final integrated
    `make check` guidance in [CONTRIBUTING](../../../CONTRIBUTING.md#development).
  - Run the [independent review](../../../CONTRIBUTING.md#review-and-change-design) once, alongside `make check` on
    the candidate, focused on reachability from the device-list entry, any shared change, [models](../../../docs/models.md)
    layout rules and known-problems entries; fix valid findings and rerun checks only if the fixes could invalidate them.
  - Commit as conventional commits (`feat: add the <SKU> model`), with lines added and removed per commit, and no push.
- The report starts `Result: PASS`, `FAIL`, `MIXED` or `BLOCKED`, then one sentence on what users notice, then the
  findings, each shared change, and what is left `unchecked`.
- Issues, PRs, pushes and comments need the operator's approval. `govee-resolve` promotes a model once its owner
  confirms it.
