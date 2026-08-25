# Note reference — the editing contract

Everything needed to read, create, or repair a note in `Jerrie's_Thai/deck.json`. This is the only document required for adding and cleaning cards.

- Container structure (deck, config, note model, card templates) → [`deck-structure.md`](deck-structure.md). Not needed for note work.
- Known content problems and the cleanup work list → [`cleanup-backlog.md`](cleanup-backlog.md).

Written from the export of 2026-08-25 (2,788 notes). Counts are a snapshot; the structural rules are the contract. The `classifier` figures in §6 are the only ones since refreshed — they come from the post-rework export later the same day, by which point the deck held 2,795 notes.

## 1. The note object

```json
{
  "__type__": "Note",
  "fields": [ /* exactly 10 strings, in the ordinal order below */ ],
  "guid": "dPc9/.rg?;",
  "note_model_uuid": "50a3cc1c-f9b8-11f0-aa2d-841b77e4b195",
  "tags": []
}
```

Every note has exactly these five keys and exactly 10 field entries. The `note_model_uuid` is the same on every note — there is only one note model.

### 1.1 `guid` — the one rule that can destroy data

Anki's note identity: a 10-character base91-ish string (`dPc9/.rg?;`, `wIh3Y<)?=m`) produced by `anki.utils.guid64()`.

Nothing in daily use touches it — studying, scheduling, and AnkiWeb sync all key off the integer note `id`. It matters at **import boundaries only**, and there it matters absolutely. CrowdAnki resolves an incoming note like this (`utils/uuid.py`):

```python
def get_note(self, uuid: str):
    query = "select id from notes where guid=?"
    note_id = self.collection.db.scalar(query, uuid)   # first match only
```

`db.scalar` returns one row, so **any set of notes sharing a guid collapses to a single note on import** — silently, with no error.

Therefore:

- **Never write a note without a guid.** Create notes with `col.add_note()`, or mint one with `anki.utils.guid64()` before writing.
- **Never regenerate the guid of an existing note.**

A blank-guid incident in Feb 2026 put 571 notes one import away from collapsing into one. Repaired 2026-08-25; the forensics are in [`history/guid-repair-2026-02.md`](history/guid-repair-2026-02.md) if you need them, but the two rules above are the whole operational takeaway.

### 1.2 `tags`

Every note carries a `tags` array. **Do not add, remove, or change a tag unless the user explicitly asks.** Some tags are Anki's own scheduling state, some are the user's bookkeeping; either way they are not content and tooling has no business writing them. New notes are created with no tags.

## 2. What one note represents

**One note = one word in one grammatical role.** The deck was built by a two-stage pipeline: the first stage identified *every* grammatical category a Thai word or phrase carries, and the second generated one card per category. A word with three roles became three notes.

Hence 2,788 notes across only 2,172 distinct `word_tha` values, with 559 words holding more than one note. `ถูก` is four notes — stative verb, adverb, preposition, particle. `รอบ` is four — noun, classifier, preposition, stative verb.

What follows from that:

- **`(word_tha, form)` is a card's working identity**, not `word_tha` alone. It is near-unique: exactly 5 pairs repeat deck-wide (`แพ้`, `ด้านล่าง`, `เสีย`, `ชม`, `เกษียณ`, each ×2 with the same `form`). Those five are worth reviewing; every other repeated `word_tha` is deliberate.
- **A note stays inside its role.** Every field describes the word *only* as that `form`. Meanings belonging to another role belong to another note, never mixed in.
- **Senses nest inside the role.** A note may still carry several meanings within its role; those are the parallel bullet lists in `word_eng`, `context_usage`, and the sentence pair.

New cards follow the same shape: settle the roles first, then write one note per role.

## 3. The fields

`Note.fields` is a **positional array of exactly 10 strings**. Ordinal is the contract; the names are cosmetic labels in the note model.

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

## 4. Markup

Field HTML uses **only** `<br>` and `<strong>`. (Across all fields: ~35,100 `<br>`, ~13,150 `<strong>` pairs, 5 stray `<em>` pairs, 2 `&nbsp;` entities.) No `<p>`, `<div>`, `<ul>`, or `<li>` — block structure lives in the card templates, not in the data.

`<br>` is the universal list separator. There are no real HTML lists anywhere.

## 5. The bullet convention

Multi-item fields are written as pseudo-bullets: each item starts with a literal `"- "` and items are joined by `<br>`.

