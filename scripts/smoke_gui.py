#!/usr/bin/env python3
"""Offscreen GUI smoke test — a real notes-only ingest through the window.

Builds the full ThicketWindow, waits for the environment probe, points
IN at a temporary folder of small documents (Markdown, text, a Python
file, two same-named files in subfolders), selects the Obsidian target
and presses INGEST. Passes when every queue row ends DONE and one note
per source exists in the temporary vault. Saves a screenshot of the
finished window.

Run: python3 scripts/smoke_gui.py [screenshot.png]
Needs PySide6 and python-slugify; uses no services.
"""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from thicket.ui_window import ThicketWindow  # noqa: E402

TIMEOUT_MS = 30_000

DOCUMENTS = {
    "zettelkasten-method.md": "# Zettelkasten\n\nOne idea per note.\n\n"
                              "## Links\n\nNotes link to notes.\n",
    "reading backlog.txt": "Books to read this year.\n",
    "rotate_logs.py": "def rotate(path):\n    \"\"\"Rotate one log.\"\"\"\n"
                      "    return path + '.1'\n",
    "alpha/README.md": "# Alpha\n\nThe alpha service.\n",
    "beta/README.md": "# Beta\n\nThe beta service.\n",
}


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="thicket_smoke_"))
    shot = Path(sys.argv[1]) if len(sys.argv) > 1 else work / "thicket_smoke.png"
    in_dir, vault = work / "in", work / "vault"
    for rel, text in DOCUMENTS.items():
        (in_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        (in_dir / rel).write_text(text, encoding="utf-8")
    vault.mkdir()

    app = QApplication(sys.argv[:1])
    window = ThicketWindow()
    window.in_path_edit.setText(str(in_dir))
    window.vault_path_edit.setText(str(vault))
    window.target_combo.setCurrentIndex(window._target_keys.index("obsidian"))
    window.show()
    result: dict[str, object] = {}

    def finish(ok: int, fail: int) -> None:
        stages = [window.queue_table.item(r, 3).text()
                  for r in range(window.queue_table.rowCount())]
        notes = sorted(p.name for p in (vault / "Ingested_Brain").glob("*.md"))
        window.grab().save(str(shot))
        print(f"ingest: {ok} ok, {fail} failed")
        print(f"queue stages: {stages}")
        print(f"notes: {notes}")
        print(f"screenshot: {shot}")
        result["ok"] = (fail == 0 and ok == len(DOCUMENTS)
                        and stages == ["DONE"] * len(DOCUMENTS)
                        and len(notes) == len(DOCUMENTS))
        QTimer.singleShot(0, app.quit)

    def start_when_ready() -> None:
        if not window.btn_run.isEnabled():   # probe still running
            QTimer.singleShot(200, start_when_ready)
            return
        # Hook the window's own finish slot before INGEST connects it,
        # so even an instant run is observed.
        original = window._on_finished

        def on_finished(ok: int, fail: int) -> None:
            original(ok, fail)
            finish(ok, fail)

        window._on_finished = on_finished
        window._start_ingest()
        if window.worker is None:
            print("INGEST did not start (see the log panel)")
            app.quit()

    def timeout() -> None:
        print(f"timed out after {TIMEOUT_MS // 1000} s")
        app.quit()

    QTimer.singleShot(200, start_when_ready)
    QTimer.singleShot(TIMEOUT_MS, timeout)
    app.exec()
    if window.worker is not None:
        window.worker.wait(5000)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
