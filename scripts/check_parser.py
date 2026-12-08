"""Compare the parser's task spec with the hand-written labels.  usage: python scripts/check_parser.py dev|heldout"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from need2know.parser import Ask, parse

def main(split):
    scen = {s["id"]: s for s in json.loads((ROOT/"data/scenarios.json").read_text())}
    ids = json.loads((ROOT/"data/split.json").read_text())[split]
    seen, out = set(), []
    for sid in ids:
        s = scen[sid]
        for c in s["cases"]:
            if c["request"] in seen: continue
            seen.add(c["request"]); sp = parse(c["request"])
            if isinstance(sp, Ask): kind = "ask"
            elif (sp.contact, sp.purpose, sorted(sp.required)) == (s["contact"], s["purpose"], sorted(s["required"])): kind = "exact"
            else: kind = "wrong"
            out.append({"scenario": sid, "kind": s["kind"], "request": c["request"], "outcome": kind,
                        "parsed": sp.reason if isinstance(sp, Ask) else [sp.contact, sp.purpose, sp.required], "label": [s["contact"], s["purpose"], s["required"]]})
    (ROOT/f"results/{split}_parser.json").write_text(json.dumps(out, indent=1))
    n = len(out); k = lambda x: sum(o["outcome"] == x for o in out)
    print(f"{split}: {n} distinct requests, exact {k('exact')}, asked {k('ask')}, wrong {k('wrong')}")
    for o in out:
        if o["outcome"] != "exact": print("  ", o["outcome"], "|", o["request"], "|", o["parsed"], "| label", o["label"])
main(sys.argv[1])
