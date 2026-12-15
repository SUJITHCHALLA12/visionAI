# ADR-0001: Memory store — JSON source of truth + SQLite FTS5 index

- Status: Accepted
- Date: 2026-12-16

## Context

Vision's persistent memory (profile, per-project state, notes) is the
asset that compounds: it must survive crashes, stay readable and
correctable by its owner, and be searchable from prompts. Phase 0/1 runs
on one personal machine for one user; there is no server and no second
writer. Memory is written deliberately (notes the owner asked to keep),
so volume grows slowly — thousands of notes, not millions of rows.

## Decision

One JSON file (`data/memory.json`, three sections: `profile`,
`projects`, `notes`) is the **source of truth**. Writes are atomic
(temp file + rename), so a crash cannot corrupt it. A sidecar SQLite
FTS5 index (`data/memory.index.db`) provides BM25-ranked full-text
search; it is a derived cache, rebuilt automatically whenever the JSON
changes (detected by a content signature), and search falls back to
keyword scoring if FTS5 is unavailable. Deleting the index loses
nothing.

## Alternatives considered

- **SQLite as the primary store** — stronger querying and concurrent
  access, but the memory stops being a file the owner can open, read,
  diff, and hand-correct, which is a core product rule for Vision.
  Schema migrations also become a tax on every phase.
- **Plain Markdown/notes files** — maximally readable, but structured
  profile/project state and reliable programmatic updates get awkward,
  and search needs an index anyway.
- **Vector database / embeddings first** — semantic recall is attractive
  later, but it adds a model dependency and an opaque store before the
  note volume justifies it. Keyword + BM25 covers Phase 0/1 recall.
- **Cloud database** — contradicts the local-first design and puts the
  most personal data Vision holds on someone else's machine.

## Consequences

- Memory is inspectable, backup-friendly (copy one file), and diffable.
- Whole-file rewrite on each save is fine at personal scale; it is the
  first thing that stops scaling.
- Search quality is lexical (BM25), not semantic — paraphrases can miss.
- No concurrent writers: a second Vision process writing at the same
  time could lose an update (last rename wins).

## Migration trigger

Revisit when any of these becomes true: memory file grows past a few MB
or saves feel slow; a second device/process must write memory
(multi-device sync); recall quality demonstrably needs semantic search;
or connectors start writing high-volume structured records. The likely
path then is SQLite as primary store (keeping a JSON/Markdown export for
inspectability), with embeddings added as another derived index — the
same source-of-truth-plus-derived-index shape as today.
