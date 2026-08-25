# RESOLVED — 571 notes had an empty `guid` (Feb 2026, repaired 2026-08-25)

Forensic record. The operational rule this produced — *never write a note without
a guid* — lives in [`../notes.md`](../notes.md) §1.1, which is the only part you
need in normal work. Read this if the problem recurs or you are auditing the
enrichment app.

## What happened

Between 2026-02-03 and 2026-02-06, a .NET enrichment app added 571 new notes to
the collection. It used CrowdAnki to read the deck, but inserted the new notes in
a way that bypassed Anki's note-creation path, which always assigns a guid. The
result was 571 notes with `guid: ""`.

The 2,261 notes created between 2017 and 2025 were unaffected — a clean split
with no overlap, which is what identified the cause. The same February project
also added the four later fields to the note model (`context_usage`, `notes`,
`near_synonyms`, `classifier`) and tagged every note `ai:enriched`.

## Why it mattered

CrowdAnki resolves an incoming note with `db.scalar`, which returns the first
matching row:

```python
def get_note(self, uuid: str):
    query = "select id from notes where guid=?"
    note_id = self.collection.db.scalar(query, uuid)
```

Every blank guid resolved to the *same* note. Verified empirically rather than
inferred: replaying CrowdAnki's `save_to_collection` against a throwaway
collection, four notes with `guid: ""` imported into an empty collection produced
**one** note, holding the last one's content.

The two failure modes:

- **Fresh machine** — cloning this repo and importing would have yielded ~2,218
  notes out of 2,788. Roughly 570 words gone.
- **Existing collection** — 570 notes silently fail to update while the one
  survivor is overwritten repeatedly, ending up with the wrong content attached
  to real review history. No error, no warning.

The second is the dangerous one: not data loss you would notice, but data
divergence that looks like a successful import.

## Fix applied 2026-08-25

A repair script assigned a fresh `anki.utils.guid64()` to each of the 571 notes
via `col.update_notes()`, after an automatic `col.create_backup()`
(`backup-2026-08-25-07.23.22.colpkg`). Note ids never change, so all **9,330
reviews** on the affected cards stayed attached.

The change synced normally — AnkiWeb sync keys on note id and carries the guid in
the note row, so other devices updated in place with no duplicates. The
re-export produced a diff touching **only** 571 `"guid"` lines, `""` → a unique
value.

**Verified after:** 2,788 notes / 2,788 distinct guids / 0 empty, in both the
collection and the export. All eight invariants in [`../notes.md`](../notes.md)
§6 hold.

The repair script was deleted after use. It is trivially reproducible from the
description above if ever needed again.

## Note for future forensics

`usn = 0` is **not** a sign of a bad insert. 2,031 untouched notes dating to 2017
also carry it — it is a normal post-full-sync state. The blank guid was the only
real signal; creation-date clustering is what identified the cause.

## Recurrence risk — open

If the .NET app's insert path still bypasses `col.add_note()` (or still emits
notes with an empty guid into the CrowdAnki JSON), the next enrichment run
reintroduces this. Unconfirmed as of 2026-08-25. Tracked in
[`../cleanup-backlog.md`](../cleanup-backlog.md).
