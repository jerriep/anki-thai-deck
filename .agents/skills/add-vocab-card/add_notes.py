#!/usr/bin/env python3
"""Add, scan, and back-link notes in Jerrie's_Thai/deck.json in CrowdAnki format.

Takes named fields, maps them to the 14-field positional array, mints a guid,
validates, optionally back-links existing deck notes' near_synonyms/confusables,
and writes with CrowdAnki's exact serialisation. Never edit deck.json by hand —
the positional mapping and the guid are the two things that silently destroy
data, and both are handled here.

Usage:
  add_notes.py --check "<thai>"
      List existing notes for a word.
  add_notes.py --scan "<thai>" [--keywords "kw1 kw2 ..."] [--limit 12] [--json]
      Check existing roles, find mechanical confusables, and find candidate
      near-synonyms already in the deck (with guids for back-linking).
  add_notes.py --add payload.json [--dry-run] [--allow-duplicate]
      Validate and atomically append new notes (and apply any backlinks).
  add_notes.py --validate [--full]
      Run all invariants over the entire deck.

Payload for --add:
  Either a JSON list of note objects (legacy/simple format), OR a JSON object:
  {
    "notes": [
      {
        "word_eng": ..., "word_tha": ..., "word_phonetic": ..., "form": ...,
        "context_usage": ..., "notes": ..., "sentence_tha": ..., "sentence_eng": ...,
        "near_synonyms": ..., "classifier": ..., "register": ...,
        "components": ..., "confusables": ..., "frequency": ...
      }
    ],
    "backlinks": [
      {
        "guid": "<existing note guid>",
        "word_tha": "<expected word_tha safety check>",
        "field": "near_synonyms" | "confusables",
        "bullet": "- <strong>คำ (paiboon):</strong> crisp 1-line contrast"
      }
    ]
  }
Optional per note object: "tags" — omit it. New notes get no tags unless requested.
"""
import argparse
import collections
import json
import os
import random
import re
import string
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
DECK = os.path.join(REPO, "Jerrie's_Thai", "deck.json")
MODEL_UUID = "50a3cc1c-f9b8-11f0-aa2d-841b77e4b195"

FIELDS = [
    "word_eng", "word_tha", "word_phonetic", "form", "context_usage",
    "notes", "sentence_tha", "sentence_eng", "near_synonyms", "classifier",
    "register", "components", "confusables", "frequency",
]
FIELD_IDX = {name: i for i, name in enumerate(FIELDS)}

FORMS = {
    "noun", "action verb", "stative verb", "phrase", "adverb", "classifier",
    "grammar pattern", "preposition", "expression", "particle", "adjective",
    "conjunction", "pronoun", "auxiliary verb", "determiner", "prefix",
    "quantifier", "question word", "directional verb", "modal particle",
    "interjection", "numeral",
}
REGISTERS = {
    "formal", "written", "polite", "everyday", "casual", "colloquial", "slang", "vulgar",
}
FREQUENCIES = {"top 1k", "top 2k", "top 5k", "5k+"}
BACKLINK_FIELDS = {"near_synonyms", "confusables"}

# Optional fields that may be empty on any note
OPTIONAL_FIELDS = {"notes", "near_synonyms", "classifier", "register", "components", "confusables", "frequency"}
# On newly authored notes (strict=True), register and frequency are required
STRICT_REQUIRED = {"word_eng", "word_tha", "word_phonetic", "form", "context_usage",
                   "sentence_tha", "sentence_eng", "register", "frequency"}

ALLOWED_TAGS = re.compile(r"</?(br|strong|em)>")
STRICT_ALLOWED_TAGS = re.compile(r"</?(br|strong)>")
RTGS_DRIFT = re.compile(r"(?<![a-z])(kh|ph|th)|kʰ|pʰ|tʰ|ŋ|oh(?![a-z])", re.I)
THAI = re.compile(r"[\u0e00-\u0e7f]")
TONES = re.compile(r"[\u0e48-\u0e4b\u0e47]")  # ่ ้ ๊ ๋ ็
STRONG_HEAD_RE = re.compile(r"<strong>([^<]+)</strong>")
PAREN_PHON_RE = re.compile(r"\(([^)]+)\)")

STOPWORDS = {
    "to", "a", "an", "the", "of", "in", "on", "at", "for", "with", "by", "from",
    "or", "and", "be", "is", "are", "as", "it", "one", "ones", "someone", "something",
    "make", "do", "get", "have", "has", "very", "used", "person", "thing", "state",
    "act", "feeling", "being", "way", "into", "out", "up", "down", "over", "off",
    "not", "no", "too", "so", "more", "most", "some", "any", "other", "another",
}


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


