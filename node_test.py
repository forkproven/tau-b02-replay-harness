"""Node-level decisive test: block apply vs journal replay (existing interfaces only).

LIVE   : tau_session.WorkerSession at the genesis-router baseline -- the session
         class consensus drives for proposal evaluation (consensus/engine.py
         calls session.apply_rule / session.evaluate during block apply).
         Every revision/step is journaled by the session into tau_journal.
REPLAY1: tau_session.replay_entries into fresh WorkerSessions (the node's own
         reconstruction entry point), per-entry semantic-fingerprint
         verification, full run and every prefix.
REPLAY2: the committed journal replayed into a fresh raw pinned-engine
         interpreter (i0-delivery exactly as the worker does it), reading
         current_spec() after every entry -- the only existing interface
         that yields spec text at all.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))

import tau_journal as tj
import tau_session as ts
import tau_native
tau_native.load_tau_module()
import tau as tau_mod

def A(n):
    return f"always ((o26[t]:bv[24] = {{{n}}}:bv[24]) && (o27[t]:bv[24] = {{9}}:bv[24]))."
B = "always (o26[t]:bv[24] = {3}:bv[24])."
P0 = "always (o26[t]:bv[24] = {0}:bv[24])."
PCOND = "always ((i1[t]:bv[24] = {1}:bv[24]) -> (o26[t]:bv[24] = {1}:bv[24]))."

with open(os.path.join(REPO, "genesis.tau")) as fh:
    BASELINE = f"always ( {fh.read().strip()} )."

BLOCKS = [
    [("step", {})],
    [("rev", B), ("step", {})],
    [("rev", A(7)), ("step", {})],
    [("rev", A(8)), ("rev", B), ("rev", A(7)), ("step", {})],   # 3 revisions, ONE block
    [("rev", P0), ("rev", PCOND)],                              # 2 revisions, ONE block
    [("step", {"i1": "1"}), ("step", {"i1": "2"})],
]

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]

# ---------- raw interpreter with worker-identical i0 delivery ----------
def raw_new():
    return tau_mod.get_interpreter(BASELINE).unwrap()

def _asked(i):
    req = tau_mod.get_inputs_for_step(i).unwrap()
    return [o.name for o in req], req

def raw_step(i, inputs):
    names, req = _asked(i)
    assign = {}
    for o in req:
        if o.name in inputs:
            assign[o] = inputs[o.name]
        elif o.name == "i0":
            assign[o] = "F"
        else:
            assign[o] = "0"
    r = tau_mod.step(i, assign)
    return {getattr(k, "name", str(k)): str(v) for k, v in r.value.items()} if r.value else {}

def raw_revise(i, candidate):
    for _ in range(16):
        names, _ = _asked(i)
        if "i0" in names:
            break
        raw_step(i, {})
    before = i.spec_revision
    out = raw_step(i, {"i0": candidate})
    return out, i.spec_revision > before

# ---------- LIVE drive ----------
env = dict(os.environ)
live = ts.WorkerSession.spawn(BASELINE, cwd=REPO, env=env)
live_records = []
def snap(tag, extra=""):
    st = live._spec.state()
    live_records.append(dict(tag=tag, entries=len(live.journal),
                             time=st.get("time_point"), rev=st.get("spec_revision"),
                             extra=extra))
snap("init (genesis router)")
for bno, block in enumerate(BLOCKS, 1):
    for kind, payload in block:
        if kind == "rev":
            out = live.apply_rule(payload)
            snap(f"block{bno} rev", out)
        else:
            out = live.evaluate(payload, multi=True)
            snap(f"block{bno} step {payload}", str(out))
journal = live.journal
entries = journal.entries()
fps = journal.fingerprints()
journal.verify_chain()
print(f"LIVE: {len(entries)} journal entries, kinds={[e.kind for e in entries]}")
print("live journal chain verified (hash-linked).")
state_keys = sorted(live._spec.state().keys())
print("worker protocol state() keys:", state_keys)
live.dispose()

# ---------- REPLAY 1: node reconstruction, prefixes ----------
def respawn():
    return ts.WorkerSession.spawn(BASELINE, cwd=REPO, env=dict(os.environ))

replay_counters = []
for k in range(1, len(entries) + 1):
    sess = ts.replay_entries(None, entries[:k], respawn=respawn, expected=fps[:k])
    st = sess._spec.state()
    replay_counters.append((k, st.get("time_point"), st.get("spec_revision")))
    sess.dispose()
print("REPLAY1: every prefix fingerprint-verified OK")

# ---------- REPLAY 2: text replay from the journal ----------
raw = raw_new()
replay_records = [dict(tag="init (genesis router)", spec_sha=sha(raw.current_spec()),
                       spec=raw.current_spec())]
output_mismatches = []
for e in entries:
    if e.kind == tj.REVISION:
        out, changed = raw_revise(raw, e.rule_text)
        outcome = None
        if out.get("o0") == "F":
            outcome = "ACCEPTED_CHANGED" if changed else "ACCEPTED_NOOP"
        fp = tj.fingerprint(tj.semantic_result(outputs=out, outcome=outcome))
    else:
        out = raw_step(raw, e.inputs or {})
        indexed = {int(k[1:]): v for k, v in out.items()
                   if k.startswith("o") and k[1:].isdigit()}
        fp = tj.fingerprint(tj.semantic_result(outputs=indexed, outcome=None))
    if fp != e.result_fingerprint:
        output_mismatches.append((e.seq, e.kind, fp, e.result_fingerprint))
    replay_records.append(dict(tag=f"entry seq={e.seq} {e.kind}",
                               spec_sha=sha(raw.current_spec()),
                               spec=raw.current_spec()))
print("REPLAY2: per-entry outputs vs journal-recorded results, mismatches:",
      len(output_mismatches))
for m in output_mismatches:
    print("  MISMATCH:", m)

json.dump(dict(live_records=live_records, replay_records=replay_records,
               replay_counters=replay_counters, state_keys=state_keys,
               output_mismatches=[str(m) for m in output_mismatches]),
          open(os.path.join(HERE, "node_test_results.json"), "w"), indent=1)
print("saved node_test_results.json")
