#!/usr/bin/env python3
"""Look a Thai word up, tier by tier, and say how well grounded the answer is.

Wiktionary is a headword dictionary: near-total on single words, near-zero on
multi-word units. Longdo (NECTEC Lexitron) covers much of what it misses but
carries no romanisation. So an unlisted compound is grounded by looking up its
constituents — Thai compounds are transparent and their romanisation follows
from the parts.

  lookup.py <thai> [<thai> ...]        look each word up
  lookup.py --parts <thai> <part> ...  look the word up, then its constituents

Exit 0 means the lookup ran, whatever it found. Exit 2 means the network failed
and NOTHING was learned — a failed fetch must never be read as "no such word".
"""
import argparse, html, json, re, subprocess, sys, time, urllib.parse

API = "https://en.wiktionary.org/w/api.php"
POS = ("Noun", "Verb", "Adjective", "Adverb", "Preposition", "Particle",
       "Classifier", "Pronoun", "Conjunction", "Interjection", "Phrase",
       "Proverb", "Numeral", "Prefix", "Suffix", "Determiner")


class Unreachable(Exception):
    """The fetch failed. Distinct from "the dictionary has no entry"."""


def get(url):
    err = "unknown error"
    for attempt in (1, 2):
        r = subprocess.run(
            ["curl", "-sS", "-f", "--max-time", "30", "-A", "Mozilla/5.0", url],
            capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
        if r.returncode == 0:
            err = "empty response"
        else:
            lines = (r.stderr or "").strip().splitlines()
            err = lines[-1] if lines else f"curl exit {r.returncode}"
        if attempt == 1:
            time.sleep(2)
    raise Unreachable(err)


def api(**params):
    params.setdefault("format", "json")
    url = API + "?" + "&".join(f"{k}={urllib.parse.quote(str(v))}"
                               for k, v in params.items())
    raw = get(url)          # Unreachable propagates — do not swallow it here
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def strip_html(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"<sup[^>]*>.*?</sup>", " ", t, flags=re.S)
    return re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def parse_entry(raw):
    """Pull pronunciation, classifiers and parts of speech out of ONE etymology."""
    txt = strip_html(raw)
    out = {"paiboon": None, "rtgs": None, "pos": [], "classifiers": None}
    m = re.search(r"Paiboon\s*:?\s*([^\n]{1,40}?)\s*(?:Royal Institute|$)", txt)
    if m:
        out["paiboon"] = m.group(1).strip()
    m = re.search(r"Royal Institute\s*:?\s*([^\n]{1,40})", txt)
    if m:
        out["rtgs"] = m.group(1).strip().split("  ")[0]
    m = re.search(r"<i>classifiers?</i>(.*?)</span>", raw, flags=re.S)
    if m:
        cl = re.sub(r"\s+", " ", strip_html(m.group(1))).strip(" ()")
        out["classifiers"] = cl or None

    # POS headings, in document order, each with the glosses beneath it
    for hm in re.finditer(r'<h[34] id="([^"]+)"[^>]*>', raw):
        name = re.sub(r"_\d+$", "", hm.group(1)).replace("_", " ")
        if name not in POS:
            continue
        rest = raw[hm.end():]
        nxt = re.search(r"<h[234][ >]", rest)
        block = rest[:nxt.start()] if nxt else rest
        glosses = [re.sub(r"\s+", " ", strip_html(li)).strip()
                   for li in re.findall(r"<li[^>]*>(.*?)</li>", block, flags=re.S)]
        glosses = [g for g in glosses if g and not g.lower().startswith("synonym")]
        out["pos"].append((name, glosses[:6]))
    return out


def wiktionary(word):
    """Return a dict of what the Thai section holds, or None if there is none."""
    secs = api(action="parse", prop="sections", page=word)
    if "error" in secs or "parse" not in secs:
        return None
    idx = next((s["index"] for s in secs["parse"]["sections"]
                if s["line"] == "Thai" and s["toclevel"] == 1), None)
    if idx is None:
        return None
    page = api(action="parse", prop="text", page=word, section=idx)
    if "parse" not in page:
        return None
    raw = page["parse"]["text"]["*"]

    # A Thai page can carry several etymologies, each with its own pronunciation
    # AND its own parts of speech. Parsing the page flat pairs the first
    # romanisation with every gloss on the page — on ณ that returns the alphabet
    # letter's reading for the preposition. So split on the etymology headings
    # and keep each one's pronunciation with its own glosses.
    marks = list(re.finditer(r'<h[23] id="(Etymology[^"]*)"[^>]*>', raw))
    if marks:
        blocks = [(m.group(1).replace("_", " "),
                   raw[m.end():(marks[k + 1].start() if k + 1 < len(marks) else len(raw))])
                  for k, m in enumerate(marks)]
    else:
        blocks = [(None, raw)]

    # A Pronunciation section often sits ABOVE the etymology headings and applies
    # to all of them (รับรอง); other pages give each etymology its own (ณ). Parse
    # the shared block first and let a per-etymology reading override it.
    shared = parse_entry(raw[:marks[0].start()]) if marks else None

    etys = []
    for lab, b in blocks:
        e = parse_entry(b)
        if shared:
            for k in ("paiboon", "rtgs", "classifiers"):
                if not e[k]:
                    e[k] = shared[k]
        e["label"] = lab
        etys.append(e)
    etys = [e for e in etys if e["paiboon"] or e["pos"]] or \
           [dict(parse_entry(raw), label=None)]
    return {"etys": etys}


def longdo(word):
    """Return a trimmed excerpt of Longdo's results, or None."""
    try:
        raw = get("https://dict.longdo.com/search/" + urllib.parse.quote(word))
    except Unreachable as e:
        return f"UNREACHABLE — Longdo could not be fetched ({e}). Not a miss."
    txt = strip_html(raw)
    txt = re.sub(r"\s+", " ", txt)
    if "ไม่พบคำ" in txt:
        return "NOT FOUND — Longdo explicitly reports no entry"
    i = txt.find("ผลลัพธ์")
    if i < 0:
        return None
    return txt[i:i + 900].strip()


def report(word, indent=""):
    w = wiktionary(word)
    print(f"{indent}== {word} ==")
    if w:
        etys = w["etys"]
        multi = len(etys) > 1
        if multi:
            differ = len({e["paiboon"] for e in etys}) > 1
            if differ:
                print(f"{indent}  {len(etys)} etymologies, and they are pronounced "
                      f"DIFFERENTLY — these are different words sharing a spelling. "
                      f"Take the romanisation from the same block as the sense you mean.")
            else:
                print(f"{indent}  {len(etys)} etymologies, same pronunciation.")
        for e in etys:
            pre = indent + ("    " if multi else "  ")
            if multi:
                print(f"{indent}  --- {e['label'] or 'etymology'} ---")
            print(f"{pre}Wiktionary: Paiboon {e['paiboon'] or '(none given)'}"
                  f"   RTGS {e['rtgs'] or '-'}")
            if e["classifiers"]:
                print(f"{pre}classifier: {e['classifiers']}")
            for name, glosses in e["pos"]:
                print(f"{pre}[{name}]")
                for g in glosses:
                    print(f"{pre}  - {g[:150]}")
            if not e["pos"]:
                print(f"{pre}(no part-of-speech heading parsed in this block)")
        return True
    print(f"{indent}  Wiktionary: no Thai entry")
    l = longdo(word)
    print(f"{indent}  Longdo: {l if l else 'no result parsed — check by hand'}")
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="+")
    ap.add_argument("--parts", action="store_true",
                    help="treat the first word as the whole and the rest as its "
                         "constituents; look the whole up first, then each part")
    a = ap.parse_args()
    try:
        return run(a)
    except Unreachable as e:
        print(f"\nLOOKUP FAILED — could not reach Wiktionary: {e}", file=sys.stderr)
        print("This is a network error, NOT a missing word. Nothing was learned "
              "about this word; do not fall through to constituents and do not "
              "write a card from it.", file=sys.stderr)
        return 2


def run(a):
    if a.parts:
        whole, parts = a.words[0], a.words[1:]
        found = report(whole)
        if found:
            print("\nWhole unit is listed — constituent lookup not needed.")
            return 0
        print(f"\n-- constituents of {whole} --")
        for p in parts:
            report(p, indent="  ")
        print(f"\nAssemble {whole}'s romanisation from the constituent Paiboon "
              f"above. Grounding level: constituents only.")
        return 0

    for w in a.words:
        report(w)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