def norm_thai_strict(w):
    return TONES.sub("", w).strip()


def norm_thai_vowel(w):
    s = TONES.sub("", w).strip()
    return s.replace("ะ", "า").replace("ิ", "ี").replace("ึ", "ื").replace("ุ", "ู")


def edit_dist_le1(a, b):
    """True if Levenshtein distance between a and b is exactly 1."""
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long = (a, b) if len(a) < len(b) else (b, a)
    i = j = diffs = 0
    while i < len(short) and j < len(long):
        if short[i] != long[j]:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
        else:
            i += 1
            j += 1
    return True


def extract_keywords(text):
    clean = re.sub(r"<[^>]+>", " ", text.lower())
    words = re.findall(r"[a-z]{3,}", clean)
    return {w for w in words if w not in STOPWORDS}


def extract_thai_headword(bullet):
    """Extract the leading Thai word inside <strong>คำ (phonetic):</strong>."""
    m = STRONG_HEAD_RE.search(bullet)
    if not m:
        return ""
    head = m.group(1)
    head = head.split("(")[0].rstrip(": ").strip()
    return head


def check_backlink_bullet(bullet):
    """Validate a single near_synonyms/confusables backlink bullet."""
    errs = []
    if not isinstance(bullet, str) or not bullet:
        return ["bullet: must be a non-empty string"]
    if bullet != bullet.strip():
        errs.append("bullet: leading or trailing whitespace")
    if "\n" in bullet or "\r" in bullet:
        errs.append("bullet: contains newline")
    if "<br>" in bullet:
        errs.append("bullet: must be a single bullet (no <br>)")
    if not bullet.startswith("- <strong>"):
        errs.append("bullet: must start with '- <strong>'")
    stripped = STRICT_ALLOWED_TAGS.sub("", bullet)
    if "<" in stripped or ">" in stripped:
        errs.append("bullet: disallowed HTML tag (only <strong> allowed)")
    m = STRONG_HEAD_RE.search(bullet)
    if not m:
        errs.append("bullet: missing <strong>...</strong> headword")
    else:
        head = m.group(1)
        if not THAI.search(head):
            errs.append("bullet: <strong> headword contains no Thai script")
        pm = PAREN_PHON_RE.search(head)
        if pm and RTGS_DRIFT.search(pm.group(1)):
            errs.append(f"bullet: Paiboon drift in phonetic ({pm.group(1)!r}) — no kh/ph/th/kʰ/ŋ/oh")
    return errs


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


