"""Record SHA-256 hashes of the code, policy and scenarios before the held-out run, or check them afterwards (--check)."""
import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
files = sorted([*ROOT.glob("need2know/*.py"), *ROOT.glob("data/*.json"), ROOT/"scripts/run_eval.py", ROOT/"scripts/build_scenarios.py"])
files = [f for f in files if f.name != "realistic_requests.json"]
h = {str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
p = ROOT/"results/freeze.json"
if "--check" in sys.argv:
    old = json.loads(p.read_text())["sha256"]
    bad = [k for k in old if h.get(k) != old[k]]
    print("frozen files unchanged" if not bad else f"CHANGED since freeze: {bad}"); sys.exit(bool(bad))
p.write_text(json.dumps({"frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sha256": h}, indent=1))
print("froze", len(h), "files")
