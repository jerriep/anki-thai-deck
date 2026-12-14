# Cleanup backlog

Known content problems and active overhaul progress for `Jerrie's_Thai/deck.json`.

Field conventions and invariants are in [`notes.md`](notes.md).

## Overhaul status (2026-12-15)

The full deck overhaul is **complete**. The deck was expanded to 14 fields (`register`, `components`, `confusables`, `frequency`), card templates and CSS were updated (register badge, morpheme parts, interleaved example sentences, collapsed `Compare with` / `Confusables`), and all **2,460 active notes** have been regenerated across the Pilot (20), Wave 1 (271), and Waves 2–6 (2,169) with strict Paiboon+ and deck-aware contrasts. Across the overhaul, **419 bogus/duplicate/misspelled cards** (28 in Wave 1 + 391 in Waves 2–6) were identified, deleted in Anki, and removed on re-export, and all `leech` tags on upgraded notes were cleared.

**Current state:** **2,460 notes** (2,460 upgraded, 0 legacy, 0 `cleanup:delete`), **2,460 distinct guids**, **0 validator violations** (`python3 .agents/skills/add-vocab-card/add_notes.py --validate`), **0 Paiboon conflicts**, and **0 duplicate `(word_tha, form)` pairs**.

## Overhaul procedure (reference for future bulk sweeps)

If a future bulk pass is ever needed, follow this process:

1. **Batch semantically, never splitting a `word_tha`:** Group target notes into batches of ~15–20 notes clustered by overlapping English keywords so near-synonyms land together. Always keep **all notes sharing the same `word_tha`** in the same batch (and pass any already-upgraded roles for that word as context) so bogus role splits are obvious.
2. **Attach deck-internal context to each batch:** Pre-compute mechanical confusables (tone/vowel-length minimal pairs across all notes in `deck.json`) and top ~8 English-keyword sibling words in the deck so each batch writes genuinely deck-aware `near_synonyms`, `confusables`, and crisp parenthetical disambiguators in `word_eng` (e.g. `- to conduct research (scientific / systematic)`).
3. **Author directly with the LLM (no external dictionary scraping):** Do not scrape Longdo or Wiktionary; author all 14 fields directly to the [`notes.md`](notes.md) contract (strict Paiboon+, 2–3 natural sentences, tight scannable `context_usage`, `""` instead of `"N/A"`).
4. **Apply the 3-case policy for broken/bogus cards (strictly one `form` per note):**
   - **Wrong `form`, no card exists for the real `form`:** Fix `form` and content in place, preserving `guid`, and report the change.
   - **Bogus/invented `form` where a valid card for the real `form` already exists, exact `(word_tha, form)` duplicate, or unnatural/ungrammatical Thai:** Leave the note and its existing fields in `deck.json` and append `"cleanup:delete"` to its `tags` (with a clear reason in the wave report). Do **not** delete it from `deck.json` directly — CrowdAnki does not auto-delete removed notes on import, so tagging lets the user search `tag:cleanup:delete` in Anki, delete them cleanly in one click, and re-export.
   - **Never merge two `form` values into one note** — if a word legitimately has multiple grammatical roles, keep one note per `form`.
5. **Validate & audit before saving:** Verify every batch against all 14-field invariants (exact `guid` preservation, no RTGS `kh`/`ph`/`th` or IPA `kʰ`/`ŋ` drift, bullet alignment, HTML limited to `<br>`/`<strong>`, no stray `<br>` or newlines, non-noun empty `classifier`, valid `register` and `frequency`), then run a cross-deck check confirming **zero Paiboon conflicts** across all notes sharing a `word_tha`.
6. **Write atomically in CrowdAnki format:** Serialise `deck.json` with `indent=4, sort_keys=True, ensure_ascii=False` and no trailing newline.

## Resolved items (closed in Dec 2026 overhaul)

- **1. Romanisation drift** — All 2,460 notes now use strict Paiboon+ with 0 internal conflicts.
- **2. `classifier` coverage** — Wired into templates, `"N/A"` cleared, and classifiers populated on countable nouns (683 nouns; `""` on non-nouns and uncountable/abstract nouns).
- **3. `context_usage` / `notes` verbosity & drift** — Rewritten to crisp, scannable entries across all 2,460 notes.
- **4. `form` outliers** — Standard list expanded; 52 in-place `form` fixes applied (8 in Wave 1 + 44 in Waves 2–6) and bogus role splits deleted via `cleanup:delete`.
- **5. `near_synonyms` format & `"N/A"`** — Standardised to deck-aware `- <strong>คำ (paiboon):</strong> contrast` (2,358 notes) and `""` when empty.
- **8. Duplicate `(word_tha, form)` pairs** — All duplicates (`ด้านล่าง`, `แพ้`, `เสีย`, `ชม`, `เกษียณ`, plus bogus splits) removed; 0 remain.
- **Stray `<br>` in legacy notes** — Resolved across all 2,460 notes; `add_notes.py --validate` reports 0 violations.

## Not defects / out of scope

- **Repeated `word_tha`** — Intentional by design (one note per grammatical role). Never auto-deduplicate on `word_tha` alone.
- **Out of scope:** `Thai Consonants [TH, EN, CA]` deck (44 notes, separate note type) is not in this repo.
