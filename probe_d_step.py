import tau_native; tau_native.load_tau_module()
import tau as tau
i = tau.get_interpreter("always (((o26[t]:bv[24] = {7}:bv[24]) || (o26[t]:bv[24] = {8}:bv[24])) && (o27[t]:bv[24] = {9}:bv[24])).").unwrap()
r = tau.step(i, {})
print("STEP VALUE:", r.value)