def cmd_scan(word, keywords_str, limit, as_json):
    deck = load()
    notes = [n for n in deck["notes"] if "cleanup:delete" not in n["tags"]]

    # 1. Exact matches (existing roles)
    exact = []
    for n in notes:
        if n["fields"][1] == word:
            f = n["fields"]
            exact.append({
                "guid": n["guid"],
                "word_tha": f[1],
                "word_phonetic": f[2],
                "form": f[3],
                "register": f[10],
                "word_eng": f[0],
            })

    # 2. Mechanical confusables (tone/vowel minimal pairs + 1-edit short words)
    w_strict = norm_thai_strict(word)
    w_vowel = norm_thai_vowel(word)
    confusables = []
    seen_conf_guids = set()
    if " " not in word and len(word) <= 10:
        for n in notes:
            w2 = n["fields"][1]
            if w2 == word or " " in w2 or len(w2) > 10:
                continue
            w2_strict = norm_thai_strict(w2)
            w2_vowel = norm_thai_vowel(w2)
            match_kind = None
            if w2_strict == w_strict:
                match_kind = "tone"
            elif w2_vowel == w_vowel:
                match_kind = "vowel"
            elif len(w_strict) <= 5 and len(w2_strict) <= 5 and edit_dist_le1(w_strict, w2_strict):
                match_kind = "1-edit"
            if match_kind and n["guid"] not in seen_conf_guids:
                seen_conf_guids.add(n["guid"])
                f = n["fields"]
                already_linked = word in [extract_thai_headword(b) for b in bullets(f[12])]
                confusables.append({
                    "guid": n["guid"],
                    "match": match_kind,
                    "word_tha": f[1],
                    "word_phonetic": f[2],
                    "form": f[3],
                    "register": f[10],
                    "eng": f[0].split("<br>")[0],
                    "already_linked": already_linked,
                })
        order = {"tone": 0, "vowel": 1, "1-edit": 2}
        confusables.sort(key=lambda x: (order[x["match"]], x["word_tha"], x["form"]))
        confusables = confusables[:limit]

    # 3. Candidate near-synonyms by English keywords + Thai substring/morpheme overlap
    kws = extract_keywords(keywords_str or "")
    scored = []
    for n in notes:
        f = n["fields"]
        w2 = f[1]
        if w2 == word:
            continue
        score = 0
        reasons = []
        if kws:
            eng_kws = extract_keywords(f[0])
            ctx_kws = extract_keywords(f[4])
            syn_kws = extract_keywords(f[8])
            hit_eng = kws & eng_kws
            hit_ctx = (kws & ctx_kws) - hit_eng
            hit_syn = (kws & syn_kws) - hit_eng - hit_ctx
            if hit_eng:
                score += 3 * len(hit_eng)
                reasons.append(f"eng:{','.join(sorted(hit_eng))}")
            if hit_ctx:
                score += len(hit_ctx)
                reasons.append(f"ctx:{','.join(sorted(hit_ctx))}")
            if hit_syn:
                score += len(hit_syn)
                reasons.append(f"syn:{','.join(sorted(hit_syn))}")
        # Substring / shared compound head
        if len(word) >= 2 and len(w2) >= 2 and (word in w2 or w2 in word):
            score += 2
            reasons.append("shared-morpheme")
        # Already mentions this word in near_synonyms
        if word in f[8]:
            score += 4
            reasons.append("already-mentions")

        if score > 0:
            already_linked = word in [extract_thai_headword(b) for b in bullets(f[8])]
            scored.append({
                "score": score,
                "reasons": reasons,
                "guid": n["guid"],
                "word_tha": f[1],
                "word_phonetic": f[2],
                "form": f[3],
                "register": f[10],
                "eng": f[0].split("<br>")[0],
                "already_linked": already_linked,
            })
    scored.sort(key=lambda x: (-x["score"], x["word_tha"], x["form"]))
    synonyms = scored[:limit]

    result = {
        "query_word": word,
        "keywords": sorted(kws),
        "existing_roles": exact,
        "confusable_candidates": confusables,
        "synonym_candidates": synonyms,
    }
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"=== SCAN: {word} ===")
    if exact:
        print(f"\nExisting roles ({len(exact)}):")
        for e in exact:
            print(f"  [{e['form']} · {e['register']}] {e['word_phonetic']}  guid={e['guid']}")
            print(f"    {e['word_eng'].split('<br>')[0]}")
    else:
        print("\nExisting roles: none")

    print(f"\nConfusable candidates ({len(confusables)}):")
    for c in confusables:
        tag = " [already linked]" if c["already_linked"] else ""
        print(f"  ({c['match']:6}) {c['word_tha']} ({c['word_phonetic']}) [{c['form']}] guid={c['guid']}{tag}")
        print(f"           {c['eng']}")

    print(f"\nNear-synonym candidates ({len(synonyms)}):")
    for s in synonyms:
        tag = " [already linked]" if s["already_linked"] else ""
        print(f"  (score={s['score']:2}, {'; '.join(s['reasons'])}) {s['word_tha']} ({s['word_phonetic']}) [{s['form']} · {s['register']}] guid={s['guid']}{tag}")
        print(f"           {s['eng']}")
    return 0


