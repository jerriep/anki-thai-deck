---
name: add-vocab-card
description: Add a new Thai word or phrase to Jerrie's Thai Anki deck. Splits it into one note per grammatical role, writes the 14 fields in strict Paiboon+ and CrowdAnki format, and appends to deck.json. Use whenever the user gives a word (Thai or English) to add as a card, or asks to create a vocab card.
---

# Add a vocab card

Creates notes in `Jerrie's_Thai/deck.json`. **Nothing is written to the live Anki collection** — the user imports the deck through CrowdAnki themselves after reviewing the git diff.

Read [`docs/notes.md`](../../../docs/notes.md) for the full field contract. This skill carries what you need to author a card; that document is the authority if the two ever disagree.

## The shape of the output

**One note = one word in one grammatical role.** ถูก is four notes — stative verb, adverb, preposition, particle — not one note listing four uses. A note describes the word *only* in its own role; meanings belonging to another role belong to another note. Several *senses* within one role stay on the same note as parallel bullets.

Never write `deck.json` by hand. `add_notes.py` mints the guid, maps named fields to the positional array, enforces the invariants, and serialises in CrowdAnki's exact format.

## Step 1 — establish the word and propose the roles

If the user gave English, propose the Thai and confirm it before going further.

List every grammatical role the word genuinely carries in Thai, with a one-line gloss each, and **wait for the user to approve or trim the list.** Do not generate cards before they answer. Getting the split wrong multiplies into several bad cards.

Prefer the core `form` values:

`noun` · `action verb` · `stative verb` · `phrase` · `adverb` · `classifier` · `grammar pattern` · `preposition` · `expression` · `particle` · `adjective` · `conjunction` · `pronoun` · `auxiliary verb` · `determiner`

Two rules that decide most cases:

- Most words an English speaker calls an adjective are **stative verbs** in Thai (สวย = "to be beautiful"). Reach for `adjective` only for a genuine attributive-only adjective.
- A multi-word input is `phrase`, `expression`, or `grammar pattern` only when it doesn't function cleanly as a single compound verb/noun/stative verb.

## Step 2 — check what already exists

```bash
python3 .agents/skills/add-vocab-card/add_notes.py --check "<thai>"
```

This matches `word_tha` exactly, so run it on the Thai you settled in step 1. Also scan the deck for near-synonyms and lookalike confusables so `near_synonyms` and `confusables` contrast against words the user actually studies.

If a note already exists for a role you were going to write, **show the user that note and stop.** This skill only adds cards; changing one that already exists is their call. `add_notes.py` refuses the duplicate anyway.

## Step 3 — write the 14 fields

Multi-item fields are pseudo-bullets: each item starts with a literal `"- "`, items joined by `<br>`. Markup is `<br>` and `<strong>` only — no `<em>`, no real HTML lists. Never a leading, trailing, or doubled `<br>`, and never literal newlines.

| Field | What goes in it |
|---|---|
| `word_eng` | One bullet per distinct sense. Crisp core gloss + brief parenthetical disambiguator whenever helpful to distinguish from near-synonyms (e.g. `- to conduct research (scientific / systematic)`). Avoid thesaurus-stuffing. |
| `word_tha` | Bare Thai script. No romanisation, no parentheses, no markup. |
| `word_phonetic` | Strict Paiboon+: `g` for ก, `k` for ข/ค/ฆ (never `kh`/`kʰ`), `dt` for ต, `t` for ถ/ท/ธ (never `th`/`tʰ`), `bp` for ป, `p` for ผ/พ/ภ (never `ph`/`pʰ`), `j` for จ, `ch` for ฉ/ช/ฌ, `ng` for ง (never `ŋ`), `ɔ`/`ʉ`/`ə`/`ɛ` vowels, long vowels doubled, combining tone marks on the first vowel of each non-mid syllable. Hyphens between syllables within a word (`wí-jai`), spaces between words (`ngaan wí-jai`). |
| `form` | The approved role, lowercase, one value. |
| `context_usage` | One bullet per sense: `- <strong>Label:</strong> crisp 1–2 sentence explanation` joined by `<br>`. Practical and scannable — no padding. |
| `notes` | Concise prose (1–3 sentences max): collocations, learner traps, grammar quirks, cultural notes. Empty string `""` if nothing genuinely useful to add. |
| `sentence_tha` | 2–3 natural, idiomatic everyday Thai sentences, bulleted. No romanisation. |
| `sentence_eng` | Translations, bullet for bullet, same order. Must have the exact same bullet count. |
| `near_synonyms` | Deck-aware contrasts: `- <strong>คำ (paiboon):</strong> crisp 1-line contrast` joined by `<br>`. Empty string `""` if none (never `"N/A"`). |
| `classifier` | Real classifier ONLY when `form` is `noun`, as `เล่ม (lêm) — for books`. Empty string `""` otherwise. |
| `register` | Exactly one of: `formal`, `written`, `polite`, `everyday`, `casual`, `colloquial`, `slang`, `vulgar`. |
| `components` | Morpheme breakdown for compounds/phrases: `ค้น (kón, search) + คว้า (kwáa, grab)`. Empty string `""` for single-morpheme root words. |
| `confusables` | Tone/vowel/consonant minimal pairs (prioritising words in this deck): `- <strong>คำ (paiboon):</strong> brief gloss` joined by `<br>`. Empty string `""` if none. |
| `frequency` | Usage band — exactly one of: `top 1k`, `top 2k`, `top 5k`, `5k+`. |

Do not set `tags`. New notes get none unless the user explicitly asks for one.

**Every field is study material.** Nothing about the deck's own workings belongs in a field — no mention of schemas, form lists, or other notes' guids.

Write the payload as a JSON list to a temporary file — one object per note, keys named exactly as in the table, values as strings.

## Step 4 — show, then write

Show the user each finished card in readable form — not raw JSON — before writing. Then:

```bash
python3 .agents/skills/add-vocab-card/add_notes.py --add <payload>.json --dry-run   # validate
python3 .agents/skills/add-vocab-card/add_notes.py --add <payload>.json             # write
```

The script refuses to write anything if any note fails a check, and tells you which rule and why. Fix the payload and re-run; do not work around it.

Report `git -c core.pager=cat diff --stat`, the guids assigned, and remind the user to import through CrowdAnki for the cards to reach Anki. Do not commit unless asked.
