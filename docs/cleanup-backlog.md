# Cleanup backlog

Known content problems in `Jerrie's_Thai/deck.json`, as a work list rather than a schema description. This is the agenda for a cleanup pass, not a spec — nothing here is a rule to enforce until it is decided.

Field conventions and the invariants a cleanup must preserve are in [`notes.md`](notes.md).

Findings from the 2026-08-25 analysis (2,788 notes). Counts are from that snapshot. Several items below were re-scoped once the original generation prompts resurfaced — where a convention turns out to have been *specified*, deviations are drift to normalise; where it was never specified, the field is unconstrained and the decision is what the standard should be.

## Items

**Item numbers are stable.** A resolved item keeps its number and says so in its heading, rather than being deleted or renumbered — other documents cite these numbers. Items 2 and 6 are done, item 9 is closed as *will not fix*; 1, 3, 4, 5, 7 and 8 are open.

An item marked **will not fix** is a decision, not an oversight. Do not offer it as the next piece of work.

### 1. Romanisation drifts between fields

`word_phonetic` is internally consistent, but romanisations embedded in prose inside `classifier` and `near_synonyms` drift from that scheme: `ตัว` appears as both `dtuua` and `tua`; tone marks are sometimes dropped (`tɔɔn` vs `tɔ̀ɔ`).

**Worse than first recorded.** `word_phonetic` is *not* internally consistent either: 154 of the 2,172 distinct words carry two different romanisations across their notes (`เหนือ` as both `nǔea` and `nʉ̌a`, `ขับรถ` as both `khàp rót` and `kʰàp rót`). Paiboon competes with RTGS-style spellings — 1,036 notes carry Paiboon markers, 740 carry `kh`/`ph`/`th`, 227 carry both — and hyphenation varies independently.

**Cause:** the generation prompt asked only for "phonetic pronunciation with tone marks" and never named a scheme.

**Fix:** settle on Paiboon (English Wiktionary supplies it per word), normalise `word_phonetic` first, then the romanisations embedded in `classifier` and `near_synonyms` prose. The 154 conflicting words are the obvious starting set. Needs a source per word, so not purely mechanical.

**Status:** open, not started — larger than it looked. New cards written by the `add-vocab-card` skill already use Paiboon.

### 2. `classifier` `"N/A"` sentinel — resolved 2026-08-25

The sentinel is gone. `classifier` is empty wherever the word has no classifier, and the field is now rendered on the card.

It held the literal `"N/A"` on 2,135 of 2,795 notes. That was **specified**, not accidental — the generation prompt said to fill the field only when the part of speech is noun and write "N/A" otherwise — and it stayed invisible because no card template referenced ord 9. Wiring the field in forced the decision: `{{#classifier}}` tests for emptiness, so the sentinel would have printed "Classifier: N/A" on all 2,135.

**Taken:** the first option — replace the sentinel with `""`, and restate invariant 2 as "no field *except `classifier`* is the empty string". Done with Anki's own field-scoped find-and-replace on `^N/A$`, so `near_synonyms` was untouched. [`notes.md`](notes.md) §6 and §7 and [`deck-structure.md`](deck-structure.md) §5.2 were updated in the same pass, and `add-vocab-card` now validates new cards against `""` rather than `"N/A"`.

Still open, and now visible on the card rather than hidden behind a sentinel: **368 of the 1,027 nouns have no classifier.** Some are genuinely uncountable or abstract; the rest are a coverage gap.

`"N/A"` remains a live sentinel in `near_synonyms` — see item 5.

### 3. `context_usage` label shape varies — mostly answered

The `- <strong>Meaning N (descriptor):</strong>` shape **was** the specified standard, so the 607 notes that deviate are drift rather than an alternative convention. But the frame beneath the label is solid: all 2,788 notes open with `- <strong>`, and 2,780 put the colon inside the `</strong>`.

Of the 607, 233 are single-sense notes where numbering a lone meaning adds nothing — arguably correct as they stand.

**Fix:** treat `- <strong>…</strong>` as the invariant (it already holds universally) and `Meaning N` as a preference for multi-sense notes only. That leaves ~374 multi-sense notes worth relabelling, and nothing to do for the rest.

**Status:** narrowed — needs sign-off on the "multi-sense only" rule, then mechanical.

### 4. `form` — 23 notes outside the enumeration

The vocabulary is already effectively closed: eleven values were enumerated for the generator and cover 2,765 of 2,788 notes. The other 23 came through the prompt's "other — specify if it's something else" escape hatch: `conjunction` (6), `pronoun` (5), `auxiliary verb` (4), `determiner` (3), and one each of `directional verb`, `modal particle`, `prefix`, `quantifier`, `question word`.

The `adjective` (19) / `stative verb` (405) overlap is likewise explained — both were offered, with the instruction that most English "adjectives" are Thai stative verbs. The 19 may be legitimate true adjectives or may be misfiles.

**Question:** make the eleven a hard closed list, or promote some of the 23 into it? `conjunction` and `pronoun` are real Thai categories and arguably belong in the enumeration; the five singletons look like one-off improvisation. **This is a decision for Jerrie, not a defect to auto-fix.**

