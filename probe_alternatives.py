import tau_native; tau_native.load_tau_module()
import tau as tau

def step_with(i, vals):
    req = tau.get_inputs_for_step(i).unwrap()
    assign = {}
    for obj in req:
        if obj.name in vals:
            assign[obj] = vals[obj.name]
    r = tau.step(i, assign)
    out = {}
    if r.value:
        for k, v in r.value.items():
            out[getattr(k, 'name', str(k))] = v
    return out

def show(tag, i):
    print(f"@@{tag}@@ revision={i.spec_revision} time={i.time_point}")
    print(i.current_spec())
    print(f"@@END {tag}@@")

print("=========== CASE P: conditional priority (his acceptance-table case)")
i = tau.get_interpreter("always (o26[t]:bv[24] = {0}:bv[24]).").unwrap()
show("P0 initial: always o26=0", i)
ok = i.update("always ((i1[t]:bv[24] = {1}:bv[24]) -> (o26[t]:bv[24] = {1}:bv[24]))").unwrap()
print("@@P update accepted:", ok)
show("P1 after update, BEFORE any step", i)
print("@@P step i1=1 outputs:", step_with(i, {"i1": "1"}), "(prediction: o26=1)")
show("P2 after step i1=1", i)
print("@@P step i1=2 outputs:", step_with(i, {"i1": "2"}), "(prediction: o26=0, old restriction survives outside guard)")
show("P3 after step i1=2", i)
print("@@P step i1=1 again outputs:", step_with(i, {"i1": "1"}))
show("P4 after second step i1=1", i)
ok = i.update("always (o26[t]:bv[24] = {5}:bv[24])").unwrap()
print("@@P distinguishing revision accepted:", ok)
show("P5 after revision o26=5, before step", i)
print("@@P step i1=1 outputs:", step_with(i, {"i1": "1"}))
print("@@P step i1=2 outputs:", step_with(i, {"i1": "2"}))
show("P6 final", i)

print("=========== CASE D: direct disjunction in one unit")
i = tau.get_interpreter("always (((o26[t]:bv[24] = {7}:bv[24]) || (o26[t]:bv[24] = {8}:bv[24])) && (o27[t]:bv[24] = {9}:bv[24])).").unwrap()
show("D0 initial, before step", i)
print("@@D step1 outputs:", step_with(i, {}))
show("D1 after step 1", i)
print("@@D step2 outputs:", step_with(i, {}))
show("D2 after step 2", i)

print("=========== CASE M: IAX-PWR-07 accumulation mirror (bv form)")
i = tau.get_interpreter("always (o26[t]:bv[24] = i1[t]:bv[24]).").unwrap()
ok = i.update("always ((o26[t]:bv[24] = i1[t]:bv[24]') || (o26[t]:bv[24] = {0}:bv[24]))").unwrap()
print("@@M update accepted:", ok)
show("M1 after update, BEFORE any step", i)
try:
    adm = i.admissible_outputs(10)
    print("@@M admissible_outputs(10):", adm)
except Exception as e:
    print("@@M admissible_outputs failed:", type(e).__name__, str(e)[:160])
print("@@M step i1=0 outputs:", step_with(i, {"i1": "0"}))
show("M2 after step i1=0", i)
print("@@M step i1=3 outputs:", step_with(i, {"i1": "3"}))
show("M3 after step i1=3", i)
