# Future enhancements

Ideas that are **not defects**. [`cleanup-backlog.md`](cleanup-backlog.md) is for things that are wrong with the deck; this file is for things that could be better and have been deliberately put off.

Everything here came out of a review of the card templates and field schema on 2026-08-25. That review produced five recommendations; all five were implemented — the template and styling rework, the `classifier` wiring, and the TTS audio (see [`deck-structure.md`](deck-structure.md) §5.2 and §5.4). What follows is the part that was *not* taken up.

**Jerrie has said the deck is fine as it stands.** Nothing here is pending work. Do not offer any of it as "the next task", and do not start one without being asked for it by name.

## 1. Three new fields — one migration, not three

The single most consequential thing left. Treat the three as one piece of work: adding a field means rewriting the `fields` array on all 2,795 notes in one pass, and doing that three separate times triples the exposure to the one operation in this repo that corrupts silently.

### What a field addition actually costs

`Note.fields` is a positional array of exactly ten strings and ordinal *is* the contract (see [`notes.md`](notes.md) §1). So adding fields means, in a single atomic change:

- appending to `flds` in the note model, at the end — never inserting mid-array
- extending every one of the 2,795 `fields` arrays to the new length, in the same pass
- updating `FIELDS` in `add-vocab-card/add_notes.py`, which maps names to positions
- updating the step-4 field table in `add-vocab-card/SKILL.md`
- deciding what the new fields hold on the 2,795 existing notes before the migration, not after
- deciding whether the card templates render them, and guarding for emptiness if so

The last two are the real work. A field that is empty on 2,795 notes and populated on new ones splits the deck into two eras, which is how `word_phonetic` ended up with two competing romanisation schemes (backlog item 1). Either backfill it or accept the split knowingly.

### `components` — morpheme breakdown

Ranked highest of the three at the time of the review. `เป็นห่วง` = `เป็น` (to be) + `ห่วง` (concerned); `หนังสือพิมพ์` = `หนังสือ` (book) + `พิมพ์` (to print). Thai is heavily compositional, and a learner who can see the parts stops memorising opaque strings and starts being able to guess words never met before.

The `notes` field already gestures at this on some cards, buried in prose and inconsistently. A dedicated field would make it uniform and let the template give it its own place.

Backfill is feasible but not cheap: `add-vocab-card/lookup.py --parts` already verifies a supplied segmentation against Wiktionary and returns Paiboon per part, so the mechanism exists. The segmentation itself is a judgement call per word, and only compounds want the field at all.

### `confusables` — form-adjacent words

`ขาว` / `ข่าว` / `ข้าว`; `ใกล้` / `ไกล`. Words that look or sound alike and mean something unrelated.

This is a different axis from `near_synonyms`, which covers meaning-adjacent words and has nothing to say about form-adjacent ones. Tone and vowel-length confusion is the characteristic intermediate failure, and nothing on the card currently addresses it.

Backfill is mechanically tractable in a way the other two are not — minimal pairs can be found by comparing `word_tha` across the deck with tone marks and vowel length normalised away, which is a script rather than a research task.

### `frequency` — a usage band

Top 1k / 2k / 5k / beyond. The only one of the three that changes what gets *studied* rather than what a card shows.

New cards currently arrive in note-id order, so a rare literary noun competes with a top-500 verb for the same twenty daily slots. A frequency field makes the new queue sortable by usefulness.

Needs an external frequency list keyed to Thai orthography, which is the open question — this is the least investigated of the three.

## 2. FSRS

The deck is on SM-2. `fsrsWeights`, `fsrsParams5` and `fsrsParams6` are all empty, and the `desiredRetention: 0.9` sitting in the config is inert without them (see [`deck-structure.md`](deck-structure.md) §4).

This is a settings change inside Anki with no repo work at all, beyond the `deck_configurations` hunk that appears in the next export. It is listed here only so the choice stays visible.

## 3. What the leech tags suggested

Not a change, a finding — recorded because it should inform any future card-design decision.

Of the 197 notes tagged `leech` at the time of the review:

| `form` | notes | leech rate |
|---|---|---|
| `expression` | 41 | **0%** |
| `phrase` | 389 | **0.5%** |
| `noun` | 1,025 | 8.5% |
| `action verb` | 550 | 10.2% |

Multi-word items essentially never leech; bare single words do, roughly twenty times more often. Sense count barely correlates (1-sense 4.7%, 3-sense 7.8%), so a wall of meanings is not what breaks a card — **isolation is**.

That is consistent with the general finding that context-anchored items stick and decontextualised ones do not, and it argues for the example sentence pair being more central to a single-word card than it currently is. The 2026-08-25 rework moved sentences from the front to the answer and gave them a labelled section; it did not go further and put them directly under the headword on single-word cards.

**One honest caveat:** these tags accumulated over years, across a deck that was partly studied before the AI enrichment pass added `context_usage`, `notes` and `near_synonyms`. Treat it as a signal, not a controlled result.
