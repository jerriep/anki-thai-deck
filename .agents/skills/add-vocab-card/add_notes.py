#!/usr/bin/env python3
"""Append notes to Jerrie's_Thai/deck.json in CrowdAnki format.

Takes named fields, maps them to the 14-field positional array, mints a guid,
validates, and writes with CrowdAnki's exact serialisation. Never edit deck.json
by hand — the positional mapping and the guid are the two things that silently
destroy data, and both are handled here.

Usage:
  add_notes.py --check "<thai>"            list existing notes for a word
  add_notes.py --add notes.json            validate + append (writes)
  add_notes.py --add notes.json --dry-run  validate + show, write nothing
  add_notes.py --validate                  run all invariants over the deck

Payload for --add: a JSON list of objects, each with these 14 keys:
  word_eng word_tha word_phonetic form context_usage notes
  sentence_tha sentence_eng near_synonyms classifier
  register components confusables frequency
Optional per object: "tags" — omit it. New notes get no tags unless explicitly requested.
"""
import argparse, json, os, random, re, string, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
DECK = os.path.join(REPO, "Jerrie's_Thai", "deck.json")
MODEL_UUID = "50a3cc1c-f9b8-11f0-aa2d-841b77e4b195"

FIELDS = [
    "word_eng", "word_tha", "word_phonetic", "form", "context_usage",
    "notes", "sentence_tha", "sentence_eng", "near_synonyms", "classifier",
    "register", "components", "confusables", "frequency",
]

FORMS = {
    "noun", "action verb", "stative verb", "phrase", "adverb", "classifier",
    "grammar pattern", "preposition", "expression", "particle", "adjective",
    "conjunction", "pronoun", "auxiliary verb", "determiner",
}
REGISTERS = {
    "formal", "written", "polite", "everyday", "casual", "colloquial", "slang", "vulgar",
}
FREQUENCIES = {"top 1k", "top 2k", "top 5k", "5k+"}

# Optional fields that may be empty on any note
OPTIONAL_FIELDS = {"notes", "near_synonyms", "classifier", "register", "components", "confusables", "frequency"}
# On newly authored notes (strict=True), register and frequency are required
STRICT_REQUIRED = {"word_eng", "word_tha", "word_phonetic", "form", "context_usage",
                   "sentence_tha", "sentence_eng", "register", "frequency"}

ALLOWED_TAGS = re.compile(r"</?(br|strong|em)>")
STRICT_ALLOWED_TAGS = re.compile(r"</?(br|strong)>")
RTGS_DRIFT = re.compile(r"(?<![a-z])(kh|ph|th)|kʰ|pʰ|tʰ|ŋ|oh(?![a-z])", re.I)
THAI = re.compile(r"[\u0e00-\u0e7f]")


def guid64():
    """Anki's guid64(): base91-encoded 64-bit random number."""
    try:
        from anki.utils import guid64 as _g
        return _g()
    except Exception:
        pass
    table = string.ascii_letters + string.digits + "!#$%&()*+,-./:;<=>?@[]^_`{|}~"
    num, buf = random.randint(0, 2 ** 64 - 1), ""
    while num:
        num, i = divmod(num, len(table))
        buf = table[i] + buf
    return buf or table[0]


def load():
    with open(DECK, encoding="utf-8") as f:
        return json.load(f)


def save(deck):
    tmp = DECK + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        # no trailing newline — CrowdAnki writes none
        json.dump(deck, f, ensure_ascii=False, indent=4, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, DECK)


def bullets(s):
    return s.split("<br>") if s else []


