# Cleanup backlog

Known content problems in `Jerrie's_Thai/deck.json`, as a work list rather than a
schema description. This is the agenda for a cleanup pass, not a spec — nothing
here is a rule to enforce until it is decided.

Field conventions and the invariants a cleanup must preserve are in
[`notes.md`](notes.md).

Findings from the 2026-08-25 analysis (2,788 notes). Counts are from that
snapshot.

## Open items

### 1. Romanisation drifts between fields

`word_phonetic` is internally consistent, but romanisations embedded in prose
inside `classifier` and `near_synonyms` drift from that scheme: `ตัว` appears as
both `dtuua` and `tua`; tone marks are sometimes dropped (`tɔɔn` vs `tɔ̀ɔ`).

**Fix:** normalise embedded romanisations to the `word_phonetic` scheme
(Paiboon-style, see [`notes.md`](notes.md) §5). Mechanical where the same word
already appears in some note's `word_phonetic`; needs judgement otherwise.

**Status:** open, not started.

### 2. `classifier` `"N/A"` sentinel

2,129 of 2,788 notes hold the literal string `"N/A"` instead of an empty value.
Invisible today because no card template renders `classifier` — but if it is ever
wired into the templates, `{{#classifier}}` will not suppress these and 2,129
cards will display "N/A".

**Options:** replace the sentinel with `""` (breaks invariant 2, "no field is the
empty string" — that invariant would need restating), or leave it and make the
template use `{{^…}}`/explicit filtering, or leave it and never render the field.

**Status:** open — needs a decision before it can be actioned.

### 3. `context_usage` shape is ~78% consistent

607 notes do not open with `- <strong>Meaning 1`. Any parser that assumes the
`Meaning N` structure must degrade gracefully.

**Fix:** decide whether the `Meaning N` shape is the intended standard. If yes,
reformat the 607; if no, this stops being a defect and the parsers get the
tolerance instead.

**Status:** open — needs a decision first.

### 4. `form` vocabulary has a singleton tail

Five values used once each — `directional verb`, `modal particle`, `prefix`,
`quantifier`, `question word` — plus the `adjective` (19) / `stative verb` (405)
overlap, where Thai convention would put most English "adjectives" under
`stative verb`.

**Question:** should `form` be a closed controlled vocabulary, and if so what is
in it? Folding the singletons into the main values is the obvious move, but
`question word` and `classifier` are genuinely distinct Thai categories and may
be worth keeping. **This is a decision for Jerrie, not a defect to auto-fix.**

**Status:** open question.

### 5. `near_synonyms` colon placement varies

`<strong>คำ (rom):</strong>` and `<strong>คำ (rom)</strong>:` both occur. 7 notes
hold the literal string `"N/A"` in this field.

**Fix:** pick one and normalise. Purely mechanical.

**Status:** open, not started — good first cleanup task.

### 6. Dead CSS in the note model

The `#hint` show/hide widget in the model CSS (`.hidden`/`.shown`,
`.trigger`/`.payload`) is used by neither card template — left over from an
earlier template design. Safe to remove, harmless to keep. See
[`deck-structure.md`](deck-structure.md) §5.4.

**Status:** open, cosmetic.

### 7. Recurrence risk from the Feb 2026 guid incident

If the .NET enrichment app's insert path still bypasses `col.add_note()` (or
still emits notes with an empty `guid` into the CrowdAnki JSON), the next
enrichment run reintroduces the problem repaired on 2026-08-25. See
[`history/guid-repair-2026-02.md`](history/guid-repair-2026-02.md).

**Status:** unconfirmed — the app has not been checked since the repair.

## Not defects

Recorded here because they look like bugs and get "fixed" by well-meaning
tooling:

- **Repeated `word_tha`** — homographs are deliberately separate notes. Never
  auto-deduplicate. See [`notes.md`](notes.md) §5.
- **`usn = 0` on a note** — a normal post-full-sync state, carried by 2,031
  untouched notes dating to 2017. Not a sign of a bad write.

## Out of scope, unresolved

- The `Thai Consonants [TH, EN, CA]` deck (44 notes, separate `Thai Alphabet`
  note type) exists in the Anki collection but is not in this repo. Whether it
  should be exported here is undecided.
