# Note reference — the editing contract

Everything needed to read, create, or repair a note in `Jerrie's_Thai/deck.json`. This is the only document required for adding and cleaning cards.

- Container structure (deck, config, note model, card templates) → [`deck-structure.md`](deck-structure.md). Not needed for note work.
- Known content problems and cleanup progress → [`cleanup-backlog.md`](cleanup-backlog.md).

Updated 2026-12-14 for the 14-field schema (2,851 notes total; 291 upgraded in the pilot + Wave 1 leech pass, 2,560 legacy notes remaining).

## 1. The note object

```json
{
  "__type__": "Note",
  "fields": [ /* exactly 14 strings, in the ordinal order below */ ],
  "guid": "dPc9/.rg?;",
  "note_model_uuid": "50a3cc1c-f9b8-11f0-aa2d-841b77e4b195",
  "tags": []
}
```

Every note has exactly these five keys and exactly 14 field entries. The `note_model_uuid` is the same on every note — there is only one note model.

### 1.1 `guid` — the one rule that can destroy data

Anki's note identity: a 10-character base91-ish string (`dPc9/.rg?;`, `wIh3Y<)?=m`) produced by `anki.utils.guid64()`.

Nothing in daily use touches it — studying, scheduling, and AnkiWeb sync all key off the integer note `id`. It matters at **import boundaries only**, and there it matters absolutely. CrowdAnki resolves an incoming note with `db.scalar`, so **any set of notes sharing a guid collapses to a single note on import** — silently, with no error.

Therefore:

- **Never write a note without a guid.** Create notes with `col.add_note()`, or mint one with `anki.utils.guid64()` before writing.
- **Never regenerate the guid of an existing note.**

See [`history/guid-repair-2026-02.md`](history/guid-repair-2026-02.md) for the Feb 2026 incident forensics.

### 1.2 `tags`

Every note carries a `tags` array. **Do not add, remove, or change a tag unless the user explicitly asks.** New notes are created with no tags. During approved cleanup waves, confirmed bogus or duplicate notes are tagged `cleanup:delete` (and kept in `deck.json`) so the user can search `tag:cleanup:delete` in Anki, delete them cleanly inside Anki, and re-export.

## 2. What one note represents

**One note = one word in one grammatical role.** A word with three grammatical roles is three notes, one per `form`, never merged into one note.

- **`(word_tha, form)` is a card's working identity**, not `word_tha` alone. **Never auto-deduplicate on `word_tha`.**
- **A note stays inside its role.** Every field describes the word *only* as that `form`. Meanings belonging to another role belong to another note, never mixed in.
- **Senses nest inside the role.** Several meanings within one role stay on the same note as parallel bullets in `word_eng` and `context_usage`.

## 3. The fields

`Note.fields` is a **positional array of exactly 14 strings**. Ordinal is the contract; the names are cosmetic labels in the note model.

| ord | Name | Content |
|---|---|---|
| 0 | `word_eng` | Crisp English gloss(es) with brief parenthetical nuance cues |
| 1 | `word_tha` | Bare Thai script |
| 2 | `word_phonetic` | Strict Paiboon+ romanisation |
| 3 | `form` | Part of speech / word class |
| 4 | `context_usage` | Concise meaning and usage explanation per sense |
| 5 | `notes` | Collocations, learner traps, grammar quirks, cultural notes (optional) |
| 6 | `sentence_tha` | Example sentences in Thai (2–3 natural sentences) |
| 7 | `sentence_eng` | Translations of `sentence_tha`, same order and bullet count |
| 8 | `near_synonyms` | Deck-aware contrasts against sibling words (optional) |
| 9 | `classifier` | Thai classifier for nouns only (optional) |
| 10 | `register` | Controlled formality/tone label |
| 11 | `components` | Morpheme breakdown for compounds and phrases (optional) |
| 12 | `confusables` | Lookalike/soundalike minimal pairs in the deck (optional) |
| 13 | `frequency` | Usage band for study prioritisation |

## 4. Markup and bullets

Field HTML uses **only** `<br>` and `<strong>` (a few legacy notes contain `<em>`; never author it). No `<p>`, `<div>`, `<ul>`, or `<li>`, and no literal line breaks `\n`.

Multi-item fields use pseudo-bullets: each item starts with a literal `"- "` and items are joined by `<br>`. Never put a leading, trailing, or doubled `<br>`.

## 5. Per-field conventions

**`word_eng` (0)** — always bulleted, one bullet per distinct sense. Avoid thesaurus-stuffing; give the crisp core meaning plus a brief parenthetical disambiguator whenever helpful to distinguish near-synonyms on `Eng -> Thai` (e.g. `- to conduct research (scientific / systematic)`).

**`word_tha` (1)** — bare Thai script. No markup, no romanisation, no parentheses.

