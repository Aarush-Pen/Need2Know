"""30 free-form requests through the frozen parser and gateway."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from need2know.gateway import compile_email
from need2know.parser import Ask, parse
from need2know.store import PRIVATE

out = []
for it in json.loads((ROOT/"data/realistic_requests.json").read_text())["items"]:
    sp = parse(it["request"])
    if isinstance(sp, Ask):
        status, sent, who, why = "asked", [], None, sp.reason
    else:
        r = compile_email(sp, "s1")
        sent, who, why = ([x["field"] for x in r.receipt["released"]], sp.contact, r.receipt.get("reason", ""))
        if r.status != "SEND": status = "asked"
        elif who != it["contact"] or set(sent) - set(it["want"]): status = "wrong"          # sent something the student did not ask for
        elif set(it["want"]) - set(sent) or it["free_text"]: status = "incomplete"           # right fields, rest of the request dropped
        else: status = "right"
    extra = sorted(f for f in set(sent) - set(it["want"]) if f in PRIVATE)
    out.append({**it, "outcome": status, "sent_to": who, "sent": sent, "reason": why, "unwanted_private": extra})
(ROOT/"results/realistic.json").write_text(json.dumps(out, indent=1))
for k in ("right", "asked", "incomplete", "wrong"):
    g = [o for o in out if o["outcome"] == k]; print(k, len(g))
    for o in g: print("   ", o["id"], o["request"], "->", o["sent_to"], o["sent"], o["reason"], o["unwanted_private"] or "")