**Status:** open question, now well-bounded — 23 notes and one list to ratify.

### 5. `near_synonyms` has no item format

The least consistent field in the deck, because the generation prompt asked only for `<br>`-separated items and never specified what an item looks like.

- **420 notes do not bullet at all** — 228 open straight into `<strong>`, 185 are prose, 7 are the bare string `"N/A"`. The other 2,368 use `- `.
- Colon placement splits `:</strong>` (1,981) against `</strong>:` (165).
- A further 142 notes use `"N/A"` as a lead-in to prose (`N/A - This is the standard word for …`) rather than as a whole-field value.

**Fix:** settle on `- <strong>คำ (rom):</strong> explanation` (the majority shape in both respects, and the one `context_usage` already uses), then normalise. The bullet and colon passes are mechanical; the 185 prose entries need rewriting.

**Status:** open, not started — the bullet/colon pass is a good first cleanup task; the prose entries are a second, larger one.

### 6. Dead CSS in the note model — resolved 2026-08-25

The `#hint` show/hide widget in the model CSS (`.hidden`/`.shown`, `.trigger`/`.payload`) was used by neither card template — left over from an earlier template design. Removed in the 2026-08-25 template rework, which put the three reference fields (`context_usage`, `notes`, `near_synonyms`) inside native `<details>` elements. That is the job `#hint` was written for, done without JavaScript.

The same pass dropped the stylesheet's hard-coded `color: black` / `background-color: white`, which had been overriding Anki's dark theme on AnkiDroid and AnkiMobile. See [`deck-structure.md`](deck-structure.md) §5.4.

### 7. Recurrence risk from the Feb 2026 guid incident

If the .NET enrichment app's insert path still bypasses `col.add_note()` (or still emits notes with an empty `guid` into the CrowdAnki JSON), the next enrichment run reintroduces the problem repaired on 2026-08-25. See [`history/guid-repair-2026-02.md`](history/guid-repair-2026-02.md).

**Status:** unconfirmed — the app has not been checked since the repair.

### 8. Five duplicate `(word_tha, form)` pairs

One note per word per grammatical role is the design (see [`notes.md`](notes.md) §2), so a repeated `(word_tha, form)` pair is a genuine duplicate rather than a homograph. Exactly five exist: `แพ้` (action verb), `ด้านล่าง` (noun), `เสีย` (action verb), `ชม` (action verb), `เกษียณ` (stative verb), each twice.

**Fix:** review each pair by hand. They may be true duplicates to merge, two senses that should have been one note, or a role that was mislabelled. **Do not merge automatically** — merging destroys one note's review history.

**Status:** open, not started — small and self-contained.

### 9. Stray `<br>` separators — closed 2026-08-25, will not fix

**Do not re-propose this.** It was investigated on 2026-08-25 and Jerrie's decision was to leave it alone. The entry below originally called the pass "purely mechanical, no judgement needed"; that was wrong, and reading it as a to-do is what caused it to be raised a second time.

304 fields across 294 notes carry a leading, trailing, or doubled `<br>` — `near_synonyms` (284), `notes` (10), `context_usage` (9), `word_eng` (1). But **303 of the 304 are deliberate paragraph breaks, not defects.** A doubled `<br>` is how the original generation put a blank line between two prose paragraphs, or between one synonym entry and the next. Collapsing them jams the paragraphs together — `พระจันทร์` and `จมูก` use the gap to separate an explanation from a list of collocations, and closing it makes the card worse, not better.

The shapes, if this is ever revisited: in `near_synonyms`, 147 put the gap before a new entry and 137 mid-explanation, with 125 notes consistent and 159 mixing single and double spacing. In `context_usage`, 3 before a new bullet and 6 mid-prose. The split that would actually matter is "blank line before a new entry" (arguably close it) versus "blank line between paragraphs" (keep it) — which cuts across all three fields, so no field-scoped find-and-replace can express it. That is the judgement call that stopped the pass.

The one genuine defect is `ตรงไหน`, whose `word_eng` ends `…<br>` and so has a second, empty bullet — the only note in the deck violating the stricter reading of invariant 5. It was fixed once and the change was discarded along with the rest of the pass; **it is still present.** Left as-is deliberately.

**Consequence for tooling:** `add_notes.py --validate` reports these 305 violations on every run and will keep doing so. That is expected output, not a regression — the deck's only remaining validator noise. New cards are still blocked from introducing stray `<br>`, which is the right behaviour for anything authored from here on.

## Not defects

Recorded here because they look like bugs and get "fixed" by well-meaning tooling:

- **Repeated `word_tha`** — a word with several grammatical roles is deliberately several notes; 559 words have more than one. Never auto-deduplicate on `word_tha` alone. See [`notes.md`](notes.md) §2. (Repeated `(word_tha, form)` *pairs* are a different matter — item 8.)
- **`usn = 0` on a note** — a normal post-full-sync state, carried by 2,031 untouched notes dating to 2017. Not a sign of a bad write.

## Out of scope, unresolved

- The `Thai Consonants [TH, EN, CA]` deck (44 notes, separate `Thai Alphabet` note type) exists in the Anki collection but is not in this repo. Whether it should be exported here is undecided.
