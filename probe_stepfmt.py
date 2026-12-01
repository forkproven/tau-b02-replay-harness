import tau_native; tau_native.load_tau_module()
import tau as tau
i = tau.get_interpreter("always (o26[t]:bv[24] = i1[t]:bv[24]).").unwrap()
for label, val in (("int", 1), ("str-num", "1"), ("hex", "#x000001"), ("bv-lit", "{ 1 }:bv[24]")):
    j = tau.get_interpreter("always (o26[t]:bv[24] = i1[t]:bv[24]).").unwrap()
    try:
        r = tau.step(j, {"i1": val})
        print(label, "-> ok, value:", r.value)
    except Exception as e:
        print(label, "-> FAIL:", type(e).__name__, str(e)[:120])
