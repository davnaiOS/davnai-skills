"""Every test gets its own Davnai Studio folder, so nothing is written to the real home folder."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "davnai-video" / "scripts"))
import davnai  # noqa: E402


@pytest.fixture(autouse=True)
def _studio(tmp_path, monkeypatch):
    monkeypatch.setattr(davnai, "STUDIO_DIR", tmp_path / "Davnai Studio")