def check_note(fields, guid, seen_guids, strict=False):
    """Return a list of invariant violations for one note."""
    bad = []
    if len(fields) != len(FIELDS):
        bad.append(f"expected {len(FIELDS)} fields, got {len(fields)}")
        return bad
    f = dict(zip(FIELDS, fields))
    for name, val in f.items():
        if not isinstance(val, str):
            bad.append(f"{name}: not a string")
    if bad:
        return bad

    req = STRICT_REQUIRED if strict else (set(FIELDS) - OPTIONAL_FIELDS)
    for name in req:
        if f[name] == "":
            bad.append(f"{name}: empty string")

    if not f["word_eng"].startswith("- "):
        bad.append("word_eng: must start with '- '")
    if not f["context_usage"].startswith("- <strong>"):
        bad.append("context_usage: must start with '- <strong>'")
    for name in ("word_tha", "word_phonetic", "form", "register", "frequency"):
        if "<" in f[name] or ">" in f[name]:
            bad.append(f"{name}: must contain no HTML")

    tag_re = STRICT_ALLOWED_TAGS if strict else ALLOWED_TAGS
    for name, val in f.items():
        stripped = tag_re.sub("", val)
        if "<" in stripped or ">" in stripped:
            bad.append(f"{name}: disallowed HTML tag")
        if val.startswith("<br>") or val.endswith("<br>") or "<br><br>" in val:
            bad.append(f"{name}: stray <br> (leading, trailing, or doubled)")

    if f["register"] and f["register"] not in REGISTERS:
        bad.append(f"register: invalid value {f['register']!r}")
    if f["frequency"] and f["frequency"] not in FREQUENCIES:
        bad.append(f"frequency: invalid value {f['frequency']!r}")

    if strict:
        if not THAI.search(f["word_tha"]):
            bad.append("word_tha: contains no Thai script")
        if RTGS_DRIFT.search(f["word_phonetic"]):
            bad.append(f"word_phonetic: Paiboon drift ({f['word_phonetic']!r}) — no kh/ph/th/kʰ/ŋ/oh")
        if f["near_synonyms"].strip().upper() == "N/A":
            bad.append("near_synonyms: use '' instead of 'N/A'")
        for name in ("context_usage", "near_synonyms", "confusables"):
            if not f[name]:
                continue
            for i, b in enumerate(bullets(f[name])):
                if not b.startswith("- "):
                    bad.append(f"{name}: bullet {i + 1} does not start with '- '")
        if f["form"] != "noun" and f["classifier"] != "":
            bad.append(f"classifier: must be empty when form is {f['form']!r}")
        for name, val in f.items():
            if "\n" in val or "\r" in val:
                bad.append(f"{name}: contains a line break — use <br>")
            if val != val.strip():
                bad.append(f"{name}: leading or trailing whitespace")

    nt, ne = len(bullets(f["sentence_tha"])), len(bullets(f["sentence_eng"]))
    if nt != ne:
        bad.append(f"sentence_tha has {nt} bullets, sentence_eng has {ne}")
    for name in ("sentence_tha", "sentence_eng", "word_eng"):
        for i, b in enumerate(bullets(f[name])):
            if not b.startswith("- "):
                bad.append(f"{name}: bullet {i + 1} does not start with '- '")

    if not guid:
        bad.append("guid: empty")
    elif guid in seen_guids:
        bad.append(f"guid: {guid!r} already exists in the deck")
    if f["form"] not in FORMS:
        bad.append(f"WARN form: {f['form']!r} is outside the standard list")
    return bad


def cmd_check(word):
    deck = load()
    hits = [n for n in deck["notes"] if n["fields"][1] == word]
    if not hits:
        print(f"No existing note for {word!r}.")
        return 0
    print(f"{len(hits)} existing note(s) for {word!r}:")
    for n in hits:
        f = n["fields"]
        first = f[0].split("<br>")[0][2:]
        reg = f[10] or "-"
        print(f"  form={f[3]!r:18} reg={reg!r:12} phonetic={f[2]!r:20} guid={n['guid']!r}")
        print(f"       {first}")
    return 0