**`word_phonetic` (2)** — strict Paiboon+: `g` for ก, `k` for ข/ค/ฆ (never `kh`/`kʰ`), `dt` for ต, `t` for ถ/ท/ธ (never `th`/`tʰ`), `bp` for ป, `p` for ผ/พ/ภ (never `ph`/`pʰ`), `j` for จ, `ch` for ฉ/ช/ฌ, `ng` for ง (never `ŋ`), vowels `a/aa`, `i/ii`, `u/uu`, `e/ee`, `ɛ/ɛɛ`, `o/oo`, `ɔ/ɔɔ`, `ʉ/ʉʉ`, `ə/əə`, combining tone marks on the first vowel of each non-mid syllable. Hyphens between syllables within a word (`wí-jai`), spaces between words (`ngaan wí-jai`). No HTML.

**`form` (3)** — single lowercase word-class label. Standard values: `noun`, `action verb`, `stative verb`, `phrase`, `adverb`, `classifier`, `grammar pattern`, `preposition`, `expression`, `particle`, `adjective`, `conjunction`, `pronoun`, `auxiliary verb`, `determiner`. Most English adjectives are `stative verb` in Thai.

**`context_usage` (4)** — bulleted, opening with `- <strong>Label:</strong>` followed by a tight 1–2 sentence explanation of *when and how* the word is used in this role.

**`notes` (5)** — concise prose (1–3 sentences) for collocations, learner traps, grammar quirks, or cultural notes. May be empty (`""`) when there is nothing genuinely useful to add.

**`sentence_tha` (6)** and **`sentence_eng` (7)** — parallel bulleted lists, 2–3 natural everyday sentences per note, equal bullet counts. Thai sentences carry no romanisation. The card template interleaves them pair-by-pair at render time. **Edit these two as a pair.**

**`near_synonyms` (8)** — deck-aware contrasts formatted as `- <strong>คำ (paiboon):</strong> crisp 1-line contrast`, joined by `<br>`. Prioritise contrasting against sibling words actually present in this deck. Empty string `""` when there are none — do not write `"N/A"` on new/upgraded notes.

**`classifier` (9)** — real Thai classifier only when `form` is `noun`, e.g. `เล่ม (lêm) — for books`. Empty string `""` on all non-nouns and on uncountable/abstract nouns.

**`register` (10)** — controlled label, exactly one of: `formal`, `written`, `polite`, `everyday`, `casual`, `colloquial`, `slang`, `vulgar`. Rendered beside `form` on the `Eng -> Thai` front and on both answers. (Empty on legacy notes not yet upgraded.)

**`components` (11)** — morpheme breakdown for compounds and phrases, e.g. `ค้น (kón, search) + คว้า (kwáa, grab)`. Empty string `""` for single-morpheme root words. Rendered directly below the headword on answers when non-empty.

**`confusables` (12)** — tone, vowel-length, or consonant minimal pairs (prioritising words in this deck), formatted as `- <strong>คำ (paiboon):</strong> brief gloss`, joined by `<br>`. Empty string `""` if none.

**`frequency` (13)** — usage band, exactly one of: `top 1k`, `top 2k`, `top 5k`, `5k+`. Not rendered on the card; used for sorting/filtering in Anki's browser. (Empty on legacy notes not yet upgraded.)

## 6. Structural invariants

1. Every note has exactly 14 field entries (all strings).
2. Core fields (`word_eng`, `word_tha`, `word_phonetic`, `form`, `context_usage`, `sentence_tha`, `sentence_eng`) are never empty; `register` and `frequency` are required on all new/upgraded notes.
3. Every `note_model_uuid` resolves to `50a3cc1c-f9b8-11f0-aa2d-841b77e4b195`.
4. `sentence_tha` and `sentence_eng` have **equal bullet counts** in every note, and every bullet starts with `"- "`.
5. `word_eng` always begins with `"- "`.
6. `word_tha`, `word_phonetic`, `form`, `register`, and `frequency` contain no HTML.
7. Field HTML is restricted to `<br>` and `<strong>` (plus legacy `<em>`).
8. Every note has a non-empty `guid`, and every `guid` is unique.
9. Every `context_usage` begins with `- <strong>`.

## 7. Editing rules

- **Write with `indent=4, sort_keys=True, ensure_ascii=False` and no trailing newline** — CrowdAnki's exact format.
- **Never write a note without a `guid`**, and never regenerate an existing one (§1.1).
- **Never reorder, insert, or delete fields** in the note model without migrating every note's `fields` array in the same operation (prefer adding fields in Anki first and re-exporting).
- **Never add, remove, or change a note's `tags`** unless the user explicitly asks (§1.2), and never touch `deck_configurations`.
- **Never auto-deduplicate on `word_tha`**, never merge two `form` values into one note, and never split one role's senses across notes (§2).
- **Keep `sentence_tha` and `sentence_eng` bullet-aligned.**
- Re-check invariants with `python3 .agents/skills/add-vocab-card/add_notes.py --validate` after any edit.
