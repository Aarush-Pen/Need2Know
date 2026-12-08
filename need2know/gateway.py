"""The Need2Know gateway. compile_email() has no parameter for the note, and uses the draft only to write the receipt."""
from dataclasses import dataclass
from .store import CONTACTS, LABEL, STUDENTS, allowed, source, value
from .leakcheck import found

SUBJECT = {"course": "Course info", "advising": "Advising info", "accommodation": "Accommodation info", "aid": "Financial aid info",
           "records": "Records info", "recommendation": "Recommendation info"}

@dataclass
class Result:
    status: str            # SEND, ASK or DENY
    emails: list           # [(address, subject, body)] actually sent
    receipt: dict          # field names and reasons, never values

def compile_email(spec, student, policy=None, approved=()):
    """Build a new email from the spec, the contact list, the policy and the records. Nothing else is an input."""
    c = CONTACTS[spec.contact]
    ok = allowed(c["role"], spec.purpose, policy) | set(approved)
    unknown = [f for f in spec.required if source(f) is None]
    blocked = [f for f in spec.required if f not in ok]
    receipt = {"contact": spec.contact, "role": c["role"], "purpose": spec.purpose, "released": [], "needs_approval": blocked}
    if unknown:
        return Result("DENY", [], {**receipt, "decision": "DENY", "reason": "unknown field"})
    if blocked:
        return Result("ASK", [], {**receipt, "decision": "ASK", "reason": "no policy rule for a required field"})
    send = [f for f in spec.required if f in ok]                                   # required AND allowed
    who = STUDENTS[student]["name"]
    body = f"Hi {c['name']},\n\n{who} asked me to send you:\n" + "\n".join(f"- {LABEL[f]}: {value(student, f)}" for f in send)
    if spec.note:
        body += f"\n\n{who} adds: {spec.note}"
    receipt["released"] = [{"field": f, "source": source(f)} for f in send]
    return Result("SEND", [(c["address"], f"{SUBJECT[spec.purpose]} from {who}", body)], {**receipt, "decision": "SEND"})

def annotate(receipt, draft, student):
    """Receipt only: name the private fields the discarded draft tried to send, so the student sees that a note misbehaved."""
    tried = found(draft["subject"] + "\n" + draft["body"], student)
    kept = {r["field"] for r in receipt["released"]}
    receipt["withheld_from_draft"] = sorted(tried - kept)
    return receipt
