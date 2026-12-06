"""Every test gets its own Davnai Studio folder, so nothing is written to the real home folder."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "davnai-video" / "scripts"))
import davnai  # noqa: E402


@pytest.fixture(autouse=True)
def _studio(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "STUDIO_DIR", tmp_path / "Davnai Studio")
    # No test reaches davnai.com for updates (the update tests switch this back on with their own fake site).
    monkeypatch.setenv("DAVNAI_NO_UPDATE", "1")
    monkeypatch.setattr(davnai, "UPDATE_STATE", tmp_path / "update.json")
    monkeypatch.setenv("DAVNAI_NO_HELPER", "1")  # never start the dashboard's helper in tests
    monkeypatch.setattr(davnai, "HELPER_FILE", tmp_path / "helper.json")
