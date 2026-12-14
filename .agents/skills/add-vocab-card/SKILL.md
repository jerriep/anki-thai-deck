---
name: add-vocab-card
description: Add one or more new Thai words or phrases (including raw lists pasted from phone notes with rough context) to Jerrie's Thai Anki deck. Identifies all genuine grammatical roles (one note per role), scans the deck for near-synonyms and confusables, writes all 14 fields in strict Paiboon+ and CrowdAnki format, and atomically back-links existing deck cards. Use whenever the user gives one or more words (Thai, English, or rough context) to add as cards.
---

# Add vocab cards

Creates new notes and adds bidirectional `near_synonyms` / `confusables` back-links to existing notes in `Jerrie's_Thai/deck.json`. **Nothing is written to the live Anki collection** — the user imports the deck through CrowdAnki themselves after reviewing.

Read [`docs/notes.md`](../../../docs/notes.md) for the full field contract. This skill carries what you need to author cards; that document is the authority if the two ever disagree.

## The shape of the output

**One note = one word in one grammatical role.** ถูก is four notes — `stative verb`, `adverb`, `preposition`, `particle` — not one note listing four uses. A note describes the word *only* in its own role; meanings belonging to another role belong to another note. Several *senses* within one role stay on the same note as parallel bullets.

Never write `deck.json` by hand. `add_notes.py` mints guids, maps named fields to the 14-field positional array, validates both new notes and back-linked existing notes, and serialises in CrowdAnki's exact format.

## Step 1 — parse input, scan the deck, and propose roles

The user will often paste a **list of words from their phone Notes app**, sometimes with rough context beside each word (e.g. what their wife was talking about, or their rough guess at the meaning), or in English, or with minor Thai spelling slips.

For every word in the input:

1. **Resolve the Thai word:** Use any context the user gave to confirm the exact Thai spelling (and flag any typo or ambiguity). If the user gave English or a rough description, propose the natural Thai word(s).
2. **Scan the deck:** Run `add_notes.py --scan` to check existing roles, mechanical confusables (tone/vowel/1-edit minimal pairs), and candidate near-synonyms already in the deck:

```bash
python3 .agents/skills/add-vocab-card/add_notes.py --scan "<thai>" --keywords "<eng keywords>"
```

