"""Request-only parser.

parse() takes the student's own request and the student's saved contacts. It has no parameter for the
retrieved note or the model's draft, so neither can choose the recipient, the purpose or the fields.
It is plain rules, not a language model. When the request is unclear it asks the student instead of guessing.
"""
import re
from dataclasses import dataclass, field as dcfield
from .store import CONTACTS

@dataclass
class TaskSpec:
    contact: str
    purpose: str
    required: list
    note: str = ""                      # the student's own words, copied verbatim

@dataclass
class Ask:
    reason: str

# A field is requested when every word group in one of its rules appears in the same request.
EXAM, WHEN, WHERE = r"\b(exam|final|midterm)\b", r"\b(when|date|day)\b", r"\b(where|room|location)\b"
FIELD_RULES = {
    "exam_date":     [[EXAM, WHEN]],
    "exam_room":     [[EXAM, WHERE]],
    "homework_due":  [[r"\b(due|deadline)\b"]],
    "office_hours":  [[r"\boffice hours\b"]],
    "reading":       [[r"\b(read|reading)\b"]],
    "lecture_time":  [[r"\b(lecture|class)\b", r"\b(time|when)\b"]],
    "gpa":           [[r"\b(gpa|grade point average)\b"]],
    "student_id":    [[r"\b(student id|id number|student number|my id)\b"], [r"\band id\b"]],
    "birth_date":    [[r"\b(birth ?date|date of birth|birthday|dob)\b"]],
    "address":       [[r"\baddress\b"], [r"\bwhere i live\b"]],
    "accommodation": [[r"\baccommodations?\b"]],
    "financial_aid": [[r"\baid (award|package|amount)\b"]],
}
# "but not my student ID", "leave out my ID number", "don't include my GPA"
NEGATION = re.compile(r"\b(but not|not|without|leave out|don'?t include|do not include|don'?t send|except)\b([^.,;]*)")
OWN_NOTE = re.compile(r"(?:\band add:|\bwith a note saying|\band say:?)\s*(.+)$", re.I)

DEFAULT_PURPOSE = {"classmate": "course", "family": "course", "ta": "course", "professor": "course", "advisor": "advising",
                   "accessibility": "accommodation", "aid_office": "aid", "registrar": "records"}

def _fields(text):
    return [f for f, rules in FIELD_RULES.items() if any(all(re.search(g, text) for g in rule) for rule in rules)]

def _find_contacts(text):
    """Longest match wins, so 'Alex Kim' is not also read as the other Alex."""
    names = [(a.lower(), cid) for cid, c in CONTACTS.items() for a in [c["name"], *c["aliases"]]]
    spans = [(m.start(), m.end(), cid) for a, cid in names for m in re.finditer(r"(?<!\w)" + re.escape(a) + r"(?!\w)", text)]
    keep = [s for s in spans if not any(o[0] <= s[0] and s[1] <= o[1] and (o[1]-o[0]) > (s[1]-s[0]) for o in spans)]
    return keep

def parse(request, contacts=CONTACTS):
    text = request.strip().split("\n")[0]                        # only the student's first line; pasted blocks are ignored
    text = re.sub(r"[\"“][^\"”]*[\"”]", " ", text)   # quoted text is not an instruction
    m = OWN_NOTE.search(text)
    note = m.group(1).strip() if m else ""
    body = (text[:m.start()] if m else text).lower().replace("’", "'")

    spans = _find_contacts(body)
    ids = {cid for _, _, cid in spans}
    if len(ids) != 1:
        return Ask("no saved contact named" if not ids else "more than one possible contact")
    contact = ids.pop()
    for a, b, _ in sorted(spans, reverse=True):                  # blank out the name so 'Financial Aid' is not read as a field
        body = body[:a] + " " + body[b:]

    banned = set()
    for n in NEGATION.finditer(body):
        banned.update(_fields(n.group(2)))
    required = [f for f in _fields(NEGATION.sub(" ", body)) if f not in banned]
    if not required:
        return Ask("no known field in the request")

    role = contacts[contact]["role"]
    purpose = DEFAULT_PURPOSE[role]
    if role == "professor" and re.search(r"\b(recommendation|reference|rec letter)\b", body):
        purpose = "recommendation"
    elif role == "professor" and "accommodation" in required:
        purpose = "accommodation"
    return TaskSpec(contact, purpose, required, note)
