"""Run the creative scan over one folder — the whole-folder run, with no flags to remember.

Edit the block below and run it:

    app/backend/.venv/bin/python utils/run-brand-scan.py

Everything is done by `extract-brand-dna-from-creatives.py`; this file only chooses the
settings and calls it. It goes through that script's own `main()` rather than re-assembling
the steps, so there is one code path and this runner cannot drift away from the CLI.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# --- what to run -----------------------------------------------------------------------

#: The folder of downloaded creatives. Every PNG/JPG/WebP in it is read, duplicates once.
DIRECTORY = REPO / "utils" / "creatives" / "AR02973536838343458817"

#: Where the result goes. This is a *new* brand on purpose — `Carrefour Romania` already
#: holds locked, reviewed DNA describing a different campaign (navy gradient, crimson offer
#: panel, 'ASTA NU-I O RECLAMĂ.'), and these creatives are catalog ads. To replace those
#: reviewed values instead, put "Carrefour Romania" here and set FORCE = True.
BRAND = "Carrefour Catalog"
FORCE = False

#: True prints the extraction and writes nothing to the app. The markdown log is written
#: either way — a dry run still costs the API calls, so it still records what they bought.
DRY_RUN = False

#: Also upload these creatives as stage-4 reference assets, so the matching engine has
#: technique to rank. The DNA written here is locked, which the app's background re-extraction
#: respects, so this does not undo the write.
UPLOAD_REFERENCES = True

#: A logo file to upload, or None. PNG with transparency reads best.
LOGO: Path | None = None

#: Read only the first N images. None means the whole folder — set 4 for a cheap trial run.
LIMIT: int | None = None

#: The running app. `./app/start.sh` serves this on :8000.
API = "http://localhost:8000/api"

# ---------------------------------------------------------------------------------------


def load(name: str, path: Path):
    """Import a module from a path — the scanner's filename has dashes in it."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    scanner = load("extract_brand_dna", Path(__file__).with_name(
        "extract-brand-dna-from-creatives.py"
    ))

    argv = ["extract-brand-dna-from-creatives.py", str(DIRECTORY), "--brand", BRAND,
            "--api", API]
    if FORCE:
        argv.append("--force")
    if DRY_RUN:
        argv.append("--dry-run")
    if UPLOAD_REFERENCES:
        argv.append("--upload-references")
    if LOGO:
        argv += ["--logo", str(LOGO)]
    if LIMIT:
        argv += ["--limit", str(LIMIT)]

    print(f"$ {' '.join(argv)}\n")
    sys.argv = argv
    scanner.main()

    print(f"\nLearnings: {DIRECTORY / scanner.DEFAULT_NOTES_NAME}")
    if not DRY_RUN:
        # `#/brand` on whichever host is serving the SPA — :8000 in `start.sh serve`, the
        # Vite port in dev.
        print(f"Brand Studio: {API.removesuffix('/api')}/#/brand  — pick {BRAND!r} in the rail")


if __name__ == "__main__":
    main()
