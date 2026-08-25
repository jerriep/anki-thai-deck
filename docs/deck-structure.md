# Deck container structure

The parts of `Jerrie's_Thai/deck.json` that are *not* notes: file layout, the object model, the deck, the deck config, and the note model with its card templates.

**Adding or cleaning cards does not require any of this.** Read it when changing a card template, adding or reordering a field, or debugging an import. For note work see [`notes.md`](notes.md).

From the export of 2026-08-25.

## 1. File layout

```
Jerrie's_Thai/
├── deck.json     ~8.6 MB, ~56k lines
└── media/        empty — the deck has no audio or images
```

`deck.json` is a single JSON object. CrowdAnki writes it with **4-space indentation and keys in alphabetical order**. Any tool that rewrites the file must reproduce both:

```python
json.dump(deck, f, ensure_ascii=False, indent=4, sort_keys=True)
```

`media/` is empty and `media_files` is `[]` — and both stay that way even though the cards now speak. The deck's audio is Anki's built-in TTS (§5.2), which the device synthesises at review time and never writes to disk. If *recorded* audio is ever added, `media/` and `media_files` must be updated together.

## 2. Object model

Every object carries a `__type__` discriminator. The nesting is:

```
Deck
├── deck_configurations: [ DeckConfig ]        (1 entry)
├── note_models:         [ NoteModel ]         (1 entry)
├── notes:               [ Note ]              (2,795 entries)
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

These UUIDs are the deck's identity for import/merge. **Never regenerate them** — a changed UUID makes CrowdAnki create a duplicate deck or model instead of updating the existing one.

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

The four `*Limit*` keys and `desiredRetention` are per-deck overrides of the config below. All `null` means "inherit from the deck config".

## 4. DeckConfig

One config named `"Default"`. Scheduling settings, not content — **tooling should not touch this.**

- **New cards**: 20/day, learning steps `[1.0, 10.0]` minutes, initial ease 2500
- **Reviews**: 200/day, max interval 36,500 days, `ease4` 1.3, `hardFactor` 1.2
- **Lapses**: relearn step `[10.0]`, leech threshold **8** lapses, `leechAction: 1` (tag only, do not suspend), `mult: 0.0`
- **Retention**: `desiredRetention: 0.9`, `sm2Retention: 0.9`
- **Audio**: `autoplay: false` since 2026-08-25 — the TTS on each answer plays when you tap the replay button, not on reveal. `replayq: true`. This is the only lever for that behaviour; there is no template-side way to suppress autoplay, because Anki collects a side's AV tags when it renders them.
- **`maxTaken`**: 60s

`easyDaysPercentages` holds seven `1.0` values, meaning no adjustment on any day of the week. Anki wrote them itself the first time the deck options screen was saved; before that the array was empty. The two states are equivalent — don't read a change there as a scheduling edit.

**The preset is named "Default"**, so any other deck in the collection sitting on it shares every setting above, `autoplay` included.

**The deck is on SM-2, not FSRS.** `fsrsWeights`, `fsrsParams5`, and `fsrsParams6` are all empty arrays. `desiredRetention: 0.9` is present but inert without FSRS parameters — don't read it as evidence FSRS is enabled.

## 5. NoteModel — "Thai Vocab"

`type: 0` (standard note type, not cloze). `sortf: 0` — the browser sorts by `word_eng`.

### 5.1 Fields

Field order is the contract: `Note.fields` is a positional array, so **ordinal is the only thing that matters**. Renaming a field is safe for tooling that indexes by position; reordering or inserting a field silently corrupts every note.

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

All fields share `font: "Arial"`, `size: 20`, `rtl: false`, `sticky: false`, `plainText: false`, `preventDeletion: false`, `excludeFromSearch: false`.

The four fields with a non-`null` `id` were added to the model later than the original six — that is the only meaning of the split, and it has no runtime effect.

### 5.2 Card templates

Two templates, so each note generates **two cards**:

| ord | Name | Prompt shows |
|---|---|---|
| 0 | `Eng -> Thai` | `word_eng`, `form` |
| 1 | `Thai -> Eng` | `word_tha`, `form` |

**The prompt is the word and its role, nothing else.** Both fronts used to render the full example-sentence list as well; on a note with eleven sentences that put the whole card in front of you before you had attempted recall. Moved to the answer on 2026-08-25.

Both answers render the same block sequence, each block wrapped in a `{{#field}}…{{/field}}` conditional so empty fields vanish:

1. Word line — Thai, the TTS replay button, `word_phonetic`, English, `form` (order differs by template: each leads with the side you were just asked to recall)
2. **Classifier** — `classifier`, one line, hidden when the field is empty
3. **Example sentences** — `sentence_tha`, then `sentence_eng` as a dimmed gloss (requires *both* fields non-empty)
4. `context_usage`, `notes` and `near_synonyms`, each inside its own `<details>` element, collapsed by default

Blocks 1–3 are the review surface; block 4 is reference material one click away. `<details>` is native HTML, needs no JavaScript, and resets to closed on every card. Before 2026-08-25 all three reference fields rendered in full on every answer — an average of 2,200 characters per card.

**`classifier` (ord 9) is rendered as of 2026-08-25.** It had been stored on every note and displayed by neither template. Its `{{#classifier}}` conditional tests for emptiness, which is why the field's old `"N/A"` sentinel was cleared deck-wide in the same pass — see [`notes.md`](notes.md) §6.

**The answers speak; the questions are silent.** Both `afmt` carry `{{tts th_TH:word_tha}}` inside a `<div class="say">`, directly beneath `{{word_tha}}`, added 2026-08-25. Neither `qfmt` does, and that is deliberate: on `Thai -> Eng` the Thai word *is* the prompt, so speaking it there would read the tone marks aloud before you had tried to read them yourself. Placing the button above `word_phonetic` is the same idea — you hear the word, then read the romanisation as confirmation rather than as a spoiler.

The tag names the bare region code `th_TH` rather than a specific voice, so it resolves against whatever Thai voice the device has; pinning a voice name silences the card everywhere that voice is absent. iOS and Android each supply one once the language is installed. A Linux desktop needs `speech-dispatcher` and `espeak-ng`, and Anki enumerates voices only at process start, so it must be restarted after installing them — even then espeak-ng's Thai is rule-based and close to unusable for pronunciation practice.

`sentence_tha` is deliberately not spoken. Its items open with a literal `- ` that Anki does not strip before synthesis, and a single note can hold eleven of them, which would be read as one unbroken utterance. Revisit only if the pseudo-bullet convention changes.

Adding the tag did not touch `req`: Anki derives card-existence rules from front templates alone (§5.3).

`bqfmt` is `{{word_eng}}` on both templates (browser display); `bafmt` is empty.

### 5.3 `req`

```json
[[0, "any", [0, 3]],
 [1, "any", [1, 3]]]
```

Anki's generated card-existence rules: card 0 exists if either of fields 0/3 is non-empty, card 1 if either of 1/3 is. Regenerated by Anki on import — do not hand-edit. It shortened on 2026-08-25 when the sentence fields came off the two fronts; no card was orphaned, because `word_eng`, `word_tha` and `form` are non-empty on every note.

### 5.4 CSS

**The CSS names no colours.** That is deliberate: Anki supplies the foreground and background per theme, and the previous stylesheet hard-coded `color: black` and `background-color: white`, which forced the card back to white inside the app's dark chrome on AnkiDroid and AnkiMobile. Muted elements are set with `opacity` against the inherited text colour, and the rule above each `<details>` is a `border-top: 1px solid` with no colour, inheriting `currentColor`. Both themes resolve from one set of rules, with no `.nightMode` overrides.

Thai script gets its own rule — `.thai`, 26px on 2.05 line-height (40px for the headword), over a font stack of Noto Sans Thai / IBM Plex Sans Thai / Leelawadee UI / Thonburi / Sarabun. Thai stacks tone marks above the consonant and hangs vowels below, so at Arial's 16px and default leading the marks collide between rows — and the tone mark is the part you are reading the word for.

**Type sizes are `clamp()`, not fixed pixels.** Five rules — `.card`, `.eng`, `.phon`, `.thai` and `.thai.big` — are written `clamp(min, vw, max)` with the max set to the desktop size, so a wide window is unchanged while a phone scales down: on a 390px iPhone the headword resolves to roughly 31px instead of 40, and the Thai sentences to 22 instead of 26. This went in on 2026-08-25, after the fixed sizes turned out to be oversized on iOS — which is where the deck is actually reviewed, so that is the size that matters.

`.form`, `.cls`, `h4` and `summary` keep fixed 13–15px on purpose; they already sit at the floor of comfortable reading and have nothing to give. `.thai` keeps its 2.05 line-height at every size for the same reason the rule exists — crowded tone marks are worse at small sizes, not better.

`.say { margin-top: .4em; }` is the only rule for the TTS button; it just keeps the button off the bottom of the Thai word. `.prompt` is already centred and the stylesheet still names no colours, so the button inherits the theme like everything else.

The dead `#hint` show/hide widget was removed in the same pass; `<details>` now does the job it was written for.

### 5.5 LaTeX

`latexPre`/`latexPost` are Anki's stock article preamble. `latexsvg: false`. No note uses LaTeX.
