# Jerrie's Thai — Anki deck repository

This repo holds a Thai-language Anki deck exported with the **CrowdAnki** plugin. The deck is the product; there is no application code. Work here means reading, validating, and improving deck content.

```
Jerrie's_Thai/deck.json          the deck — 1 deck, 1 note model, ~2,460 notes
docs/notes.md                    note + field contract — READ BEFORE EDITING NOTES
docs/deck-structure.md           deck/config/note-model/templates — rarely needed
docs/cleanup-backlog.md          known content problems, as a work list
docs/enhancements.md             deferred ideas — not defects, not pending work
docs/history/                    incident records
.agents/skills/add-vocab-card/   add a new word to the deck (one note per role)
```

**Before editing notes in `deck.json`, read `docs/notes.md`.** It is the full contract: field conventions, invariants, and editing rules. Do not infer the format from a sample of notes — several conventions (deliberate multi-role duplicates, empty optional fields) look like bugs and aren't.

## The field contract

`Note.fields` is a **positional array of exactly 14 strings** — ordinal is the contract, names are cosmetic:

| 0 `word_eng` | 1 `word_tha` | 2 `word_phonetic` | 3 `form` | 4 `context_usage` |
|---|---|---|---|---|
| **5 `notes`** | **6 `sentence_tha`** | **7 `sentence_eng`** | **8 `near_synonyms`** | **9 `classifier`** |
| **10 `register`** | **11 `components`** | **12 `confusables`** | **13 `frequency`** | |

Multi-item fields use a pseudo-bullet convention: items start with a literal `"- "` and are joined by `<br>`. Field markup is limited to `<br>` and `<strong>`.

**One note = one word in one grammatical role.** A word with three parts of speech is three notes, one per `form`, each covering only that role. So `(word_tha, form)` is a card's identity — `word_tha` alone repeats hundreds of times by design.

## Hard rules

- Write `deck.json` with `indent=4, sort_keys=True, ensure_ascii=False` and no trailing newline — CrowdAnki's exact format. Anything else produces an unreviewable whole-file diff.
- **Never create a note without a `guid`**, and never regenerate an existing one. CrowdAnki matches on guid with `db.scalar`, so notes sharing one collapse to a single note on import. Use `col.add_note()` or mint one with `anki.utils.guid64()`. This nearly cost 571 notes in Feb 2026.
- Never change any `crowdanki_uuid`.
- Never reorder or insert fields without migrating all notes in the same pass (prefer adding new fields in Anki first and re-exporting).
- Never add, remove, or change a note's `tags` unless the user explicitly asks (exception: tagging confirmed bogus/duplicate cards `cleanup:delete` during approved cleanup waves so they can be deleted in Anki). Never touch `deck_configurations` — Anki's scheduling state.
- Repeated `word_tha` values are **intentional** — one word in several grammatical roles is several notes. Never auto-deduplicate.
- Never merge two `form` values into one note, or split one role's senses across notes.
- Keep `sentence_tha` and `sentence_eng` bullet-aligned; edit them as a pair.

## Conventions

- **Markdown in this repo is not hard-wrapped** — one line per paragraph, soft wrap in the editor. Never reflow to a column width.
- Memory for this project is the repo itself — `AGENTS.md` and `docs/`, not any machine-local memory directory, so it travels with the repo to other computers.
- Adding a card uses the `add-vocab-card` skill in `.agents/skills/add-vocab-card/` — never hand-edit `deck.json` to add notes.