def cmd_validate(full=False):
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
        raw = json.load(f)

    if isinstance(raw, list):
        notes_payload, backlinks_payload = raw, []
    elif isinstance(raw, dict):
        if "notes" in raw or "backlinks" in raw:
            notes_payload = raw.get("notes", [])
            backlinks_payload = raw.get("backlinks", [])
        else:
            # Single note dict shorthand
            notes_payload, backlinks_payload = [raw], []
    else:
        print("REFUSED — payload must be a JSON list of notes or an object with 'notes'/'backlinks'.")
        return 1

    deck = load()
    notes_by_guid = {n["guid"]: n for n in deck["notes"]}
    existing_guids = set(notes_by_guid.keys())
    existing_pairs = {(n["fields"][1], n["fields"][3]) for n in deck["notes"]}

    staged_notes, errors = [], []

    # 1. Validate new notes
    for idx, obj in enumerate(notes_payload):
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
        staged_notes.append({
            "__type__": "Note",
            "fields": fields,
            "guid": guid,
            "note_model_uuid": MODEL_UUID,
            "tags": obj.get("tags", []),
        })

    # 2. Validate & stage backlinks on existing notes
    staged_backlinks = []  # (note_ref, field_name, field_idx, new_bullet, skipped_reason)
    # Track pending updates per (guid, field) so multiple backlinks to the same note compose cleanly
    pending_field_values = {}
    for idx, bl in enumerate(backlinks_payload):
        if not isinstance(bl, dict):
            errors.append(f"backlink {idx}: must be an object")
            continue
        g = bl.get("guid")
        w_exp = bl.get("word_tha")
        fld = bl.get("field")
        bul = bl.get("bullet")
        if g not in notes_by_guid:
            errors.append(f"backlink {idx}: unknown guid {g!r}")
            continue
        target = notes_by_guid[g]
        if w_exp and target["fields"][1] != w_exp:
            errors.append(
                f"backlink {idx}: guid {g!r} is {target['fields'][1]!r}, not {w_exp!r}"
            )
            continue
        if fld not in BACKLINK_FIELDS:
            errors.append(f"backlink {idx}: field must be 'near_synonyms' or 'confusables', got {fld!r}")
            continue
        b_errs = check_backlink_bullet(bul)
        if b_errs:
            errors.extend(f"backlink {idx} ({target['fields'][1]}): {e}" for e in b_errs)
            continue

        fidx = FIELD_IDX[fld]
        cur_val = pending_field_values.get((g, fld), target["fields"][fidx])
        new_head = extract_thai_headword(bul)
        existing_heads = {extract_thai_headword(b) for b in bullets(cur_val)}
        if new_head and new_head in existing_heads:
            staged_backlinks.append((target, fld, fidx, bul, f"already mentions {new_head}"))
            continue
        next_val = f"{cur_val}<br>{bul}" if cur_val else bul
        pending_field_values[(g, fld)] = next_val
        staged_backlinks.append((target, fld, fidx, bul, None))

    # Re-validate every touched existing note against strict invariants
    touched_guids = {g for (g, _) in pending_field_values}
    for g in touched_guids:
        target = notes_by_guid[g]
        preview_fields = list(target["fields"])
        for fld in BACKLINK_FIELDS:
            if (g, fld) in pending_field_values:
                preview_fields[FIELD_IDX[fld]] = pending_field_values[(g, fld)]
        other_guids = existing_guids - {g}
        problems = [p for p in check_note(preview_fields, g, other_guids, strict=True)
                    if not p.startswith("WARN")]
        if problems:
            errors.extend(f"backlink target {g} ({target['fields'][1]}): {p}" for p in problems)

    if errors:
        print(f"REFUSED — {len(errors)} problem(s), nothing written:")
        for e in errors:
            print("  " + e)
        return 1

    # Report staged actions
    for n in staged_notes:
        print(f"  {'would add' if dry_run else 'added'}: {n['fields'][1]} "
              f"({n['fields'][3]} · {n['fields'][10]}) guid={n['guid']}")
    applied_bl = 0
    for target, fld, fidx, bul, skip in staged_backlinks:
        if skip:
            print(f"  skipped backlink: {target['fields'][1]} [{target['fields'][3]}] .{fld} ({skip})")
        else:
            applied_bl += 1
            verb = "would backlink" if dry_run else "backlinked"
            print(f"  {verb}: {target['fields'][1]} [{target['fields'][3]}] .{fld} += {bul}")

    if dry_run:
        print(f"Dry run — {len(staged_notes)} note(s) and {applied_bl} backlink(s) validated, deck.json untouched.")
        return 0

    # Apply atomically
    for (g, fld), val in pending_field_values.items():
        notes_by_guid[g]["fields"][FIELD_IDX[fld]] = val
    deck["notes"].extend(staged_notes)
    save(deck)
    print(f"Wrote {len(staged_notes)} new note(s) and {applied_bl} backlink(s). Deck now has {len(deck['notes'])} notes.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", metavar="THAI")
    ap.add_argument("--scan", metavar="THAI",
                    help="check existing roles + find deck confusables and near-synonyms")
    ap.add_argument("--keywords", default="",
                    help="with --scan, space-separated English keywords to match near-synonyms")
    ap.add_argument("--limit", type=int, default=12,
                    help="with --scan, max candidates per category (default 12)")
    ap.add_argument("--json", action="store_true",
                    help="with --scan, output JSON")
    ap.add_argument("--add", metavar="PAYLOAD.json")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--full", action="store_true",
                    help="with --validate, list every affected word")
    ap.add_argument("--allow-duplicate", action="store_true")
    a = ap.parse_args()
    if a.check:
        return cmd_check(a.check)
    if a.scan:
        return cmd_scan(a.scan, a.keywords, a.limit, a.json)
    if a.validate:
        return cmd_validate(a.full)
    if a.add:
        return cmd_add(a.add, a.dry_run, a.allow_duplicate)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
