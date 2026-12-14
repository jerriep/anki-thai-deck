# Future enhancements

Ideas that are **not defects** and have been deliberately deferred. Do not start any of these without being asked.

## Implemented on 2026-12-14

- `register`, `components`, `confusables`, and `frequency` fields added to the note model (`ord 10–13`).
- Interleaved Thai/English example sentences and register badges wired into both card templates.

## Still deferred

### 1. FSRS

The deck is currently on SM-2 (`fsrsWeights`, `fsrsParams5`, and `fsrsParams6` are all empty). Switching to FSRS is a settings change inside Anki with no repo work required beyond the `deck_configurations` hunk on the next export.
