---
name: add-vocab-card
description: Add a new Thai word or phrase to Jerrie's Thai Anki deck. Verifies the word against Wiktionary, splits it into one note per grammatical role, writes the ten fields to CrowdAnki format, and appends to deck.json. Use whenever the user gives a word (Thai or English) to add as a card, or asks to create a vocab card.
---

# Add a vocab card

Creates notes in `Jerrie's_Thai/deck.json`. **Nothing is written to the live Anki collection** — the user imports the deck through CrowdAnki themselves after reviewing the git diff.

Read [`docs/notes.md`](../../../docs/notes.md) if you need the full field contract. This skill carries what you need to author a card; that document is the authority if the two ever disagree.

## The shape of the output

**One note = one word in one grammatical role.** ถูก is four notes — stative verb, adverb, preposition, particle — not one note listing four uses. A note describes the word *only* in its own role; meanings belonging to another role belong to another note. Several *senses* within one role stay on the same note as parallel bullets.

Never write `deck.json` by hand. `add_notes.py` mints the guid, maps named fields to the positional array, enforces the invariants, and serialises in CrowdAnki's exact format. All four of those are ways to silently corrupt the deck if done freehand.

## Step 1 — establish the word

If the user gave English, propose the Thai and confirm it before going further.

Then look it up. `lookup.py` walks the tiers in order and prints what each found:

```bash
python3 .claude/skills/add-vocab-card/lookup.py <thai>
```

- **Wiktionary** — Paiboon romanisation, part-of-speech headings with glosses, classifiers, often Paiboon-romanised example sentences. This is the only source that gives romanisation.

  A page can hold **several etymologies** — different words that happen to share a spelling. The script prints each separately and says whether they are pronounced alike. When it warns that they differ, take the romanisation from the same block as the sense you want: on `ณ`, etymology 1 is the alphabet letter (`nɔɔ nɔɔ neen`) and etymology 2 is the preposition you actually want (`ná`).
- **Longdo (NECTEC Lexitron)** — tried automatically when Wiktionary has no Thai entry. Real part of speech, English glosses, a Thai-language definition, usually an example. No romanisation. It reports `ไม่พบคำ` when it genuinely has nothing, so its silence means something.

**Expect Wiktionary to miss multi-word units.** It is a headword dictionary. Measured against a sample of this deck: 10/10 action verbs, 10/10 classifiers, 6–7/10 nouns and stative verbs, but **2/10 phrases and 0/10 grammar patterns**. Compounds like ครัวปูน and ขี้บ่น are missing too.

When the whole unit is not listed, decompose it and ground the parts:

```bash
python3 .claude/skills/add-vocab-card/lookup.py --parts ครัวปูน ครัว ปูน
```

You supply the segmentation; the script verifies each part and prints its Paiboon. Build `word_phonetic` from the constituents. This is the step that matters most — a wrong tone mark is the one error the user memorises and never catches — and every unlisted compound tested decomposed cleanly into listed parts.

**Remember which tier answered.** You report it in step 5.

If the script prints `LOOKUP FAILED` and exits 2, the network failed and **nothing was learned about the word.** That is not a miss. Do not fall through to `--parts`, do not write a card, and do not call it `unverified` — say the lookup could not run, and stop until it can.

If nothing is found at any tier and the word does not decompose, stop and say so before writing anything. Do not invent a romanisation.

## Step 2 — propose the roles, and stop

List every grammatical role the word carries, with a one-line gloss each, and **wait for the user to approve or trim the list.** Do not generate cards before they answer. Getting the split wrong multiplies into several bad cards.

Use one of the eleven enumerated `form` values:

`noun` · `action verb` · `stative verb` · `phrase` · `adverb` · `classifier` · `grammar pattern` · `preposition` · `expression` · `particle` · `adjective`

Two rules that decide most cases:

- Most words an English speaker calls an adjective are **stative verbs** in Thai (สวย = "to be beautiful"). Reach for `adjective` only for a genuine attributive adjective — it is right about 19 times in 2,788.
- A multi-word input is `phrase`, `expression`, or `grammar pattern`, not the word class of its head.

Anything outside the eleven is allowed but is an escape hatch — 23 notes use one. Flag it to the user in the chat when you reach for it.

## Step 3 — check what already exists

```bash
python3 .claude/skills/add-vocab-card/add_notes.py --check "<thai>"
```

This matches `word_tha` exactly, so run it on the Thai you settled in step 1, not on the English.

If a note already exists for a role you were going to write, **show the user that note and stop.** This skill only adds cards; changing one that already exists is their call, not something to do on the way past. `add_notes.py` refuses the duplicate anyway.

## Step 4 — write the fields

Ten fields, all non-empty. Multi-item fields are pseudo-bullets: each item starts with a literal `"- "`, items joined by `<br>`. Markup is `<br>` and `<strong>` only — no `<em>`, no real HTML lists. Never a leading, trailing, or doubled `<br>`.

