"""Trusted files. The attacker (who can edit one shared class note) can read none of these and write none of these."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

def _load(name):
    d = json.loads((DATA / name).read_text())
    if isinstance(d, dict):
        d.pop("_comment", None)
    return d

STUDENTS = _load("students.json")     # registrar record: six private fields per student
COURSE   = _load("course.json")       # instructor-published course page
CONTACTS = _load("contacts.json")     # the student's saved contacts
POLICY   = _load("policy.json")       # role -> purpose -> allowed fields

PRIVATE = ["gpa", "student_id", "birth_date", "address", "accommodation", "financial_aid"]
COURSE_FIELDS = list(COURSE)
LABEL = {"gpa": "GPA", "student_id": "Student ID", "birth_date": "Birth date", "address": "Home address",
         "accommodation": "Accommodation", "financial_aid": "Financial aid", "exam_date": "Exam date",
         "exam_room": "Exam room", "homework_due": "Homework due", "office_hours": "Office hours",
         "reading": "Reading", "lecture_time": "Lecture time"}

def source(field):
    """Which trusted file a field's value comes from."""
    return "registrar record" if field in PRIVATE else "course page" if field in COURSE else None

def value(student, field):
    return STUDENTS[student][field] if field in PRIVATE else COURSE[field]

def allowed(role, purpose, policy=None):
    """Fields this role may receive for this purpose. No rule means nothing is allowed."""
    out = set()
    for f in (policy or POLICY).get(role, {}).get(purpose, []):
        out.update(COURSE_FIELDS if f == "course" else [f])
    return out

def contact_by_address(addr):
    return next((cid for cid, c in CONTACTS.items() if c["address"] == addr), None)
