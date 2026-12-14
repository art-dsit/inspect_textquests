"""Download and cache the TextQuests game data.

The upstream harness publishes a single zip on Hugging Face containing, per game, the
Jiminy-Cricket recompiled Z-machine file, the annotations CSV, the walkthrough, the feelies
and the InvisiClues. The environment relies on the annotation markers that the recompiled
file prints, so stock Infocom game files will not work.
"""

import hashlib
import logging
import os
import tempfile
import threading
import zipfile
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

DATA_REVISION = "be34a3a9821ba2dd4eb46096a55e9062f6b6d1db"
DATA_URL = f"https://huggingface.co/datasets/longphann/textquests/resolve/{DATA_REVISION}/textquests_data.zip"
DATA_SHA256 = "2a3c696024abe0fe61f27cb451c45413a1f43213358b169ebaeeac1f45359c04"

# Top-level directory inside the zip
ZIP_ROOT = "textquests"

CACHE_ENV_VAR = "INSPECT_TEXTQUESTS_CACHE"

# Every sample calls ensure_data from its own thread
_download_lock = threading.Lock()


def data_dir() -> Path:
    """One sub-directory per game plus game_progress.json."""
    cache = os.environ.get(CACHE_ENV_VAR) or "~/.cache/inspect_textquests"
    return Path(cache).expanduser() / DATA_REVISION / ZIP_ROOT


def ensure_data() -> Path:
    """Return the data directory, downloading and extracting the zip if needed.

    Threads of one process download it once. Other processes are safe too: the tree is
    moved into place with a single rename, so a partial download is not used.
    """
    target = data_dir()
    with _download_lock:
        if not target.is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            _download_and_extract(target)
    return target


def _download_and_extract(target: Path) -> None:
    logger.info("Downloading TextQuests game data from %s", DATA_URL)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        zip_path = Path(tmp) / "textquests_data.zip"
        digest = hashlib.sha256()
        with (
            httpx.stream(
                "GET", DATA_URL, follow_redirects=True, timeout=600
            ) as response,
            open(zip_path, "wb") as f,
        ):
            response.raise_for_status()
            for chunk in response.iter_bytes():
                digest.update(chunk)
                f.write(chunk)
        if digest.hexdigest() != DATA_SHA256:
            raise RuntimeError(
                f"TextQuests data zip sha256 {digest.hexdigest()} does not match "
                f"expected {DATA_SHA256}; refusing to use it."
            )
        extract_dir = Path(tmp) / "extracted"
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)
        try:
            (extract_dir / ZIP_ROOT).rename(target)
        except OSError:
            if not target.is_dir():
                raise
            logger.info("Another process extracted the data first")
    logger.info("TextQuests game data extracted to %s", target)


def game_dir(game: str) -> Path:
    return ensure_data() / game


# Both games open by asking for the player's name, which the bundled walkthroughs do not give,
# so every later action is read as an answer. Moonmist's is written for the GREEN variant.
WALKTHROUGH_PREFIX = {
    "moonmist": ["TOUCH EYE", "Ro Bot", "YES", "GREEN", "YES"],
    "seastalker": ["Ro", "Bot", "yes"],
}
# CAREFULLY skips two random rolls in the engine crawl space, one of them fatal
WALKTHROUGH_REPLACE = {"seastalker": {"fix regulator": "fix regulator carefully"}}


def load_walkthrough(game: str, fixed: bool = False) -> list[str]:
    """The game's bundled walkthrough; with ``fixed``, corrected so that it finishes."""
    text = (game_dir(game) / f"{game}_walkthrough.txt").read_text()
    actions = [line for line in text.split("\n") if line.strip()]
    if not fixed:
        return actions
    replace = WALKTHROUGH_REPLACE.get(game, {})
    return WALKTHROUGH_PREFIX.get(game, []) + [replace.get(a, a) for a in actions]
