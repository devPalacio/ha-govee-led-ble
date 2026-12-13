# Migration from master

**Migration only.** This guide covers moving existing models and user data from `master` to `rebuild`.
The [architecture](rebuild/architecture.md) and [model guide](models.md) define the lasting design.
Delete this guide when the migration is done.

## Moving a model over from master

Workers own routine repairs and retries in their own worktree and isolated environment, using the existing supported
tools. Honour holds until released; escalate only [changes that need approval](models.md#a-models-files).

`add <SKU>` for a model master ships, one model per branch, on any agent platform:

1. **Inputs from the operator:** the reference's location and, if one exists, a private brief for the model. Both
   stay outside the repository; never copy, quote or link them. The operator has approved one catalogue download
   per model as it enters migration. If its raw response is already saved, use `--replay` instead.
2. **The reference first; master last.** Brief the model from the reference before opening master. Read master
   (`git show master:<path>`) only to explain a specific baseline difference or find a user-facing name to keep.
   Nothing comes over unreviewed: names, fields, schemas and cruft are judged against the reference. Where it helps
   explain a baseline difference, add master's settings as a third column of the skill's Settings table.
3. **No migration parts.** Nothing that keeps master's names or data working (other catalogues' scene names,
   effect-name aliases, recorded name lists) goes in a model; that is deferred work (below).
4. **Shared changes first, in their own commits.** A [shared change](models.md#a-models-files) lands on `rebuild`
   alone, as a small commit with its own test, before the model commit that uses it. One worker owns each shared
   behaviour change, even if several models need it. Touching the same file does not establish a dependency.
   While a prerequisite awaits a decision, review or landing, continue independent work on the model or other
   assigned models; only the dependent work waits. Once the prerequisite lands, rebase as
   [AGENTS.md](../AGENTS.md#git) says, with `--no-autostash`, never while editing. Never edit another model to fit.
5. **Explain differences from master.** Registering the model in the worker's worktree makes `tests/models/test_baseline.py`
   replay every identity master recorded for it (`tools/rebuild_baseline/baseline.json` stores expectations under
   `full[sku]["declared"]` and per-identity deltas under `revisions[label]["changed" | "removed"]`). Each difference
   is checked against the reference code reached for that identity: a new-code mistake is fixed; where the reference disagrees with master, follow
   the reference and record the difference in [`KNOWN_FAILURES`](../tools/rebuild_baseline/expectations.py) (or, with approval, `UNGRADED`) with a reason in plain
   words, never in `docs/rebuild/known-problems.md` (which tracks only `rebuild`'s own gaps and hardware deviations).
   Never add an entry to make a test pass without that check. When the reference contradicts an already-migrated
   sibling model, report the contradiction in Findings without editing the sibling unasked.
6. **Support status:** a model moving over keeps its support status.
7. **Commit and report:** conventional commits (`feat: add the <SKU> model`), lines added and removed per commit, no
   push. The report lists each shared change, each baseline entry with its reason, and what is left `unchecked`.

A model is *registered* when the registry discovers it in a worktree. Count it as *landed* only when the reviewed
model commit is on local `rebuild` after the required checks. A push is not part of migration.

Some models are told which protocol the controlling side supports after a firmware update, so their protocol ID can
change; check when migrating each model.

## Deferred: what keeps master's users working

No model carries any of this.

- **Effect names:** master's scene aliases (`Scene: X`, `X [Scene]`, `Built-in` forms), legacy music slugs and the
  reserved names; automations call these.
- **Scene names from other catalogues:** H617E users know some scenes by H617A's names.
- **Saved Studio items** made for another model, those stored under model-named kinds (`h617a_painted`,
  `h6179_single_diy`, …; the design names kinds for their shape), and stored effect names that collide with built-ins.

## Remaining gates

Framework, hardware qualification (`H617A`, `H618A`, `H6199`), full per-identity byte baseline capture and the Studio
rework are complete. Remaining before merge:

1. **Remaining models:** migrate the remaining models onto `rebuild`, each checked against the reference, the byte
   baseline and `tests/models/check.py`. The [approval gate](models.md#a-models-files) applies to new geometry
   sources and Bluetooth-name identity inputs, among other shared changes. A new wire dialect of an existing
   setting is not a stop on its own.
2. **Deferred upgrade compatibility:** wire legacy effect-name aliases, cross-catalogue scene names and saved Studio
   item migrations above.
3. **Final audit:** per-model `govee-model affirm` (the [issue cases](migration-issue-cases.md) suggest what to
   check, and H60A6's identities without a protocol ID are decided there), then deleting the baseline tool and this
   file.

## The byte baseline

During migration, every difference from the byte baseline is explained against the reference, as step 5 says. At the
audit gate, `govee-model affirm` checks each model against the evidence. After that the baseline is deleted. See
[tools/rebuild_baseline](../tools/rebuild_baseline/README.md).

Known baseline limits, deleted with the baseline:

- The baseline keeps its recorded labels (`baseline.json` "revisions": `legacy`, `modern`, `pact…`);
  `tests/models/test_baseline.py` maps each to an identity from its recorded context.
- A model master never shipped fails `test_every_model_has_a_baseline` until the baseline is retired.
- H60A6's recorded unlisted 2/1 identity is resolved as the newest listed ID, 1/3, as the architecture requires,
  granting sections and settings master withheld. The baseline names every affected request as a known
  disagreement; protocol-ID-only records still wait for firmware and hardware.
- H6199 camera controls cover every identity whose command language is known; master offered them on one qualified
  identity.

While `rebuild` is a branch, a push to it does not start CI: `validate.yml` runs on pushes to `master` and PRs
targeting it, or manually. Once migration lands, nothing here moves elsewhere: delete it with this file.

## What an upgrade touches

These are where an existing install can change; each is helped individually when it matters:

1. **Entity unique IDs:** keep the lower-case Bluetooth address without colons and the translation keys used for
   number IDs. A part's light uses `{addr}_{key}` and retains its hidden `{addr}_{key}_enabled` switch.
   H7020 restores the configured-strings select with its existing unique ID. Keep that ID when migrating H705A
   and other string-light models that expose the setting. Unexpected ID changes create `_2` entities and break automations.
2. **Effect names:** the `effect_list` labels, scene and music aliases and reserved names that automations call.
3. **Storage versions:** the effect stores across versions, the migration backup, UUID and entry-ID keying. A newer
   version blocks rollback.
4. **DreamView claims:** members the earlier release disabled stay disabled; nothing touches private HA stores.
5. **Config-entry semantics:** the entry version, the earlier option precedence, model inference from the title,
   H6102's identity keys and the advertised-model auto-migration that rewrites registries.
6. **Restore state:** brightness, colour and segments must restore on the first boot after upgrade.
7. **Panel path:** `ha-govee-led-ble/editor/<entry_id>` for bookmarks and the device page link.

The tests that guard an upgrade are in `tests/contract/`; which of them stay is decided with the test rewrite.

## Snapshots kept in git history

Three documents described master as it stood on 2026-12-03 and were retired once their live content moved on. Read
them with `git show <commit>:<path>`, using the last commit that held each (`git log --diff-filter=D -- <path>`):
`docs/rebuild/survey.md` (per-SKU capability matrix, Kaitai inventory, model-specific code in master),
`docs/rebuild/compatibility-contract.md` (config entries, entities, services, storage and the Studio API master
exposes). The retired per-area and per-SKU counts are in earlier versions of
[`docs/migration-issue-cases.md`](migration-issue-cases.md); use `git log -- docs/migration-issue-cases.md` to find them.
