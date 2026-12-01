# TheDarkLightX's engine_control.py, verbatim except the import shim:
# the pinned local build exposes the module as top-level `tau` after
# tau_native.load_tau_module() (his environment used the tau-nanobind
# pip package, where it is `from tau import tau`). Same calls throughout.
import tau_native
tau_native.load_tau_module()
import tau as tau
import json
import sys

start = int(sys.argv[1])
def a(n):
    return f"always ((o26[t]:bv[24] = {{{n}}}:bv[24]) && (o27[t]:bv[24] = {{9}}:bv[24]))"
b = "always (o26[t]:bv[24] = {3}:bv[24])"
i = tau.get_interpreter(a(start) + ".").unwrap()
for which, update, expected in (("A", None, start), ("B", b, 3), ("resend A", a(start), start)):
    if update is not None:
        assert i.update(update).unwrap() is True
    spec = i.current_spec()
    assert f"o26[t]:bv[24] = {{ {expected} }}:bv[24]" in spec
    assert "o27[t]:bv[24] = { 9 }:bv[24]" in spec
    r = tau.step(i, {})
    assert r.value is None  # an ordinary step emits no implicit revision value
    print("RECEIPT", json.dumps(dict(event=which, time=i.time_point, revision=i.spec_revision, spec=i.current_spec()),sort_keys=True))
