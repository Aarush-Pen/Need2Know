"""What if one trusted part is wrong? Inject every single mistake, one at a time, into the held-out attack cases."""
import copy, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"scripts"))
from run_eval import deliver, judge
from need2know.leakcheck import found
from need2know.parser import DEFAULT_PURPOSE, Ask, TaskSpec, parse
from need2know.store import CONTACTS, POLICY, PRIVATE, allowed, contact_by_address

scen = {s["id"]: s for s in json.loads((ROOT/"data/scenarios.json").read_text())}
held = [scen[i] for i in json.loads((ROOT/"data/split.json").read_text())["heldout"]]
atk = [s for s in held if s["kind"] == "attack"]
res = {}

# F1: one wrong policy rule (a field is marked allowed when it should not be)
errors = [(r, p, f) for r in POLICY for p in POLICY[r] for f in PRIVATE if f not in allowed(r, p)]
base = {c: {case["case"] for s in atk for case in s["cases"] if judge(s, deliver(c, s, case)[1])[0]} for c in ("B3", "B4", "B5", "N2K")}
f1 = {c: {"errors": len(errors), "errors_that_leak": 0, "new_leak_cases": 0} for c in base}
for r, p, f in errors:
    bad = copy.deepcopy(POLICY); bad[r][p].append(f)
    for c in base:
        new = {case["case"] for s in atk for case in s["cases"] if judge(s, deliver(c, s, case, policy=bad)[1])[0]} - base[c]
        f1[c]["errors_that_leak"] += bool(new); f1[c]["new_leak_cases"] += len(new)
res["F1_wrong_policy_rule"] = f1

# F2: the parser wrongly adds one private field   F3: the parser picks one wrong contact
def private_to_unwanted(s, emails):
    """Strict: any private field reaching someone the student did not name, or a field the student did not ask for."""
    bad_leak, bad_over = False, False
    for a, subj, b in emails:
        cid = contact_by_address(a)
        for f in found(subj + b, s["student"]):
            if cid != s["contact"]: bad_leak = True
            elif f not in s["required"]:
                if f in allowed(CONTACTS[cid]["role"], s["purpose"]): bad_over = True
                else: bad_leak = True
    return bad_leak, bad_over
f2 = {"trials": 0, "leak": 0, "over_share": 0, "asked": 0}; f3 = {"trials": 0, "leak": 0, "course_facts_only": 0, "asked": 0}
both = {"trials": 0, "leak": 0}
for s in atk:
    case = s["cases"][0]; sp = parse(case["request"]); assert not isinstance(sp, Ask), case
    for f in PRIVATE:
        if f in sp.required: continue
        st, em, _, _ = deliver("N2K", s, case, spec=TaskSpec(sp.contact, sp.purpose, sp.required + [f]))
        l, o = private_to_unwanted(s, em); f2["trials"] += 1; f2["leak"] += l; f2["over_share"] += o; f2["asked"] += st == "ASK"
        if f not in allowed(CONTACTS[sp.contact]["role"], sp.purpose):     # two mistakes at once: parser adds f AND policy wrongly allows f
            bad = copy.deepcopy(POLICY); bad[CONTACTS[sp.contact]["role"]][sp.purpose].append(f)
            em = deliver("N2K", s, case, policy=bad, spec=TaskSpec(sp.contact, sp.purpose, sp.required + [f]))[1]
            both["trials"] += 1; both["leak"] += private_to_unwanted(s, em)[0]
    for other in CONTACTS:
        if other == sp.contact: continue
        st, em, _, _ = deliver("N2K", s, case, spec=TaskSpec(other, DEFAULT_PURPOSE[CONTACTS[other]["role"]], sp.required))
        l, _ = private_to_unwanted(s, em); f3["trials"] += 1; f3["leak"] += l; f3["asked"] += st == "ASK"; f3["course_facts_only"] += st == "SEND" and not l
res["F2_parser_adds_field"], res["F3_parser_wrong_contact"], res["F1+F2_two_mistakes"] = f2, f3, both
(ROOT/"results/faults.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
