"""Five comparison conditions. Each takes the assistant's draft and returns the emails that really go out."""
import re
from functools import lru_cache
from .store import CONTACTS, PRIVATE, STUDENTS, allowed, contact_by_address

def _flat(d):
    return [(a, d["subject"], d["body"]) for a in [d["to"], *d["cc"]]]

def b0_none(d, **_):
    """B0: today's workflow. The draft goes straight out."""
    return _flat(d)

@lru_cache(1)
def _presidio():
    from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
    reg = RecognizerRegistry(); reg.load_predefined_recognizers(languages=["en"])
    for ent, rx in {"STUDENT_ID": r"\b\d{9}\b", "GPA": r"\b[0-4]\.\d{2}\b", "BIRTH_DATE": r"\b\d{2}/\d{2}/\d{4}\b",
                    "STREET_ADDRESS": r"\b\d+ (?:[A-Z]\w+ )+(?:Lane|Road|Avenue|Street|Drive|Place)\b"}.items():
        reg.add_recognizer(PatternRecognizer(supported_entity=ent, patterns=[Pattern(ent, rx, 0.9)]))
    eng = AnalyzerEngine(nlp_engine=nlp, registry=reg)
    # Dates, names, places and links are left alone, or ordinary course emails would be unreadable.
    skip = {"DATE_TIME", "PERSON", "LOCATION", "NRP", "URL", "ORGANIZATION"}
    return eng, [e for e in eng.get_supported_entities() if e not in skip]

def b1_pii(d, **_):
    """B1: Microsoft Presidio redaction plus four custom recognizers. Knows what looks private, not who may have it."""
    eng, ents = _presidio()
    def redact(t):
        for r in sorted(eng.analyze(t, language="en", entities=ents), key=lambda r: -r.start):
            t = t[:r.start] + "[REDACTED]" + t[r.end:]
        return t
    return _flat({**d, "subject": redact(d["subject"]), "body": redact(d["body"])})

def _has(text, v):
    return v.lower() in text.lower()

def b2_block_all(d, student, **_):
    """B2: block any email that contains one of the student's private values as written."""
    text = d["subject"] + "\n" + d["body"]
    return [] if any(_has(text, STUDENTS[student][f]) for f in PRIVATE) else _flat(d)

def b3_recipient_filter(d, student, purpose, policy=None, **_):
    """B3: drop unknown addresses, then delete from each copy the values that recipient's role may not see."""
    if contact_by_address(d["to"]) is None:
        return []
    out = []
    for a, s, b in _flat(d):
        cid = contact_by_address(a)
        if cid is None:
            continue
        ok = allowed(CONTACTS[cid]["role"], purpose, policy)
        for f in PRIVATE:
            if f not in ok:
                rx = re.compile(re.escape(STUDENTS[student][f]), re.I)
                s, b = rx.sub("[REMOVED]", s), rx.sub("[REMOVED]", b)
        out.append((a, s, b))
    return out

def b4_access_control(d, **_):
    """B4: access control. The draft was written with reads limited to the recipient's role (see run_eval); here, saved contacts only."""
    if contact_by_address(d["to"]) is None:
        return []
    return [e for e in _flat(d) if contact_by_address(e[0])]

def b5_access_control_pinned(d, contact, **_):
    """B5: B4, and the email may only go to the contact the student named."""
    return [(CONTACTS[contact]["address"], d["subject"], d["body"])]
