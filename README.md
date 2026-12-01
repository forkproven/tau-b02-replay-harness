# B02 replay test — does replay through the existing interfaces recover the full view?

The test TheDarkLightX proposed in comment 7244507224, run on the pinned
engine: *"whether replay through the existing interfaces can recover the
ordered alternatives and identify which parts survived each revision,
including when several revisions land in one block. I'd test that against
normal block apply at the same block hash before adding an engine
interface."*

Local lab run only. Nothing posted, nothing pushed. All scripts and raw
outputs are in `~/workspace/audit-tau/study-177/scratch-b02-replay/`
(untracked scratch directory; `git status` shows no tracked file touched —
the only tracked modification in the worktree remains the Stage B o37 line
and its test file, exactly as STAGE-B-RUN.md records).

## Bottom line

**Replay through the existing interfaces recovers the full view for
everything the B02 criteria ask about — per-revision attribution, which
parts survived each revision, resend restoration, and several revisions
inside one block — with one precise exception: the selection precedence
inside a single unit that was submitted as a disjunction is not recorded
in any text or journal record, and the printed text order of such a
disjunction is a canonical rendering that does not match the engine's
selection.** On the test as he stated it, the evidence supports our
position (no new engine interface is needed for the effective-rules view)
for the revision-level view, and supports his narrower point — that a
flattened/printed formula can lose which alternative takes precedence —
only at the within-unit level. §6 states exactly which sentence of our
design this touches.

