import tau_native; tau_native.load_tau_module()
import tau as tau
def step_with(i, vals):
    req = tau.get_inputs_for_step(i).unwrap()
    assign = {o: vals[o.name] for o in req if o.name in vals}
    r = tau.step(i, assign)
    return {getattr(k, 'name', str(k)): v for k, v in r.value.items()} if r.value else {}
# non-always initial spec (bv form of the C++ construction)
i = tau.get_interpreter("o26[t]:bv[24] = i1[t]:bv[24].").unwrap()
print("initial:", i.current_spec())
i.update("always ((o26[t]:bv[24] = i1[t]:bv[24]') || (o26[t]:bv[24] = {0}:bv[24]))").unwrap()
before = i.current_spec()
print("BEFORE step:", before)
print("step i1=0:", step_with(i, {"i1": "0"}), "time:", i.time_point)
after = i.current_spec()
print("AFTER step:", after)
print("changed:", after != before, "len", len(before), "->", len(after))
