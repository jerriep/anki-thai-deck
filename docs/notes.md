# Note reference — the editing contract

Everything needed to read, create, or repair a note in `Jerrie's_Thai/deck.json`.
This is the only document required for adding and cleaning cards.

- Container structure (deck, config, note model, card templates) →
  [`deck-structure.md`](deck-structure.md). Not needed for note work.
- Known content problems and the cleanup work list →
  [`cleanup-backlog.md`](cleanup-backlog.md).

Written from the export of 2026-08-25 (2,788 notes). Counts are a snapshot; the
structural rules are the contract.

## 1. The note object

```json
{
  "__type__": "Note",
  "fields": [ /* exactly 10 strings, in the ordinal order below */ ],
  "guid": "dPc9/.rg?;",
  "note_model_uuid": "50a3cc1c-f9b8-11f0-aa2d-841b77e4b195",
  "tags": ["ai:enriched"]
}
```

Every note has exactly these five keys and exactly 10 field entries. The
`note_model_uuid` is the same on every note — there is only one note model.

### 1.1 `guid` — the one rule that can destroy data

Anki's note identity: a 10-character base91-ish string (`dPc9/.rg?;`,
`wIh3Y<)?=m`) produced by `anki.utils.guid64()`.

Nothing in daily use touches it — studying, scheduling, and AnkiWeb sync all key
off the integer note `id`. It matters at **import boundaries only**, and there it
matters absolutely. CrowdAnki resolves an incoming note like this
(`utils/uuid.py`):

```python
def get_note(self, uuid: str):
    query = "select id from notes where guid=?"
    note_id = self.collection.db.scalar(query, uuid)   # first match only
```

`db.scalar` returns one row, so **any set of notes sharing a guid collapses to a
single note on import** — silently, with no error.

Therefore:

- **Never write a note without a guid.** Create notes with `col.add_note()`, or
  mint one with `anki.utils.guid64()` before writing.
- **Never regenerate the guid of an existing note.**

A blank-guid incident in Feb 2026 put 571 notes one import away from collapsing
into one. Repaired 2026-08-25; the forensics are in
[`history/guid-repair-2026-02.md`](history/guid-repair-2026-02.md) if you need
them, but the two rules above are the whole operational takeaway.

### 1.2 `tags`

| Tag | Count | Meaning |
|---|---|---|
| `ai:enriched` | 2,788 (all) | fields were generated/expanded by an LLM pass |
| `leech` | 197 | Anki-managed; hit the 8-lapse leech threshold |
| `school` | 9 | manual; vocabulary from formal lessons |

`leech` is written by Anki's scheduler. Preserve it untouched; never add or
remove it.

`ai:` is the established namespace for provenance tags. New provenance tags
should follow it (`ai:reviewed`, `ai:needs-check`, …).

## 2. The fields

`Note.fields` is a **positional array of exactly 10 strings**. Ordinal is the
contract; the names are cosmetic labels in the note model.

| ord | Name | Content |
|---|---|---|
| 0 | `word_eng` | English gloss(es) |
| 1 | `word_tha` | the word in Thai script |
| 2 | `word_phonetic` | romanised pronunciation |
| 3 | `form` | part of speech / word class |
| 4 | `context_usage` | long-form meaning and usage explanation |
| 5 | `notes` | additional usage notes, etymology, collocations |
| 6 | `sentence_tha` | example sentences in Thai |
| 7 | `sentence_eng` | translations of `sentence_tha`, same order |
| 8 | `near_synonyms` | related words with contrast explanations |
| 9 | `classifier` | Thai classifier for the word |

## 3. Markup

Field HTML uses **only** `<br>` and `<strong>`. (Across all fields: ~35,100
`<br>`, ~13,150 `<strong>` pairs, 5 stray `<em>` pairs, 2 `&nbsp;` entities.) No
`<p>`, `<div>`, `<ul>`, or `<li>` — block structure lives in the card templates,
not in the data.

`<br>` is the universal list separator. There are no real HTML lists anywhere.

## 4. The bullet convention

Multi-item fields are written as pseudo-bullets: each item starts with a literal
`"- "` and items are joined by `<br>`.

```
- the north / northern region<br>- upstream area
```

So a field's item count is `len(field.split("<br>"))`, and each item should match
`^- `.

## 5. Per-field conventions

**`word_eng` (0)** — always bulleted, one bullet per sense. Alternative wordings
within one sense are separated by ` / `:

```
- the same / alike<br>- also / too / as well
```

Senses per note: 1–9, most commonly 2. 547 notes have a single sense.

**`word_tha` (1)** — bare Thai script. No markup, no romanisation, no
parentheses. Median length ~7 characters.

> **`word_tha` is not a unique key, by design.** Homographs are deliberately
> separate notes: `ถูก`, `รอบ`, `ราว`, and `เสีย` each appear 4×. `รอบ` is split
> into distinct senses (classifier "round/time", preposition "around", stative
> "well-informed"). **Never auto-deduplicate on `word_tha`.** The
> closer-to-unique key is `(word_tha, form)`, and even that is not guaranteed —
> `ทั้งหมด` and `ด้วย` each appear twice with overlapping form. Any merge needs
> human review.

