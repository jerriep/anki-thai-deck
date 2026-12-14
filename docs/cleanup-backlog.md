# Cleanup backlog

Known content problems and active overhaul progress for `Jerrie's_Thai/deck.json`.

Field conventions and invariants are in [`notes.md`](notes.md).

## Overhaul status (2026-12-14)

The deck was expanded to 14 fields (`register`, `components`, `confusables`, `frequency`), card templates and CSS were updated (register badge, morpheme parts, interleaved example sentences, collapsed `Compare with` / `Confusables`), and **291 notes** (20 pilot + 271 Wave 1 leech & role-sibling notes) have been regenerated with strict Paiboon+ and deck-aware contrasts. **28 bogus/duplicate cards** were identified and deleted via Anki, and all `leech` tags on upgraded notes were cleared.

**Remaining:** **2,560 legacy notes** still need the Wave 2+ semantic-cluster overhaul (which will resolve items 1, 3, 4, 5, and 8 below across the rest of the deck).

## How to run Wave 2+ (Overhaul procedure)

Any new agent session resuming the bulk overhaul should follow this exact process:

1. **Identify remaining notes:** Filter `Jerrie's_Thai/deck.json` for notes where `fields[10] == ""` (`register` is empty). Do not touch already-upgraded notes unless fixing a cross-deck consistency conflict.
2. **Batch semantically, never splitting a `word_tha`:** Group remaining notes into batches of ~15–20 notes clustered by overlapping English keywords so near-synonyms land together. Always keep **all notes sharing the same `word_tha`** in the same batch (and pass any already-upgraded roles for that word as context) so bogus role splits are obvious.
3. **Attach deck-internal context to each batch:** Pre-compute mechanical confusables (tone/vowel-length minimal pairs across all notes in `deck.json`) and top ~8 English-keyword sibling words in the deck so each batch writes genuinely deck-aware `near_synonyms`, `confusables`, and crisp parenthetical disambiguators in `word_eng` (e.g. `- to conduct research (scientific / systematic)`).
4. **Author directly with the LLM (no external dictionary scraping):** Do not scrape Longdo or Wiktionary; author all 14 fields directly to the [`notes.md`](notes.md) contract (strict Paiboon+, 2–3 natural sentences, tight scannable `context_usage`, `""` instead of `"N/A"`).
5. **Apply the 3-case policy for broken/bogus cards (strictly one `form` per note):**
   - **Wrong `form`, no card exists for the real `form`:** Fix `form` and content in place, preserving `guid`, and report the change.
   - **Bogus/invented `form` where a valid card for the real `form` already exists, exact `(word_tha, form)` duplicate, or unnatural/ungrammatical Thai:** Leave the note and its existing fields in `deck.json` and append `"cleanup:delete"` to its `tags` (with a clear reason in the wave report). Do **not** delete it from `deck.json` directly — CrowdAnki does not auto-delete removed notes on import, so tagging lets the user search `tag:cleanup:delete` in Anki, delete them cleanly in one click, and re-export.
   - **Never merge two `form` values into one note** — if a word legitimately has multiple grammatical roles, keep one note per `form`.
6. **Validate & audit before saving:** Verify every batch against all 14-field invariants (exact `guid` preservation, no RTGS `kh`/`ph`/`th` or IPA `kʰ`/`ŋ` drift, bullet alignment, HTML limited to `<br>`/`<strong>`, no stray `<br>` or newlines, non-noun empty `classifier`, valid `register` and `frequency`), then run a cross-deck check confirming **zero Paiboon conflicts** across all upgraded notes sharing a `word_tha`.
7. **Write atomically in CrowdAnki format:** Serialise `deck.json` with `indent=4, sort_keys=True, ensure_ascii=False` and no trailing newline, then report counts, `form` fixes, and the full `cleanup:delete` list.

## Open items (tracked across the remaining 2,560 legacy notes)

- **1. Romanisation drift** — Legacy notes still mix Paiboon and RTGS (`kh`/`ph`/`th`, `kʰ`, `ŋ`). All 291 upgraded notes use strict Paiboon+ with 0 internal conflicts; remaining notes will be normalised in Wave 2+.
- **2. `classifier` coverage** — `classifier` is wired into the templates and `"N/A"` was cleared; remaining legacy nouns still need missing classifiers backfilled in Wave 2+.
- **3. `context_usage` / `notes` verbosity & drift** — Legacy notes carry verbose prose; Wave 2+ tightens them to crisp, scannable entries.
- **4. `form` outliers** — Standard list expanded to include `conjunction`, `pronoun`, `auxiliary verb`, and `determiner`; bogus role splits are flagged `cleanup:delete` during each wave.
- **5. `near_synonyms` format & `"N/A"`** — Legacy notes mix bullets, prose, and `"N/A"`. Upgraded notes use `- <strong>คำ (paiboon):</strong> contrast` (deck-aware) and `""` when empty.
- **8. Remaining duplicate `(word_tha, form)` pairs** — `ด้านล่าง [noun]` was resolved in Wave 1. Four remain in legacy notes: `แพ้` (action verb), `เสีย` (action verb), `ชม` (action verb), `เกษียณ` (stative verb). Wave 2+ will flag the duplicate in each pair as `cleanup:delete`.

## Closed / not defects

- **Stray `<br>` in legacy notes** — Intentional paragraph breaks on untouched legacy notes; `add_notes.py --validate` still flags them until those notes are upgraded in Wave 2+.
- **Repeated `word_tha`** — Intentional by design (one note per grammatical role). Never auto-deduplicate on `word_tha` alone.
- **Out of scope:** `Thai Consonants [TH, EN, CA]` deck (44 notes, separate note type) is not in this repo.
