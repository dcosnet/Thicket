"""Thicket — super-ingest + RAG console.

Feed it documents; it grows a thicket: dense, interconnected,
searchable knowledge.

Batch-import PDF / EPUB / Markdown / plain-text documents into a
three-stage "second brain" pipeline:

  1. Obsidian vault notes (normalized Markdown + YAML frontmatter)
  2. Qdrant vector index (FastEmbed local embeddings)
  3. Optional LightRAG knowledge graph (Ollama entity extraction)

GUI is a PySide6 retro-futuristic console (MMD3 lineage, shared with
OpenTranscode). A headless CLI path (``thicket --ingest ... --vault
...``) drives the exact same core modules without Qt.
"""

__version__ = "1.8.1"
__all__ = ["__version__"]