**`word_phonetic` (2)** — romanisation in a Paiboon-style scheme: `dt` for ต,
`bp` for ป, `ɔ`/`ʉ`/`ɛ` for vowels, combining tone diacritics (`nǔea`,
`dtɔ̀ɔ dtâan`, `mʉ̌ʉan gan`), syllables joined by `-` within a word and by spaces
between words. 2,484 of 2,788 carry at least one tone diacritic; the rest are
genuinely mid-tone throughout. No markup.

This field is the **reference scheme** for the deck. Romanisations embedded in
`classifier` and `near_synonyms` prose drift from it — see
[`cleanup-backlog.md`](cleanup-backlog.md).

**`form` (3)** — a single lowercase word-class label from a semi-controlled
vocabulary:

| Value | Count | | Value | Count |
|---|---|---|---|---|
| noun | 1024 | | expression | 41 |
| action verb | 549 | | particle | 32 |
| stative verb | 405 | | adjective | 19 |
| phrase | 389 | | conjunction | 6 |
| adverb | 112 | | pronoun | 5 |
| classifier | 84 | | auxiliary verb | 4 |
| grammar pattern | 63 | | determiner | 3 |
| preposition | 47 | | *singletons* | 1 each |

Singletons: `directional verb`, `modal particle`, `prefix`, `quantifier`,
`question word`.

The `action verb` / `stative verb` split follows Thai grammar convention —
`stative verb` covers what English would call adjectives, which is why
`adjective` has only 19 uses. **For new cards, use a value already in the table
above**; whether the singleton tail should be normalised is an open question in
[`cleanup-backlog.md`](cleanup-backlog.md), not a settled rule.

**`context_usage` (4)** — the main explanation field, ~617 chars on average, up
to 1,809. The dominant shape is one bulleted block per sense:

```
- <strong>Meaning 1 (cardinal direction/region):</strong> Refers to the northern …<br>- <strong>Meaning 2 (upstream):</strong> In geographical contexts, …
```

2,181 of 2,788 notes (78%) open with `- <strong>Meaning 1`. Any parser that
assumes the `Meaning N` structure must degrade gracefully on the other 22%.

**`notes` (5)** — ~448 chars on average. Mostly free prose (register, cultural
context, etymology); 197 notes use the bulleted form instead. Covers
collocations, formality, Pali/Sanskrit derivations, abbreviations.

**`sentence_tha` (6)** and **`sentence_eng` (7)** — parallel bulleted lists.
Bullet *n* of `sentence_eng` translates bullet *n* of `sentence_tha`. Thai
sentences carry no romanisation. 3–11 sentences per note, most commonly 5.

**Edit these two as a pair, or not at all** — the bullet counts must stay equal.

**`near_synonyms` (8)** — bulleted, each item naming a related Thai word in bold
with its romanisation, then a contrast explanation:

```
- <strong>ทิศเหนือ (thít nǔea):</strong> More formal/technical term meaning …
```

Colon placement varies: `<strong>คำ (rom):</strong>` and `<strong>คำ (rom)</strong>:`
both occur. 7 notes hold the literal string `"N/A"`.

**`classifier` (9)** — the Thai classifier used to count the word, as
`ตัว (dtuua)`, sometimes with a trailing explanation:

```
คน (khon) - for people, or องค์ (ong) - for revered beings
```

> **2,129 of 2,788 notes hold the literal string `"N/A"`** — a sentinel, not an
> empty value. "Has a classifier" tests must compare against `"N/A"`, not `""`.
> Only ~659 notes carry a real classifier, roughly consistent with the 1,024
> nouns (not every noun got one).

## 6. Structural invariants

These hold across all 2,788 notes as of 2026-08-25, verified after the guid
repair. They are the natural checks for a validator.

1. Every note has exactly 10 field entries.
2. No field anywhere is the empty string.
3. Every `note_model_uuid` resolves to the one note model.
4. `sentence_tha` and `sentence_eng` have **equal bullet counts** in every note.
5. `word_eng` always begins with `"- "`.
6. `word_tha`, `word_phonetic`, and `form` contain no HTML.
7. Field HTML is restricted to `<br>`, `<strong>`, and (rarely) `<em>`.
8. Every note has a non-empty `guid`, and every `guid` is unique.

## 7. Editing rules

For any tooling that modifies `deck.json`:

- **Write with `indent=4, sort_keys=True, ensure_ascii=False`** — CrowdAnki's
  format. Anything else turns every commit into an unreviewable whole-file diff.
  `ensure_ascii=False` matters: the file stores Thai script and diacritics as
  literal UTF-8, not `\uXXXX` escapes.
- **Never write a note without a `guid`**, and never regenerate an existing one
  (§1.1).
- **Never reorder, insert, or delete fields** in the note model without
  migrating every note's `fields` array in the same operation.
- **Never touch** the `leech` tag or anything under `deck_configurations` —
  that is Anki's scheduling state, not content.
- **Never auto-deduplicate on `word_tha`** — homographs are intentional (§5).
- **Keep the bullet convention** (`"- "` items joined by `<br>`) and the
  `<br>`/`<strong>`-only markup restriction.
- **Keep `sentence_tha` and `sentence_eng` bullet-aligned.**
- Re-check the §6 invariants after any bulk edit.
