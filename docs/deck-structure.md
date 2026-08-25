# Deck container structure

The parts of `Jerrie's_Thai/deck.json` that are *not* notes: file layout, the
object model, the deck, the deck config, and the note model with its card
templates.

**Adding or cleaning cards does not require any of this.** Read it when changing
a card template, adding or reordering a field, or debugging an import. For note
work see [`notes.md`](notes.md).

From the export of 2026-08-25.

## 1. File layout

```
Jerrie's_Thai/
├── deck.json     ~8.6 MB, ~56k lines
└── media/        empty — the deck has no audio or images
```

`deck.json` is a single JSON object. CrowdAnki writes it with **4-space
indentation and keys in alphabetical order**. Any tool that rewrites the file
must reproduce both:

```python
json.dump(deck, f, ensure_ascii=False, indent=4, sort_keys=True)
```

`media/` is empty and `media_files` is `[]`. If audio is ever added, both must be
updated together.

## 2. Object model

Every object carries a `__type__` discriminator. The nesting is:

```
Deck
├── deck_configurations: [ DeckConfig ]        (1 entry)
├── note_models:         [ NoteModel ]         (1 entry)
├── notes:               [ Note ]              (2,788 entries)
└── children:            [ Deck ]              (empty — flat deck, no subdecks)
```

Cross-references are by UUID, not array index:

| Reference | Points at |
|---|---|
| `Deck.deck_config_uuid` | `DeckConfig.crowdanki_uuid` |
| `Note.note_model_uuid` | `NoteModel.crowdanki_uuid` |

Current values:

- Deck: `50a2e1a9-f9b8-11f0-b3d0-841b77e4b195`
- DeckConfig: `50a308ce-f9b8-11f0-903d-841b77e4b195`
- NoteModel ("Thai Vocab"): `50a3cc1c-f9b8-11f0-aa2d-841b77e4b195`

These UUIDs are the deck's identity for import/merge. **Never regenerate them** —
a changed UUID makes CrowdAnki create a duplicate deck or model instead of
updating the existing one.

## 3. Deck (top level)

| Key | Value | Notes |
|---|---|---|
| `__type__` | `"Deck"` | |
| `crowdanki_uuid` | see above | stable identity |
| `name` | `"Jerrie's Thai"` | |
| `desc` | HTML string | links to the shared-deck page on AnkiWeb |
| `mid` | `1512527672081` | legacy Anki model id, kept for compatibility |
| `deck_config_uuid` | see above | |
| `children` | `[]` | flat deck |
| `media_files` | `[]` | |
| `dyn` | `0` | not a filtered deck |
| `extendNew`, `extendRev` | `0` | |
| `desiredRetention` | `null` | deck-level override; unset |
| `newLimit`, `reviewLimit` | `null` | deck-level overrides; unset |
| `newLimitToday`, `reviewLimitToday` | `null` | |

The four `*Limit*` keys and `desiredRetention` are per-deck overrides of the
config below. All `null` means "inherit from the deck config".

## 4. DeckConfig

One config named `"Default"`. Scheduling settings, not content — **tooling should
not touch this.**

- **New cards**: 20/day, learning steps `[1.0, 10.0]` minutes, initial ease 2500
- **Reviews**: 200/day, max interval 36,500 days, `ease4` 1.3, `hardFactor` 1.2
- **Lapses**: relearn step `[10.0]`, leech threshold **8** lapses,
  `leechAction: 1` (tag only, do not suspend), `mult: 0.0`
- **Retention**: `desiredRetention: 0.9`, `sm2Retention: 0.9`
- **`maxTaken`**: 60s

**The deck is on SM-2, not FSRS.** `fsrsWeights`, `fsrsParams5`, and
`fsrsParams6` are all empty arrays. `desiredRetention: 0.9` is present but inert
without FSRS parameters — don't read it as evidence FSRS is enabled.

## 5. NoteModel — "Thai Vocab"

`type: 0` (standard note type, not cloze). `sortf: 0` — the browser sorts by
`word_eng`.

### 5.1 Fields

Field order is the contract: `Note.fields` is a positional array, so **ordinal is
the only thing that matters**. Renaming a field is safe for tooling that indexes
by position; reordering or inserting a field silently corrupts every note.

| ord | Name | Anki field `id` |
|---|---|---|
| 0 | `word_eng` | `null` |
| 1 | `word_tha` | `null` |
| 2 | `word_phonetic` | `null` |
| 3 | `form` | `null` |
| 4 | `context_usage` | `-4525169586367188468` |
| 5 | `notes` | `6309313746704636538` |
| 6 | `sentence_tha` | `null` |
| 7 | `sentence_eng` | `null` |
| 8 | `near_synonyms` | `6533758030327695368` |
| 9 | `classifier` | `2267586652477626457` |

(Field *content* conventions live in [`notes.md`](notes.md).)

All fields share `font: "Arial"`, `size: 20`, `rtl: false`, `sticky: false`,
`plainText: false`, `preventDeletion: false`, `excludeFromSearch: false`.

The four fields with a non-`null` `id` were added to the model later than the
original six — that is the only meaning of the split, and it has no runtime
effect.

### 5.2 Card templates

Two templates, so each note generates **two cards**:

| ord | Name | Prompt shows |
|---|---|---|
| 0 | `Eng -> Thai` | `word_eng`, `form`, `sentence_eng` |
| 1 | `Thai -> Eng` | `word_tha`, `form`, `sentence_tha` |

Both answers render the same block sequence, each block wrapped in a
`{{#field}}…{{/field}}` conditional so empty fields vanish:

1. Word line — Thai (bold) + `word_phonetic` in parens + English + `(form)`
2. **Example Sentences** — `sentence_eng`, `<hr>`, `sentence_tha`
   (requires *both* fields non-empty)
3. **Context and Usage** — `context_usage`
4. **Notes** — `notes`
5. **Near Synonyms** — `near_synonyms`

**`classifier` (ord 9) is not referenced by either template.** It is stored but
never displayed. Note that if it is ever wired in, the `{{#classifier}}`
conditional will **not** suppress the 2,129 notes holding the literal `"N/A"` —
those cards would render "N/A". See [`cleanup-backlog.md`](cleanup-backlog.md).

`bqfmt` is `{{word_eng}}` on both templates (browser display); `bafmt` is empty.

### 5.3 `req`

```json
[[0, "any", [0, 3, 7]],
 [1, "any", [1, 3, 6]]]
```

Anki's generated card-existence rules: card 0 exists if any of fields 0/3/7 is
non-empty, card 1 if any of 1/3/6 is. Regenerated by Anki on import — do not
hand-edit.

### 5.4 CSS

Base card styling is Arial 16px, black on white. The CSS also defines a `#hint`
show/hide widget (`.hidden`/`.shown`, `.trigger`/`.payload`). **No template uses
it** — dead styling left over from an earlier template design.

### 5.5 LaTeX

`latexPre`/`latexPost` are Anki's stock article preamble. `latexsvg: false`. No
note uses LaTeX.