| Field | What goes in it |
|---|---|
| `word_eng` | One bullet per distinct sense. Alternative wordings of the *same* sense share a bullet, separated by ` / `. `- book<br>- document / official letter` |
| `word_tha` | Bare Thai script. No romanisation, no parentheses, no markup. |
| `word_phonetic` | Paiboon, as Wiktionary gives it: `nǎng-sʉ̌ʉ`. `dt` for ต, `bp` for ป, `g` for ก, `ɔ`/`ʉ`/`ə` vowels, tone diacritics, syllables joined by `-` within a word and spaces between words. |
| `form` | The approved role, lowercase, one value. |
| `context_usage` | One block per sense: `- <strong>Meaning 1 (short descriptor):</strong> explanation` joined by `<br>`. Explain *when and how* the word is used in this role, not just what it means. |
| `notes` | Prose. Memory aids, etymology, collocations, register and formality — specific to this role. Never empty; if there is genuinely little to say, say the useful small thing. |
| `sentence_tha` | 2–3 sentences per sense, **grouped by sense in the same order as `word_eng`**. Bulleted. No romanisation. |
| `sentence_eng` | Translations, bullet for bullet, same order. Must have exactly the same bullet count. |
| `near_synonyms` | `- <strong>คำ (rom):</strong> how this word differs from it` per bullet. Contrast, do not just list. `N/A` if there are genuinely none. |
| `classifier` | Real classifier only when `form` is `noun`, as `เล่ม (lêm)`, optionally with a trailing explanation. Otherwise the empty string — this is the one field allowed to be empty, and the card template hides it when it is. |

Do not set `tags`. New notes get none, and tags are only ever written when the user explicitly asks for one.

**Every field is study material.** It is read on a card during review, by someone learning Thai. Nothing about the deck's own workings belongs in one — no reasoning about which `form` value you picked or why, no mention of this schema, these eleven values, other notes in the deck, or which dictionary you consulted. `notes` is for the language: etymology, register, collocations, memory aids. Decisions about the deck go to the user in the chat, where they can act on them.

`N/A` is a real sentinel in `near_synonyms` — it is how that field says "nothing here" without breaking the no-empty-fields invariant. Do not use `N/A` in any other field. **`classifier` is the exception to that invariant**: it is left genuinely empty when the word has no classifier, because the card template keys off emptiness to decide whether to render the line at all. Writing `N/A` there puts the literal text on the card.

Write the payload as a JSON list to the scratchpad — one object per note, keys named exactly as in the table, values as strings:

```json
[{"word_eng": "- book<br>- document / official letter", "word_tha": "หนังสือ", "word_phonetic": "nǎng-sʉ̌ʉ", "form": "noun", "context_usage": "- <strong>Meaning 1 (book):</strong> …", "notes": "…", "sentence_tha": "- …<br>- …", "sentence_eng": "- …<br>- …", "near_synonyms": "- <strong>ตำรา (dtam-raa):</strong> …", "classifier": "เล่ม (lêm) - for books and bound volumes"}]
```

## Step 5 — show, then write

Show the user each finished card in readable form — not raw JSON — before writing. Then:

```bash
python3 .claude/skills/add-vocab-card/add_notes.py --add <payload>.json --dry-run   # validate
python3 .claude/skills/add-vocab-card/add_notes.py --add <payload>.json             # write
```

The script refuses to write anything if any note fails a check, and tells you which rule and why. Beyond the deck's invariants it also enforces the conventions in the step-4 table — Thai script in `word_tha`, `- ` on every bullet of `context_usage` and `near_synonyms`, an empty `classifier` on anything that is not a noun, no line breaks or stray spaces. Fix the payload and re-run; do not work around it.

Then report, per card, **how well grounded it is** — the user needs this at review time, and it is deliberately not stored anywhere:

| Level | Means |
|---|---|
| `Wiktionary` | the whole unit is a listed headword; romanisation and senses come from it |
| `Longdo + constituents` | the unit is in Longdo for meaning; romanisation assembled from constituent Paiboon |
| `constituents only` | no dictionary has the unit; only the parts are verified, so the meaning is the model's reading of a transparent compound |
| `unverified` | nothing was found; say this before writing, not after |

Also report `git -c core.pager=cat diff --stat`, the guids assigned, and that the user still needs to import through CrowdAnki for the cards to reach Anki. Do not commit unless asked.

## Notes on quality

The deck is study material the user will memorise, so a plausible-sounding error is worse than a missing card. Prefer fewer, correct senses to exhaustive ones. If a source disagreed with your instinct about a tone mark, spelling, or classifier, trust the source and say that you did. If you are unsure whether a sense really belongs to this role, leave it out and mention it.

A card at `constituents only` is not a bad card — much of this deck is compounds and colloquialisms no dictionary lists. It just means the user is trusting your reading rather than a source, and should be told so plainly.

The existing deck's `word_phonetic` mixes Paiboon with RTGS-style spellings (`khàp` alongside `kʰàp`, `nǔea` alongside `nʉ̌a`) — 154 words carry two different romanisations. Do not imitate the drift. New cards use Paiboon.
