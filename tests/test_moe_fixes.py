"""Regression tests for the 1.9.0 fixes (each failed on 1.8.1)."""

from __future__ import annotations

import dataclasses

import pytest

from thicket import vector_stores
from thicket.ask_vanna import read_only_reason, target_ddl
from thicket.chunker import ContextualChunker
from thicket.cli import main as cli_main
from thicket.env_probe import EnvProbe, ollama_base_url
from thicket.extractors import DocumentExtractor, code_fence
from thicket.graph_store import GraphifyGraphStore, LightRAGGraphStore
from thicket.pipeline_core import IngestConfig, IngestPipeline, PipelineCallbacks


def _statuses(config, files=None):
    seen: list[tuple[str, str]] = []
    cb = PipelineCallbacks(file_status=lambda p, s: seen.append((p, s)))
    ok, fail = IngestPipeline(config, cb).run(files)
    return ok, fail, seen


# ── pipeline ──

def test_skip_unchanged_with_archive_does_not_fail(sample_docs, vault, tmp_path):
    """The archive stage moves the source; the manifest hash must not
    re-read it afterwards (1.8.1 marked every file ERROR)."""
    config = IngestConfig(input_dir=sample_docs, vault_dir=vault,
                          use_qdrant=False, skip_unchanged=True,
                          use_fs_archive=True, archive_dir=tmp_path / "arch")
    ok, fail, seen = _statuses(config)
    assert (ok, fail) == (2, 0)
    assert "ERROR" not in [s for _, s in seen]
    assert len(list((tmp_path / "arch").glob("*.bz2"))) == 2


def test_skip_unchanged_second_run_skips(sample_docs, vault):
    config = IngestConfig(input_dir=sample_docs, vault_dir=vault,
                          use_qdrant=False, skip_unchanged=True)
    _statuses(config)
    _, _, seen = _statuses(config)
    assert [s for _, s in seen if s in ("DONE", "SKIP")] == ["SKIP", "SKIP"]


def test_same_named_sources_in_subfolders_get_separate_notes(tmp_path, vault):
    src = tmp_path / "in"
    for sub, body in (("alpha", "Alpha service."), ("beta", "Beta service.")):
        (src / sub).mkdir(parents=True)
        (src / sub / "README.md").write_text(body, encoding="utf-8")
    config = IngestConfig(input_dir=src, vault_dir=vault, use_qdrant=False)
    ok, fail, _ = _statuses(config)
    notes = sorted((vault / "Ingested_Brain").glob("*.md"))
    assert (ok, fail) == (2, 0)
    assert len(notes) == 2
    bodies = " ".join(n.read_text(encoding="utf-8") for n in notes)
    assert "Alpha service." in bodies and "Beta service." in bodies
    assert 'source_file: "alpha/README.md"' in bodies


def test_reingest_reuses_the_same_note(tmp_path, vault):
    src = tmp_path / "in"
    (src / "a").mkdir(parents=True)
    (src / "a" / "README.md").write_text("v1", encoding="utf-8")
    config = IngestConfig(input_dir=src, vault_dir=vault, use_qdrant=False)
    _statuses(config)
    (src / "a" / "README.md").write_text("v2", encoding="utf-8")
    _statuses(config)
    notes = list((vault / "Ingested_Brain").glob("*.md"))
    assert len(notes) == 1 and "v2" in notes[0].read_text(encoding="utf-8")


def test_pipeline_closes_the_store(sample_docs, vault, monkeypatch):
    closed = []

    class FakeStore:
        def set_embedder(self, engine): pass
        def ensure_collection(self): pass
        def replace_document(self, title, rel, chunks): return len(chunks)
        def close(self): closed.append(True)

    monkeypatch.setattr("thicket.pipeline_core.create_store",
                        lambda *a, **k: FakeStore())
    monkeypatch.setattr(IngestPipeline, "_get_engine", lambda self: object())
    config = IngestConfig(input_dir=sample_docs, vault_dir=vault)
    ok, fail, _ = _statuses(config)
    assert (ok, fail) == (2, 0)
    assert closed == [True]


def test_config_has_work():
    off = IngestConfig(input_dir=".", vault_dir=".", use_vault=False,
                       use_qdrant=False)
    assert not off.has_work()
    assert IngestConfig(input_dir=".", vault_dir=".").has_work()


# ── chunker / extractors ──

def test_longer_fence_keeps_inner_backticks():
    text = "intro\n\n````md\nexample:\n```python\nx = 1\n```\n````\n\nafter\n"
    chunks = ContextualChunker(chunk_size=400).chunk("T", text)
    code = [c for c in chunks if c.kind == "code"]
    assert len(code) == 1
    assert "```python" in code[0].text and code[0].text.endswith("```")


def test_oversized_code_has_no_duplicate_tail_window():
    """1.8.1 appended a last window holding only the two overlap lines
    already at the end of the previous window."""
    lines = [f"line{i} " + "w " * 9 for i in range(12)]   # 10 words each
    chunks = ContextualChunker(chunk_size=20)._code_chunks(
        "T", "H", "\n".join(lines), "sh")
    windows = [c.text.split("\n") for c in chunks]
    assert windows[-1][-1] == lines[-1]
    assert all(later != earlier[-2:]
               for earlier, later in zip(windows, windows[1:]))


