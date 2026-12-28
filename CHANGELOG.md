# Changelog

## 1.9.1 — LightRAG index, install locations

### Fixed
- Graph engine LightRAG: the vector index could not be saved with
  `nomic-embed-text`. LightRAG's Ollama function is fixed to 1024
  dimensions and the model returns 768; Thicket now passes the plain
  function with the real size.

### Docs
- README and QUICKSTART describe the system install: `/opt/Thicket`
  with `/usr/bin/thicket` (what the OscillateOS spell installs), next
  to the `/mnt/AI` venv setup.
- CHANGELOG 1.9.0 wording (DuckDB vss line).
- QUICKSTART: the `~/.local/bin/thicket` and `/mnt/AI/tools/bin/thicket`
  launchers come from `scripts/bootstrap_sources.sh`; the plain pip
  steps write none.

## 1.9.0 — every control does what it says

### Fixed
- Console: graph engine, MinIO archive, Archive sources (bz2), Skip
  unchanged, MAX MB, NOTES DIR and FILTER were never passed to the
  ingest — the run used the defaults. All of them reach the pipeline
  now, and the worker processes exactly the files the queue shows.
- Skip unchanged + archive: the manifest hashed the source after the
  archive stage had moved it, so every archived file ended ERROR. The
  hash is taken before the stages; the manifest is read once per run
  and written atomically.
- Vault notes: sources were told apart by file name only, so
  same-named files in different folders (README.md, __init__.py)
  overwrote one note. `source_file` records the path inside IN; notes
  written by earlier versions are reclaimed by top-level sources.
- Chunker: a code fence closed at any line starting with three
  backticks, so a ```` fence holding ``` (or a nested ```python line)
  split early. Closing follows CommonMark (same character, at least as
  long, nothing else on the line). Code files are wrapped in a fence
  longer than any backtick run inside them.
- Oversized code blocks gained a last window holding only the two
  overlap lines already indexed.
- LightRAG engine had no finalize(): every LightRAG batch logged
  "ERROR finalizing graph". Graphify re-staged an unchanged document
  as a second file on every run.
- The vector store was never closed after a run, so an embedded
  Milvus Lite database stayed locked for the following search.
- Weaviate got Qdrant's port 6333 from the CLI unless --port was
  given; each service target now has its own default port.
- Install hints named extras that do not exist (thicket[chromadb],
  thicket[pymilvus], thicket[psycopg], ...).
- Graph readiness in the console checked LightRAG even with Graphify
  selected. ASK's schema prompt said vector(384) whatever the model.
- --no-vault with --target obsidian ran a queue that did nothing; it
  is now refused with a message.

### Security
- ASK refuses everything but a single read statement (SELECT / WITH /
  SHOW / EXPLAIN / DESCRIBE, no data-changing keyword) before vanna's
  runner reaches the database. Before, "read-only" was only a request
  in the prompt.
- DuckDB does not run INSTALL vss (a runtime download of a binary
  extension); vss is loaded only when already installed.
- DuckDB / sqlite-vec collection names are quoted identifiers.

### Changed
- The probe and dry-run honour OLLAMA_HOST, like the graph and ask
  clients. Dry-run lists every ready vector target.
- bootstrap_sources.sh checks for git, gcc, make and python3 and stops
  with the missing list instead of running `sudo pacman`; its rm calls
  are guarded.
- Queue table shows each file's path inside IN and sizes under 1 KiB
  in bytes; MINIO and ARCHIVE stages have colors.
- scripts/smoke_gui.py runs a real notes-only ingest through the
  window (it injected made-up rows before); the screenshot path is an
  argument.
- Links point to https://github.com/dcosnet/Thicket.

## 1.8.1 — production gate

- Live functionality matrix (`scripts/func_test.py`): every destination,
  both graph engines, both archives, ask on both SQL targets — 18/18.
- Fixed: LanceDB schema stability (JSON-string payloads), pgvector
  per-document rollback, MariaDB stale-dimension guard, Weaviate IPv4
  pin, LightRAG ≥ 1.5 async lifecycle, Milvus Lite lock release
  (`close()` lifecycle + open retry).
- `pyflakes` clean across package, scripts, and tests.

## 1.8.0 — the workstation's filesystem

- `/mnt/AI` layout awareness: `corpus/cold` → IN, `corpus/hot` → vault,
  `corpus/archive` for the bz2 stage; `THICKET_AI_ROOT` override.
- `~` and `$VAR` expansion through one shared `expand_path`.

## 1.7.x — destinations, not stages

- TARGET selects the destination: `obsidian` (notes only) or any vector
  store (notes + that store). Vault/vector checkboxes removed.
- Sources are never deleted: archive stage moves verified sources to
  `ingested-archive/` and bzip2-compresses them (streaming, level 9).
- Skip-unchanged (content-hash manifest), MAX MB guard, custom notes dir.
- Dynamic Paths panel: live OUT resolution per target; status footer
  follows the target selector; per-target connection hints.

## 1.5.0–1.6.0 — technical corpora

- Code-preserving chunker: fenced blocks atomic with language tags,
  paragraph-aligned prose, shebang-safe headings, line-windowed
  oversized blocks.
- 21 source/config extensions ingest as language-tagged listings.
- Embedder catalog: jina-code default (English + code), bge-base,
  bge-small; chunk payloads carry `chunk_kind` / `lang`.

## 1.4.0 — graphs, ask, objects

- Graphify engine beside LightRAG (`--graph-engine`).
- ASK: natural-language SQL over pgvector/MariaDB corpora (Vanna 2
  agent + Ollama; CLI and console).
- MinIO archive stage (object storage for originals).

## 1.2.0–1.3.0 — ten vector targets

- qdrant, chroma, lancedb, faiss, milvus, weaviate, pgvector, duckdb,
  sqlite-vec, mariadb — one registry, one payload schema, cosine-score
  parity to four decimals.

## 1.0.0–1.1.0 — the console

- MMD3 console (OpenTranscode lineage): LED queue table, phosphor log,
  knobs, live probe. Qt-free pipeline core shared by GUI and CLI.
