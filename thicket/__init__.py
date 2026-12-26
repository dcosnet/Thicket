"""Thicket — super-ingest + RAG console.

Feed it documents; it grows a thicket: dense, interconnected,
searchable knowledge.

Batch-import PDF / EPUB / Markdown / plain-text documents into a
"second brain" pipeline:

  1. Obsidian vault notes (normalized Markdown + YAML frontmatter)
  2. A vector index in one of ten stores (FastEmbed local embeddings)
  3. Optional knowledge graph: LightRAG or Graphify (local Ollama)
  4. Optional archives: MinIO objects, bz2 copies of the sources

GUI is a PySide6 retro-futuristic console (MMD3 lineage, shared with
OpenTranscode). A headless CLI path (``thicket --ingest ... --vault
...``) drives the exact same core modules without Qt.
"""

__version__ = "1.9.0"
__all__ = ["__version__"]