def test_code_file_with_backticks_stays_one_listing(tmp_path):
    src = tmp_path / "doc_tool.py"
    src.write_text('HELP = """\n```sh\nrun\n```\n"""\n', encoding="utf-8")
    title, text = DocumentExtractor.extract(src)
    assert title == "Doc Tool"
    assert text.startswith("````python\n") and text.endswith("\n````")
    chunks = ContextualChunker().chunk(title, text)
    assert [c.kind for c in chunks] == ["code"]
    assert code_fence("no ticks") == "```"


def test_dunder_file_title_is_trimmed(tmp_path):
    src = tmp_path / "__init__.py"
    src.write_text("x = 1\n", encoding="utf-8")
    assert DocumentExtractor.extract(src)[0] == "Init"


# ── graph engines ──

def test_lightrag_engine_has_finalize():
    """run() calls finalize() on every engine; 1.8.1 logged an ERROR
    for each LightRAG batch."""
    assert callable(getattr(LightRAGGraphStore, "finalize", None))


def test_graphify_restaging_same_document_is_not_duplicated(tmp_path):
    store = object.__new__(GraphifyGraphStore)
    store.corpus_dir = tmp_path
    store._staged = 0
    store.ingest_document("Guide", "same text")
    store.ingest_document("Guide", "same text")
    assert len(list(tmp_path.glob("*.md"))) == 1
    store.ingest_document("Guide", "other text")
    assert len(list(tmp_path.glob("*.md"))) == 2


# ── vector stores ──

def test_service_targets_get_their_own_default_port(monkeypatch):
    seen = {}
    spec = vector_stores.TARGETS["weaviate"]
    monkeypatch.setitem(vector_stores.TARGETS, "weaviate", dataclasses.replace(
        spec, factory=lambda **kw: seen.update(kw)))
    vector_stores.create_store("weaviate", collection="c", dim=8)
    assert seen["port"] == 8080
    vector_stores.create_store("weaviate", collection="c", dim=8, port=9090)
    assert seen["port"] == 9090


def test_missing_module_hint_names_the_real_extra(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def fail_pymilvus(name, *a, **k):
        if name == "pymilvus":
            raise ImportError("no pymilvus")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fail_pymilvus)
    store = vector_stores.BaseVectorStore("c", 8)
    with pytest.raises(vector_stores.VectorStoreError, match=r"thicket\[milvus\]"):
        store._require_module("pymilvus")


def test_quote_ident_escapes_quotes():
    assert vector_stores._quote_ident('a"b') == '"a""b"'


# ── ask ──

@pytest.mark.parametrize("sql", [
    "SELECT payload->>'document_title' FROM \"second_brain\" LIMIT 5",
    "with t as (select 1) select * from t;",
    "SELECT 'drop table x' AS s",          # keyword inside a string
    "EXPLAIN SELECT 1",
    "SELECT update_count FROM t",           # identifier, not a keyword
])
def test_read_only_sql_accepted(sql):
    assert read_only_reason(sql) is None


@pytest.mark.parametrize("sql", [
    "DROP TABLE second_brain",
    "SELECT 1; DELETE FROM t",
    "WITH d AS (DELETE FROM t RETURNING *) SELECT * FROM d",
    "SELECT * INTO OUTFILE '/tmp/x' FROM t",
    "UPDATE t SET a = 1",
    "",
    "/* x */ insert into t values (1)",
])
def test_writes_refused(sql):
    assert read_only_reason(sql) is not None


def test_ddl_uses_the_model_dimension():
    assert "vector(768)" in target_ddl("pgvector")
    assert "VECTOR(384)" in target_ddl("mariadb", dim=384)
    assert "source_path" in target_ddl("pgvector")


# ── probe / CLI ──

@pytest.mark.parametrize("raw,expected", [
    (None, "http://localhost:11434"),
    ("gpu-box", "http://gpu-box:11434"),
    ("gpu-box:9999", "http://gpu-box:9999"),
    ("https://ollama.lan/", "https://ollama.lan:11434"),
])
def test_ollama_base_url(raw, expected, monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    assert ollama_base_url(raw) == expected


def test_ollama_host_env_is_used(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:12345")
    assert ollama_base_url() == "http://127.0.0.1:12345"


def test_graph_readiness_follows_the_engine():
    env = EnvProbe(modules={"lightrag": False, "graphify": True}, ollama_up=True)
    assert env.graph_ready("graphify")
    assert not env.graph_ready("lightrag")
    assert not env.graph_ready("nope")


def test_cli_nothing_to_do(sample_docs, vault, capsys):
    rc = cli_main(["--ingest", str(sample_docs), "--vault", str(vault),
                   "--target", "obsidian", "--no-vault"])
    assert rc == 1
    assert "nothing to do" in capsys.readouterr().err
