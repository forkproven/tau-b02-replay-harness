import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import tau_session as ts
BASELINE = "always ((o26[t]:bv[24] = {7}:bv[24]) && (o27[t]:bv[24] = {9}:bv[24]))."
s = ts.WorkerSession.spawn(BASELINE, cwd=REPO, env=dict(os.environ))
print("state after spawn:", s._spec.state())
try:
    r = s._spec.step({})
    print("raw worker step {}:", {k: r.get(k) for k in ("ok", "outputs", "diagnostics", "time_point", "spec_revision")})
except Exception as e:
    print("raw step failed:", e)
try:
    print("evaluate multi:", s.evaluate({}, multi=True))
except Exception as e:
    print("evaluate failed:", type(e).__name__, str(e)[:300])
s.dispose()
