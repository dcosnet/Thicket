"""The console passes every pipeline control into the ingest config
(1.8.1 dropped graph engine, MinIO, archive, skip-unchanged, MAX MB,
NOTES DIR and the FILTER extensions)."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def window(app, monkeypatch):
    from thicket import ui_window

    captured = {}

    class CaptureWorker:
        def __init__(self, config, files=None):
            captured["config"], captured["files"] = config, files
            for name in ("log_msg", "file_status", "file_detail",
                         "progress_msg", "finished_queue"):
                setattr(self, name, _Signal())

        def start(self):
            captured["started"] = True

        def isRunning(self):
            return False

    class _Signal:
        def connect(self, _slot):
            pass

    class NoProbe:
        def __init__(self, *a, **k):
            self.log_msg = self.probe_done = _Signal()

        def start(self):
            pass

    monkeypatch.setattr(ui_window, "PipelineWorker", CaptureWorker)
    monkeypatch.setattr(ui_window, "ProbeWorker", NoProbe)
    win = ui_window.ThicketWindow()
    win.captured = captured
    yield win
    win.close()


def test_every_control_reaches_the_config(window, sample_docs, vault):
    (sample_docs / "skip.py").write_text("x = 1\n", encoding="utf-8")
    window.in_path_edit.setText(str(sample_docs))
    window.vault_path_edit.setText(str(vault))
    window.target_combo.setCurrentIndex(window._target_keys.index("obsidian"))
    window.stage_minio_check.setChecked(True)
    window.stage_graph_check.setChecked(True)
    window.graph_engine_combo.setCurrentText("Graphify")
    window.fs_archive_check.setChecked(True)
    window.skip_unchanged_check.setChecked(True)
    window.max_mb_spin.setValue(42)
    window.notes_dir_edit.setText("Notes")
    window.ext_edit.setText("md, txt")
    window.env = None                       # no probe: nothing blocks

    window._start_ingest()
    config = window.captured["config"]
    assert window.captured.get("started")
    assert (config.use_minio, config.use_lightrag, config.use_fs_archive,
            config.skip_unchanged) == (True, True, True, True)
    assert config.graph_engine == "graphify"
    assert config.max_mb == 42 and config.notes_dir == "Notes"
    assert config.qdrant_port is None       # obsidian: no service port
    assert sorted(p.name for p in window.captured["files"]) == [
        "deep-learning-notes.md", "reading-list.txt"]


def test_service_target_passes_the_port_field(window, sample_docs, vault):
    window.in_path_edit.setText(str(sample_docs))
    window.vault_path_edit.setText(str(vault))
    window.target_combo.setCurrentIndex(window._target_keys.index("weaviate"))
    assert window.svc_port_spin.value() == 8080
    window.env = None
    window._start_ingest()
    assert window.captured["config"].qdrant_port == 8080


def test_queue_shows_paths_inside_in(window, tmp_path):
    for sub in ("a", "b"):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "README.md").write_text("x", encoding="utf-8")
    window.in_path_edit.setText(str(tmp_path))
    window._scan()
    shown = sorted(window.queue_table.item(r, 0).text()
                   for r in range(window.queue_table.rowCount()))
    assert shown == ["a/README.md", "b/README.md"]
    assert window.queue_table.item(0, 2).text() == "1B"
