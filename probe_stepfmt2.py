import tau_native; tau_native.load_tau_module()
import tau as tau

def fresh():
    return tau.get_interpreter("always (o26[t]:bv[24] = i1[t]:bv[24]).").unwrap()

i = fresh()
req = tau.get_inputs_for_step(i).unwrap()
print("required inputs:", [(getattr(x, 'name', '?'), type(x).__name__) for x in req])
key = req[0]
for fmt in ("{ 5 }:bv[24]", "5", "#x000005"):
    j = fresh()
    reqj = tau.get_inputs_for_step(j).unwrap()
    try:
        r = tau.step(j, {reqj[0]: fmt})
        print(repr(fmt), "-> value:", r.value)
    except Exception as e:
        print(repr(fmt), "-> FAIL:", type(e).__name__, str(e)[:100])
