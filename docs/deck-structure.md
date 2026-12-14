# Deck container structure

The parts of `Jerrie's_Thai/deck.json` that are *not* notes: file layout, the object model, the deck, the deck config, and the note model with its card templates.

**Adding or cleaning cards does not require any of this.** Read it when changing a card template, adding or reordering a field, or debugging an import. For note work see [`notes.md`](notes.md).

Updated 2026-12-14.

## 1. File layout

```
Jerrie's_Thai/
├── deck.json     ~8.5 MB, 2,851 notes
└── media/        empty — the deck has no recorded audio or images
```

`deck.json` is a single JSON object. CrowdAnki writes it with **4-space indentation, keys in alphabetical order, UTF-8 characters, and no trailing newline**:

```python
json.dump(deck, f, ensure_ascii=False, indent=4, sort_keys=True)
```

`media/` is empty and `media_files` is `[]` — audio is Anki's built-in TTS (§5.2), synthesised on-device at review time.

## 2. Object model

Every object carries a `__type__` discriminator:

```
Deck
├── deck_configurations: [ DeckConfig ]        (1 entry)
├── note_models:         [ NoteModel ]         (1 entry)
├── notes:               [ Note ]              (2,851 entries)
└── children:            [ Deck ]              (empty — flat deck)
```

Cross-references are by UUID — **never regenerate them**:

- Deck: `50a2e1a9-f9b8-11f0-b3d0-841b77e4b195`
- DeckConfig: `50a308ce-f9b8-11f0-903d-841b77e4b195`
- NoteModel ("Thai Vocab"): `50a3cc1c-f9b8-11f0-aa2d-841b77e4b195`

## 3. DeckConfig

One config named `"Default"`. Scheduling settings, not content — **tooling should not touch this.**

- **New cards**: 20/day, learning steps `[1.0, 10.0]` minutes, initial ease 2500
- **Reviews**: 200/day, max interval 36,500 days, `ease4` 1.3, `hardFactor` 1.2
- **Lapses**: relearn step `[10.0]`, leech threshold **8**, `leechAction: 1` (tag only, do not suspend)
- **Audio**: `autoplay: false`, `replayq: true`
- **Scheduler**: SM-2 (`fsrsWeights`, `fsrsParams5`, `fsrsParams6` are empty)

## 4. NoteModel — "Thai Vocab"

`type: 0` (standard note type). `sortf: 0` (browser sorts by `word_eng`).

### 4.1 Fields (14 positional strings)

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
| 10 | `register` | `-1643928480519951487` |
| 11 | `components` | `-2003715471902296233` |
| 12 | `confusables` | `7842875788132965796` |
| 13 | `frequency` | `-5379474536146138629` |

### 4.2 Card templates

Two templates, generating **two cards per note**:

| ord | Name | Prompt shows |
|---|---|---|
| 0 | `Eng -> Thai` | `word_eng`, `form`, and `register` (when non-empty: `form · register`) |
| 1 | `Thai -> Eng` | `word_tha`, `form` (`register` stays hidden until reveal) |

Both answers render the same block sequence, hiding any empty field:

1. **Prompt block** — headword, `{{tts th_TH:word_tha}}` replay button, `word_phonetic`, gloss, and `form · register`
2. **Sublines** — `Parts: {{components}}` and `Classifier: {{classifier}}` (each shown only when non-empty)
3. **Example sentences** — `sentence_tha` and `sentence_eng` interleaved pair-by-pair (each Thai sentence directly above its dimmed English gloss) via a small inline script, with automatic fallback to stacked blocks if JS is unavailable or counts differ
4. **Collapsed reference sections (`<details>`)** — `Context & usage` (`context_usage`), `Compare with` (`near_synonyms`), `Confusables` (`confusables`), and `Notes` (`notes`), all closed by default

`frequency` is intentionally not displayed on the card; it is for sorting and filtering in Anki's browser.

### 4.3 CSS

**The CSS names no colours** so light and dark themes work automatically across Desktop, AnkiMobile, and AnkiDroid. Muted elements use `opacity` and borders inherit `currentColor`.

Type sizes use `clamp(min, vw, max)` so wide desktop windows and iPhone screens both scale comfortably. Thai script uses `.thai` (`Noto Sans Thai`, `IBM Plex Sans Thai`, `Leelawadee UI`, `Thonburi`, `Sarabun`) with generous line-height (`1.85–2.05`) so stacked tone marks and vowels never collide.