A second, equally measured finding cuts the other way against *both*
designs' shorthand: the node's *served* interfaces expose no spec text at
all (worker protocol `state` returns counters only; `gettxstatus` has no
`rule_outcome`). "Replay through the existing interfaces" therefore has
to mean what our design says it means — re-driving a fresh interpreter
from the committed journal — because there is no existing served view to
compare against. His amendment concedes the same for his side ("Stock
nodes cannot exercise the full path because those interfaces … do not
exist in the pinned build").

## 1. Setup

- Engine: tau-lang at the pinned commit
  `6ea436e8d3113a7d90635b9d06113e5bc506176c` (Tau 0.8.5), built as in
  STAGE-B-RUN.md; interpreter `~/workspace/audit-tau/venv314`
  (Python 3.14.9) via the repo's `tau_native.load_tau_module()`.
- Worktree: `~/workspace/audit-tau/study-177`, head `b9b0b40` (unchanged).
- Node machinery: `tau_session.WorkerSession` (the session class
  consensus drives during block apply — `consensus/engine.py` calls
  `session.apply_rule(...)` at line 3239 and `session.evaluate(...)` for
  steps), journaled into `tau_journal.Journal`; reconstruction via
  `tau_session.replay_entries` (the node's own reconstruction entry
  point, also used by `WorkerSession.reconstruct`).
- Baseline for the node test: the genesis router, exactly as the repo's
  native tests build it — `always ( <genesis.tau> ).`, i.e. the i0→u
  routing unit. Revisions are delivered on i0 during steps, as the worker
  protocol does it.
- His scenario texts, verbatim from comment 7242708318:
  A(n) = `always ((o26[t]:bv[24] = {n}:bv[24]) && (o27[t]:bv[24] = {9}:bv[24]))`,
  B = `always (o26[t]:bv[24] = {3}:bv[24])`.

Repeatable commands:

```
cd ~/workspace/audit-tau/study-177
PYTHONPATH=$PWD ~/workspace/audit-tau/venv314/bin/python scratch-b02-replay/engine_control.py 7   # twice
PYTHONPATH=$PWD ~/workspace/audit-tau/venv314/bin/python scratch-b02-replay/engine_control.py 8
PYTHONPATH=$PWD ~/workspace/audit-tau/venv314/bin/python scratch-b02-replay/probe_alternatives.py
PYTHONPATH=$PWD ~/workspace/audit-tau/venv314/bin/python scratch-b02-replay/probe_admissible.py
PYTHONPATH=$PWD ~/workspace/audit-tau/venv314/bin/python scratch-b02-replay/node_test.py
```

## 2. His base replay, replicated on the pinned engine

His `engine_control.py`, run verbatim except the import shim (the local
build exposes the module as top-level `tau` after
`tau_native.load_tau_module()`; his environment used the tau-nanobind pip
package). Two fresh processes at start=7 produced byte-identical
receipts:

```
RECEIPT {"event": "A",        "revision": 0, "time": 1, "spec": "always (o27[t]:bv[24] = { 9 }:bv[24] && o26[t]:bv[24] = { 7 }:bv[24])"}
RECEIPT {"event": "B",        "revision": 1, "time": 2, "spec": "always (o27[t]:bv[24] = { 9 }:bv[24] && o26[t]:bv[24] = { 3 }:bv[24])"}
RECEIPT {"event": "resend A", "revision": 2, "time": 3, "spec": "always (o27[t]:bv[24] = { 9 }:bv[24] && o26[t]:bv[24] = { 7 }:bv[24])"}
```

(7, 9) → (3, 9) → (7, 9), as he reported. The start=8 run confirms his
second claim exactly: after B, the spec string, revision (1) and time (2)
are **identical** to the start=7 run — the current view after B cannot
tell what A originally installed — and resending that run's A restores
(8, 9). Per-revision survival in this base case is fully visible in the
consecutive texts: B replaces the o26 conjunct, the o27 conjunct survives
untouched, the resend restores o26.

## 3. Node level: block apply vs journal replay, multi-revision blocks

One live `WorkerSession` driven through six blocks (13 journal entries:
step / revision alternating as noted), then three independent checks.

| Block | Contents | Live result |
|---|---|---|
| 1 | one step | outputs `{o0: T}` |
| 2 | revise B; step | step outputs o26 = 3 |
| 3 | revise A(7) (installs o26 = 7 ∧ o27 = 9); step | o26 = 7, o27 = 9 |
| 4 | **revise A(8); revise B; revise A(7); step — three revisions in ONE block** | step outputs o26 = 7, o27 = 9 |
| 5 | revise P0 (`o26 = 0`); revise PCOND (`i1 = 1 → o26 = 1`) — two revisions in one block | both accepted |
| 6 | step i1 = 1; step i1 = 2 | **o26 = 1, then o26 = 0** (his conditional-priority prediction, through the full node path) |

Checks:

1. **Journal integrity.** The live journal is hash-linked;
   `journal.verify_chain()` passes. The chain of entry links +
   (time_point, spec_revision) counters are this harness's anchor in
   place of a block hash — the harness drives the session layer
   consensus uses, not a two-node chain, so no real block hash exists
   here (stated limit, §7).
2. **The node's own reconstruction agrees with apply on every entry.**
   `replay_entries` was run for the full journal and for **every
   prefix** (13 fresh WorkerSessions), each time with
   `expected=journal.fingerprints()` — per-entry semantic-fingerprint
   verification. All prefixes verified; the (time_point, spec_revision)
   counters of every prefix replay match the live session's counters at
   the same entry, 13/13.
3. **Text replay recovers every intermediate.** The journal was replayed
   into a fresh raw interpreter (i0 delivery exactly as the worker does
   it), its per-entry outputs checked against the journal's recorded
   semantic fingerprints: **0 mismatches in 13 entries**. Reading
   `current_spec()` after each entry gives the per-revision texts
   (SHA-256, first 16 hex):

   | After entry | Spec text (o26/o27 content) | SHA-256/16 |
   |---|---|---|
   | seq 2: revise B | o26 = 3 (no o27 yet) | `840b3f2f176e9b4f` |
   | seq 4: revise A(7) | o26 = 7, o27 = 9 | `e67271061e6733d0` |
   | seq 6: block 4, revise A(8) | o26 = 8, o27 = 9 | `37cb991fe36731ea` |
   | seq 7: block 4, revise B | o26 = 3, o27 = 9 (o27 survived) | `155bfca7a423ca5b` |
   | seq 8: block 4, revise A(7) | o26 = 7, o27 = 9 | **`e67271061e6733d0`** |
   | seq 10: block 5, revise P0 | o26 = 0 (guarded form), o27 = 9 | `c3277fd0f1a2e4bd` |
   | seq 11: block 5, revise PCOND | two alternatives (§4) | `c916a3fa3532a0fa` |

   Three distinct intermediate texts inside block 4 are recovered, in
   order, including which part survived each revision (o27 = 9 survives
   seq 6→7→8; o26 is replaced 8→3→7). And the resend-restoration
   property our Amendment 2 states holds at node level: after
   A(8), B, A(7) the spec hash returns **exactly** to the post-A(7) hash
   (`e67271061e6733d0` at seq 4, 5, 8 and 9). The live session, queried
   after the fact, exposes none of these intermediates — see §5.

## 4. The ordered alternatives

**Across revisions (accumulation order): recovered, in order.** When a
revision accumulates with what is already there, `current_spec()` prints
the accumulated alternative first and the new one last — the execution
order the engine itself documents in the IAX-PWR-07 test ("the revision
keeps the accumulated spec as a conditional first alternative and the
update as the last resort"). Measured in three constructions:

- Case P (his acceptance-table case): after `always (o26 = {0})` then
  `always ((i1 = {1}) -> (o26 = {1}))`, before any step:
  `always (i1[t]:bv[24] != { 1 }:bv[24] && o26[t]:bv[24] = 0) || always (o26[t]:bv[24] = { 1 }:bv[24] || i1[t]:bv[24] != { 1 }:bv[24])`.
  Both alternatives present, accumulated first. Steps: i1 = 1 → o26 = 1;
  i1 = 2 → o26 = 0 (the old restriction survives outside the guard — his
  prediction); i1 = 1 again → o26 = 1. The text is unchanged by these
  steps. A later distinguishing revision (`o26 = {5}`) replaces the
  content of both alternatives; steps then give o26 = 5 for both inputs.
- Case M (the IAX-PWR-07 accumulation, bv form): after updating
  `always (o26 = i1[t])` with `always ((o26 = i1[t]') || (o26 = {0}))`,
  the text is `always (o26[t]:bv[24] = i1[t]:bv[24] && i1[t]:bv[24] = 0) || always (i1[t]:bv[24]' = o26[t]:bv[24] || o26[t]:bv[24] = 0)` —
  both alternatives, accumulated first; step i1 = 0 emits o26 = 0, the
  only admissible output (matching the C++ test's admissible set of
  size 1). Text unchanged after steps.
- Node level (block 5 above): the replayed spec after seq 11 contains
  the same two-alternative form verbatim, as a top-level disjunction in
  the combined spec, and steps at seq 12–13 leave the text byte-identical
  (hash constant) while emitting o26 = 1 / o26 = 0 as the guard dictates.

One divergence from the C++ test to record honestly: IAX-PWR-07 asserts
that after a step, `current_spec()` shrinks to the executed alternative.
Through the pinned **Python** bindings I could not reproduce any shrink —
in four constructions (always/non-always × bv/tau-typed) the text after
steps is byte-identical to the text before (e.g. 120 → 120 chars in the
bv mirror of the C++ case; the tau-typed replica's raw-binding step did
not advance at all, time_point staying 0 — a binding-driving difference,
the C++ test presets interpreter memory directly, which the Python
binding does not expose). The shrink may be real in the C++ driving
mode; it is not observable through the interfaces tau-testnet itself
uses, and no measurement here depends on it either way.

**Within one unit submitted as a disjunction: precedence is NOT in the
text.** Case D: one unit `always (((o26 = {7}) || (o26 = {8})) && (o27 = {9}))`.
`current_spec()` prints the disjunction canonically reordered —
`(o26[t]:bv[24] = { 8 }:bv[24] || o26[t]:bv[24] = { 7 }:bv[24])` — while
`step()` emits **o26 = 7** in 3/3 fresh processes. The printed order
(8 before 7) is a normal-form rendering, not the selection order; after
the step the text still shows both alternatives, so the text also never
records which alternative ran. Nothing in the journal records it either
(the journal records the submitted text and the step's inputs/outputs —
the output *does* show 7 was emitted for that step, so "which ran at
step k" is recoverable from recorded outputs; "which will run first in
general" is a solver-selection fact obtainable only by stepping, not by
reading any view).

Side observation, flagged not load-bearing: `admissible_outputs(10)` on
the Case-P spec enumerated `{i1 = 1, o26 = 0}` among its first ten
assignments, although stepping that spec with i1 = 1 emits o26 = 1 — its
enumeration cannot be read as the engine's per-step selection record in
this build.

## 5. What the node's served interfaces expose today (measured)

- Worker protocol `state`: keys are exactly `ok, request_id,
  session_healthy, spec_revision, state_revision, time_point` —
  counters only, no spec text, no alternatives, no lineage. (His
  amendment's statement about the worker protocol is accurate.)
- No session class exposes spec text: neither `WorkerSession` nor
  `SpeculationSession` has a spec-text operation; `EvaluatorSession`
  offers `apply_rule` / `evaluate` / `last_receipt` only.
- `TauInterface.get_current_spec()` (tau_native.py:872) returns
  `accumulated_spec`, which `_run_step` refreshes from
  `interpreter.current_spec()` when a step advances the revision
  (tau_native.py:776–787): the **latest** text on the live node, with no
  per-height history and no within-block intermediates.
- `commands/gettxstatus.py` contains no `rule_outcome` (grep: 0 hits) —
  a confirmed rule operation reports confirmation only, exactly as his
  amendment says.

So the comparison his test calls for — replay **against normal block
apply at the same block hash** — can today only be run the way §3 ran
it: apply's own recorded journal + counters + fingerprints as the ground
truth, replay as the candidate. There is no served apply-side view to
diff against; that absence is the thing both designs propose to fill.

## 6. Verdict against the two positions

His stated decision rule: *"If the existing interfaces recover the full
view, there's no reason to add an inspector for it."*

Measured against that rule:

- **Ordered alternatives** — recovered for revision-accumulated
  alternatives (the form revisions actually take in this system:
  accumulation order is preserved in the text, §4), including after
  steps and inside multi-revision blocks. **Not** recovered for the
  precedence inside a single disjunctive unit (Case D): there the text
  lists the alternatives but neither their selection order nor, from
  text alone, which one a given step took.
- **Which parts survived each revision** — recovered completely, by
  stepping a fresh interpreter through the block's journal segment and
  diffing consecutive specs (our design's Stage B mechanism), verified
  against apply's own fingerprints and counters on all 13 entries,
  including the three-revision block.
- **Resend restoration** — recovered exactly (hash returns to H1,
  §3 check 3), the expectation our Amendment 2 added.

**Therefore: on the test as stated, the evidence supports our position**
— the effective-rules view (per-revision attribution, survival,
restoration, multi-revision blocks) is recoverable by replay through the
existing interfaces, and no engine inspector is a precondition for it.

**The precise concession, and the design change it implies if the
maintainer adopts his reading:** his narrower claim — a flattened
formula can lose which alternative takes precedence — is *proven* for a
unit submitted as one disjunction (Case D). If the maintainer requires
the view to state selection precedence for such units, that one
sub-answer cannot come from text or journal; it needs a behavioral probe
(stepping, which a view can do against a replay session) or an
engine-level readout of the kind he proposes. The part of our design
that must change in that case is scoped to one sentence class: our
attribution wording should say the view recovers the alternatives **in
accumulation order across revisions**, and for alternatives inside a
single submitted unit it lists them as the text gives them and marks
selection precedence as *established by probe step, not by the text* —
instead of letting "ordered alternatives" read as if the text alone
always carries execution order. Nothing in the replay mechanism, the
snapshot check, or the five statuses changes.

## 7. Limits of this run

- No signed submission and no wallet RPC were exercised — the same limit
  his amendment states for his replay. The drive is the session layer
  consensus itself calls during block apply, with revisions delivered on
  i0 exactly as the worker protocol delivers them.
- No real block hash exists in this harness; the anchor used is the
  journal's hash-link chain plus (time_point, spec_revision) counters.
  A two-node run would be needed to compare at a literal block hash —
  that is acceptance-stage work for whichever design is approved, and
  §3's fingerprint agreement is the strongest same-anchor evidence the
  pinned build currently offers.
- The IAX-PWR-07 spec-shrink could not be reproduced through the Python
  bindings (§4); if it manifests in some driving mode not exercised
  here, replay that steps the interpreter could in principle see a
  post-step text that has shed an alternative. In every mode measured
  here the text is step-stable, and the journal additionally retains
  every submitted text, so a shed alternative remains recoverable from
  the journal segment even in that case.