```
- the north / northern region<br>- upstream area
```

So a field's item count is `len(field.split("<br>"))`, and each item should match `^- `.

## 6. Per-field conventions

**`word_eng` (0)** — always bulleted, **one bullet per distinct sense**. Alternative wordings of the *same* sense share a bullet and are separated by ` / `; a new bullet means a genuinely different meaning. The distinction is deliberate, not stylistic:

```
- the same / alike<br>- also / too / as well
```

Senses per note: 1–9, most commonly 2. 547 notes have a single sense.

**`word_tha` (1)** — bare Thai script. No markup, no romanisation, no parentheses. Median length ~7 characters.

> **`word_tha` is not a unique key, by design** — one word, several roles, several notes (§2). 2,172 distinct words across 2,788 notes; 559 words have more than one. `ถูก`, `รอบ`, `ราว`, and `เสีย` each appear 4×, split by `form`. **Never auto-deduplicate on `word_tha`.** The working key is `(word_tha, form)`, and even that repeats 5 times deck-wide — those five are tracked in [`cleanup-backlog.md`](cleanup-backlog.md). Any merge needs human review.

**`word_phonetic` (2)** — romanisation in a Paiboon-style scheme: `dt` for ต, `bp` for ป, `ɔ`/`ʉ`/`ɛ` for vowels, combining tone diacritics (`nǔea`, `dtɔ̀ɔ dtâan`, `mʉ̌ʉan gan`), syllables joined by `-` within a word and by spaces between words. 2,412 of 2,788 carry at least one tone diacritic. No markup.

The scheme was never specified to the generator, and it shows: **this field is not internally consistent.** 154 of the 2,172 distinct words carry two different romanisations across their notes — `เหนือ` is both `nǔea` and `nʉ̌a`, `ขับรถ` is both `khàp rót` and `kʰàp rót`, `เสมอ` is both `sà-mǒe` and `sà-mə̌ə`. Paiboon competes with RTGS-style spellings (740 notes use `kh`/`ph`/`th`, 1,036 use Paiboon markers, 227 mix both) and hyphenation varies (`tháng mòt` vs `tháng-mòt`).

**Paiboon is the target for new cards** — it is the dominant intent and English Wiktionary supplies it directly. But do not treat any existing value as authoritative. See [`cleanup-backlog.md`](cleanup-backlog.md).

**`form` (3)** — a single lowercase word-class label. The vocabulary is not ad hoc: it comes from a fixed enumeration the generator was given, plus an "other" escape hatch for anything that did not fit.

The eleven enumerated values cover 2,765 of 2,788 notes — eight for single words, three for multi-word units:

| Value | Count | | Value | Count |
|---|---|---|---|---|
| noun | 1024 | | grammar pattern | 63 |
| action verb | 549 | | preposition | 47 |
| stative verb | 405 | | expression | 41 |
| phrase | 389 | | particle | 32 |
| adverb | 112 | | adjective | 19 |
| classifier | 84 | | | |

The other 23 notes came through the escape hatch: `conjunction` (6), `pronoun` (5), `auxiliary verb` (4), `determiner` (3), and one each of `directional verb`, `modal particle`, `prefix`, `quantifier`, `question word`.

The `action verb` / `stative verb` split follows Thai grammar convention — `stative verb` covers what English would call adjectives, which is why `adjective` has only 19 uses. **For a new card, use one of the eleven**; reach outside them only when none genuinely fits. Whether the 23 outliers should be folded back in is an open question in [`cleanup-backlog.md`](cleanup-backlog.md), not a settled rule.

**`context_usage` (4)** — the main explanation field, ~617 chars on average, up to 1,809. One bulleted block per sense, each opening with a bold label:

```
- <strong>Meaning 1 (cardinal direction/region):</strong> Refers to the northern …<br>- <strong>Meaning 2 (upstream):</strong> In geographical contexts, …
```

**Every note opens with `- <strong>`** — all 2,788 — and the colon sits inside the `</strong>` in 2,780 of them. Only the label text varies: 2,181 use the specified `Meaning N (descriptor)` form, and 607 use a variant (`Meaning: descriptor`, or a bare descriptor with no number), 233 of which are single-sense notes where a number adds nothing. **A parser may rely on the `- <strong>…</strong>` frame; it must not rely on `Meaning N`.**

The block count is not guaranteed to match the `word_eng` sense count — it differs in 383 notes. Treat a mismatch as a reason to look, not as a defect.