3. **Identify every genuine grammatical role (`form`):**
   Prefer the core values:
   `noun` · `action verb` · `stative verb` · `phrase` · `adverb` · `classifier` · `grammar pattern` · `preposition` · `expression` · `particle` · `adjective` · `conjunction` · `pronoun` · `auxiliary verb` · `determiner`
   - Most English adjectives are **`stative verb`** in Thai (สวย = "to be beautiful"). Use `adjective` only for genuine attributive-only adjectives.
   - Multi-word inputs are `phrase`, `expression`, or `grammar pattern` only when they do not function cleanly as a single compound verb/noun/stative verb.
   - Do **not** invent weak/stretched roles just to split a word. Only propose roles the word genuinely plays in natural Thai.
   - Skip any `(word_tha, form)` that already exists in `deck.json` (show the existing note so the user knows it's already covered).

4. **Present a concise proposal table and wait for approval:**
   Show a single compact table covering all proposed cards across the user's list (`Thai`, `Phonetic`, `Form`, `Core gloss`, `Status: new / already in deck`), plus a brief note on any strong existing deck matches you plan to back-link. **Wait for the user to approve or trim before generating cards.**

## Step 2 — author the 14 fields and bidirectional back-links

Follow the exact style of the 2026 deck overhaul. Multi-item fields use pseudo-bullets: each item starts with `"- "`, joined by `<br>`. Markup is `<br>` and `<strong>` ONLY — no `<em>`, no real HTML lists, never leading/trailing/doubled `<br>`, never literal newlines `\n`.

| Field | What goes in it |
|---|---|
| `word_eng` | One bullet per distinct sense. Crisp core gloss + brief parenthetical disambiguator whenever helpful to distinguish from near-synonyms (e.g. `- to conduct research (scientific / systematic)`). Avoid thesaurus-stuffing. |
| `word_tha` | Bare Thai script. No romanisation, no parentheses, no markup. |
| `word_phonetic` | Strict Paiboon+: `g` for ก, `k` for ข/ค/ฆ (never `kh`/`kʰ`), `dt` for ต, `t` for ถ/ท/ธ (never `th`/`tʰ`), `bp` for ป, `p` for ผ/พ/ภ (never `ph`/`pʰ`), `j` for จ, `ch` for ฉ/ช/ฌ, `ng` for ง (never `ŋ`), `ɔ`/`ʉ`/`ə`/`ɛ` vowels, long vowels doubled, combining tone marks on the first vowel of each non-mid syllable. Hyphens between syllables within a word (`wí-jai`), spaces between words (`ngaan wí-jai`). Match the exact `word_phonetic` of any already-existing role for the same `word_tha` (unless it is a genuine Thai homograph). |
| `form` | The approved role, lowercase, one value. |
| `context_usage` | One bullet per sense: `- <strong>Label:</strong> crisp 1–2 sentence explanation` joined by `<br>`. Practical and scannable — no padding. |
| `notes` | Concise prose (1–3 sentences max): collocations, learner traps, grammar quirks, cultural notes. Empty string `""` if nothing genuinely useful to add. |
| `sentence_tha` | 2–3 natural, idiomatic everyday Thai sentences, bulleted. No romanisation. |
| `sentence_eng` | Translations, bullet for bullet, same order. Strictly equal bullet count. |
| `near_synonyms` | Deck-aware contrasts (prioritising hits from `--scan`, using their exact Paiboon+): `- <strong>คำ (paiboon):</strong> crisp 1-line contrast` joined by `<br>`. Empty string `""` if none (never `"N/A"`). |
| `classifier` | Real classifier ONLY when `form` is `noun`, as `เล่ม (lêm) — for books`. Empty string `""` otherwise. |
| `register` | Exactly one of: `formal`, `written`, `polite`, `everyday`, `casual`, `colloquial`, `slang`, `vulgar`. |
| `components` | Morpheme breakdown for compounds/phrases: `ค้น (kón, search) + คว้า (kwáa, grab)`. Empty string `""` for single-morpheme root words. |
| `confusables` | Tone/vowel/consonant minimal pairs (prioritising hits from `--scan`, using their exact Paiboon+): `- <strong>คำ (paiboon):</strong> brief gloss` joined by `<br>`. Empty string `""` if none. |
| `frequency` | Usage band — exactly one of: `top 1k`, `top 2k`, `top 5k`, `5k+`. |

### Bidirectional back-links (`backlinks`)

For each existing deck card from `--scan` that is a **genuinely useful** near-synonym or confusable of a newly added card (typically 1–4 closest matches per new card — keep it high-signal, not noisy):

- Add an entry to `"backlinks"` targeting that existing card's `guid` and `word_tha`, setting `"field"` to `"near_synonyms"` or `"confusables"`, and writing a crisp contrast bullet pointing back to the new word:
  `"- <strong>คำใหม่ (paiboon):</strong> crisp 1-line contrast / gloss"`
- `add_notes.py` verifies `guid` + `word_tha`, skips duplicates automatically if the existing card already mentions that word, validates Paiboon+ and HTML, and re-validates every touched note before saving.

Do not set `tags` on new notes unless the user explicitly asks. **Every field is study material** — never mention guids, schemas, or deck internals in field text.

For large pasted batches (e.g. 8+ words), you may delegate per-word authoring to subagents and merge into a single payload file to keep context lean.

Write the payload as a JSON object to a temporary file:

```json
{
  "notes": [ { "...14 fields..." } ],
  "backlinks": [
    {
      "guid": "existing_guid",
      "word_tha": "existing_thai",
      "field": "near_synonyms",
      "bullet": "- <strong>คำใหม่ (paiboon):</strong> crisp 1-line contrast"
    }
  ]
}
```

## Step 3 — preview, validate, and write

Show the user each finished card AND each planned back-link in readable form — not raw JSON — before writing. Then:

```bash
python3 .agents/skills/add-vocab-card/add_notes.py --add <payload>.json --dry-run   # validate
python3 .agents/skills/add-vocab-card/add_notes.py --add <payload>.json             # write
python3 .agents/skills/add-vocab-card/add_notes.py --validate                       # verify deck
```

The script refuses to write anything if any note or back-link fails a check, and tells you why. Fix the payload and re-run; do not work around it.

Report `git -c core.pager=cat diff --stat`, the new guids + back-linked cards, and remind the user to import through CrowdAnki for the cards to reach Anki. Do not commit unless asked.