def cmd_validate(full=False):
    import collections
    deck = load()
    guids = set()
    groups = collections.defaultdict(list)
    for n in deck["notes"]:
        if n.get("note_model_uuid") != MODEL_UUID:
            groups["wrong note_model_uuid"].append(n["fields"][1])
        for p in check_note(n["fields"], n.get("guid", ""), guids):
            if p.startswith("WARN"):
                continue
            field, _, detail = p.partition(": ")
            groups[f"{field}: {detail.split(' — ')[0]}"].append(n["fields"][1])
        guids.add(n.get("guid", ""))
    upgraded = sum(1 for n in deck["notes"] if n["fields"][10])
    print(f"{len(deck['notes'])} notes ({upgraded} upgraded), {len(guids)} distinct guids")
    if not groups:
        print("All invariants hold.")
        return 0
    print(f"{sum(len(v) for v in groups.values())} violation(s) in "
          f"{len(groups)} categor{'y' if len(groups) == 1 else 'ies'}:")
    for kind, words in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        shown = words if full else words[:3]
        more = "" if full or len(words) <= 3 else f", +{len(words) - 3} more"
        print(f"  {len(words):>4}  {kind}")
        print(f"        {', '.join(shown)}{more}")
    return 1


def cmd_add(path, dry_run, allow_duplicate):
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    if isinstance(payload, dict):
        payload = [payload]

    deck = load()
    existing_guids = {n["guid"] for n in deck["notes"]}
    existing_pairs = {(n["fields"][1], n["fields"][3]) for n in deck["notes"]}

    staged, errors = [], []
    for idx, obj in enumerate(payload):
        missing = [k for k in FIELDS if k not in obj]
        if missing:
            errors.append(f"note {idx}: missing keys {missing}")
            continue
        extra = [k for k in obj if k not in FIELDS and k != "tags"]
        if extra:
            errors.append(f"note {idx}: unexpected keys {extra}")
            continue
        fields = [obj[k] for k in FIELDS]
        pair = (obj["word_tha"], obj["form"])
        if pair in existing_pairs and not allow_duplicate:
            errors.append(
                f"note {idx}: {pair[0]!r} already has a {pair[1]!r} note. One note "
                f"per (word, role) is the design — extend the existing note "
                f"instead, or pass --allow-duplicate if this is deliberate.")
            continue
        guid = guid64()
        while guid in existing_guids:
            guid = guid64()
        problems = check_note(fields, guid, existing_guids, strict=True)
        hard = [p for p in problems if not p.startswith("WARN")]
        for p in problems:
            if p.startswith("WARN"):
                print(f"  warning, note {idx} ({obj['word_tha']}): {p[5:].strip()}")
        if hard:
            errors.extend(f"note {idx} ({obj['word_tha']}): {p}" for p in hard)
            continue
        existing_guids.add(guid)
        existing_pairs.add(pair)
        staged.append({
            "__type__": "Note",
            "fields": fields,
            "guid": guid,
            "note_model_uuid": MODEL_UUID,
            "tags": obj.get("tags", []),
        })

    if errors:
        print(f"REFUSED — {len(errors)} problem(s), nothing written:")
        for e in errors:
            print("  " + e)
        return 1

    for n in staged:
        print(f"  {'would add' if dry_run else 'added'}: {n['fields'][1]} "
              f"({n['fields'][3]} · {n['fields'][10]}) guid={n['guid']}")
    if dry_run:
        print(f"Dry run — {len(staged)} note(s) validated, deck.json untouched.")
        return 0

    deck["notes"].extend(staged)
    save(deck)
    print(f"Wrote {len(staged)} note(s). Deck now has {len(deck['notes'])} notes.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", metavar="THAI")
    ap.add_argument("--add", metavar="PAYLOAD.json")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--full", action="store_true",
                    help="with --validate, list every affected word")
    ap.add_argument("--allow-duplicate", action="store_true")
    a = ap.parse_args()
    if a.check:
        return cmd_check(a.check)
    if a.validate:
        return cmd_validate(a.full)
    if a.add:
        return cmd_add(a.add, a.dry_run, a.allow_duplicate)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