**`notes` (5)** — ~448 chars on average. Mostly free prose (register, cultural context, etymology); 197 notes use the bulleted form instead. Covers collocations, formality, Pali/Sanskrit derivations, abbreviations.

**`sentence_tha` (6)** and **`sentence_eng` (7)** — parallel bulleted lists. Bullet *n* of `sentence_eng` translates bullet *n* of `sentence_tha`. Thai sentences carry no romanisation. Sentences are written **2–3 per meaning and grouped by meaning**, in the same order the meanings appear in `word_eng`. Totals run 3–11 per note; 5 (1,261 notes) and 4 (859) dominate.

**Edit these two as a pair, or not at all** — the bullet counts must stay equal.

**`near_synonyms` (8)** — related Thai words, each named in bold with its romanisation, followed by an explanation of how this word differs from it:

```
- <strong>ทิศเหนือ (thít nǔea):</strong> More formal/technical term meaning …
```

**This is the least consistent field in the deck.** The generator was asked for `<br>`-separated items and given no item format, so it improvised:

- 2,368 notes bullet the items with `- `; 228 open straight into `<strong>` with no bullet; the remaining 192 are unbulleted prose (7 of them the bare string `"N/A"`).
- Colon placement splits `:</strong>` (1,981) against `</strong>:` (165).
- `"N/A"` is the specified "no relevant near-synonyms" marker. 7 notes are exactly `"N/A"`; another 142 use it as a lead-in to prose, e.g. `N/A - This is the standard word for …`.

**`classifier` (9)** — the Thai classifier used to count the word, as `ตัว (dtuua)`, sometimes with a trailing explanation:

```
คน (khon) - for people, or องค์ (ong) - for revered beings
```

> **`classifier` is the one field that may be empty**, and emptiness is what "no classifier" means. It is filled only when the `form` is `noun`; 2,135 of 2,795 notes are empty. "Has a classifier" tests compare against `""`.
>
> This field used to hold the literal `"N/A"` instead — a sentinel the generator was told to write, so that no field anywhere was empty. It was cleared deck-wide on 2026-08-25 when `classifier` was wired into the card templates, which use `{{#classifier}}` to hide the line: that conditional tests for emptiness, so the sentinel would have printed "Classifier: N/A" on 2,135 cards. Of the 1,027 nouns, 368 are still empty — some genuinely uncountable or abstract, some simply a gap.

## 7. Structural invariants

These hold across all 2,788 notes as of 2026-08-25, verified after the guid repair. They are the natural checks for a validator.

1. Every note has exactly 10 field entries.
2. No field except `classifier` is the empty string. `classifier` is empty on any note that has no classifier — see §6.
3. Every `note_model_uuid` resolves to the one note model.
4. `sentence_tha` and `sentence_eng` have **equal bullet counts** in every note.
5. `word_eng` always begins with `"- "`.
6. `word_tha`, `word_phonetic`, and `form` contain no HTML.
7. Field HTML is restricted to `<br>`, `<strong>`, and (rarely) `<em>`.
8. Every note has a non-empty `guid`, and every `guid` is unique.
9. Every `context_usage` begins with `- <strong>`.

## 8. Editing rules

For any tooling that modifies `deck.json`:

- **Write with `indent=4, sort_keys=True, ensure_ascii=False`** — CrowdAnki's format. Anything else turns every commit into an unreviewable whole-file diff. `ensure_ascii=False` matters: the file stores Thai script and diacritics as literal UTF-8, not `\uXXXX` escapes.
- **Never write a note without a `guid`**, and never regenerate an existing one (§1.1).
- **Never reorder, insert, or delete fields** in the note model without migrating every note's `fields` array in the same operation.
- **Never add, remove, or change a note's `tags`** unless the user explicitly asks (§1.2), and never touch anything under `deck_configurations` — that is Anki's scheduling state, not content.
- **Never auto-deduplicate on `word_tha`** — one word in several grammatical roles is several notes, intentionally (§2, §6).
- **Keep one note to one role.** Never merge two `form` values into a single note, and never split the senses of a single role across notes (§2).
- **Keep the bullet convention** (`"- "` items joined by `<br>`) and the `<br>`/`<strong>`-only markup restriction.
- **Keep `sentence_tha` and `sentence_eng` bullet-aligned.**
- Re-check the §7 invariants after any bulk edit.
