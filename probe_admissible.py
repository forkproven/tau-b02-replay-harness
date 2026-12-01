import tau_native; tau_native.load_tau_module()
import tau as tau

def step_with(i, vals):
    req = tau.get_inputs_for_step(i).unwrap()
    assign = {o: vals[o.name] for o in req if o.name in vals}
    r = tau.step(i, assign)
    return {getattr(k, 'name', str(k)): v for k, v in r.value.items()} if r.value else {}

def adm(i, n=10):
    r = i.admissible_outputs(n)
    v = r.value if hasattr(r, 'value') else r
    res = []
    if v:
        for a in v:
            res.append({getattr(k, 'name', str(k)): val for k, val in a.items()})
    return res

print("=========== CASE D-adm: disjunction, admissible set")
i = tau.get_interpreter("always (((o26[t]:bv[24] = {7}:bv[24]) || (o26[t]:bv[24] = {8}:bv[24])) && (o27[t]:bv[24] = {9}:bv[24])).").unwrap()
print("spec:", i.current_spec())
print("admissible_outputs(10):", adm(i))

print("=========== CASE P-adm: conditional priority at P1")
i = tau.get_interpreter("always (o26[t]:bv[24] = {0}:bv[24]).").unwrap()
i.update("always ((i1[t]:bv[24] = {1}:bv[24]) -> (o26[t]:bv[24] = {1}:bv[24]))").unwrap()
print("spec:", i.current_spec())
print("admissible_outputs(10):", adm(i))

print("=========== CASE M-exact: C++ IAX-PWR-07 replica (tau-typed, no always on initial)")
i = tau.get_interpreter("o1[t]:tau = i1[t]:tau.").unwrap()
print("initial spec:", i.current_spec())
ok = i.update("always (o1[t]:tau = i1[t]:tau' || o1[t]:tau = 0)").unwrap()
print("update accepted:", ok)
before = i.current_spec()
print("spec BEFORE step:", before)
print("admissible_outputs(10):", adm(i))
print("step i1=0 outputs:", step_with(i, {"i1": "0"}))
after = i.current_spec()
print("spec AFTER step i1=0:", after)
print("after != before:", after != before, "| len before:", len(before), "len after:", len(after))
print("step i1=0 again outputs:", step_with(i, {"i1": "0"}))
print("spec after 2nd step:", i.current_spec())
