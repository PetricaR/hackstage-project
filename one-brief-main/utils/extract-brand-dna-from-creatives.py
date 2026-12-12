"""Scan a folder of downloaded creatives with Gemini and write the result into the app's
Brand DNA — the brand settings on the Brand Studio page.

The companion to `download-images-from-google-ads-center.py`: that one fills a folder with
an advertiser's past visuals, this one reads the folder and turns it into the brand
constants every generated visual is then held to.

Two passes, because a hundred creatives do not fit in one useful call:

  map     each batch of images is described on its own, so every asset is actually looked
          at rather than skimmed past the model's attention budget;
  reduce  the batch descriptions are merged into one set of constants, keeping only what
          holds across all of them. This is the step that separates a brand rule from a
          campaign habit: a device seen in one batch of twelve is a campaign, a device seen
          in every batch is the brand.

Every batch reading is appended to a markdown log (`brand-learnings.md` in the folder being
scanned) as it arrives, because the DNA that reaches the app is one merged summary and the
merge is lossy by design — what it dropped is often what you wanted to read.

An archive folder is not a brand library, and three filters stand between it and the DNA. A
file that Pillow cannot decode is never sent (an ad archive serves the viewer's own HTML and
JavaScript under image filenames). An image the API refuses is bisected out of its batch
rather than failing all twelve. And the model is told to ignore what cannot inform a Carrefour
brand rule — a supplier's ad running in Carrefour's account, player chrome, a blank frame —
and to name what it ignored, which the log records and stage 4 then holds back from upload.

The prompt and the field set are imported from the backend rather than restated here, so
this script and the app's own stage-5 extraction describe brand DNA the same way.

What it fills in on the Brand Studio page, and what it does not:

  stage 5, Brand DNA      all thirteen fields, and the logo with `--logo`. This is the job.
  stage 4, references     only with `--upload-references`. Off by default: uploading is what
                          triggers the app's own analysis, and it is the app's stage 5 that
                          then competes with the values written here.
  stage 8, packshots      never. Real photography of one named product is a different job
                          from brand identity — Brand Studio's "Find it", or the products API.

    # GEMINI_API_KEY comes from the environment, or from app/backend/.env
    python utils/extract-brand-dna-from-creatives.py utils/creatives/AR02973536838343458817 \
        --brand Carrefour

    # look at the extraction before it goes anywhere near the app
    python utils/extract-brand-dna-from-creatives.py <dir> --brand Carrefour --dry-run

DNA is written locked by default, so the background refresh cannot quietly replace values
you have read.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import io
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

# The backend is the single source of truth for what brand DNA *is*: the extraction prompt
# and the field set both live there. `prompts` imports nothing but `re` and `schemas.ai`
# nothing but pydantic, so this costs an import path and no app startup.
BACKEND = Path(__file__).resolve().parents[1] / "app" / "backend"
sys.path.insert(0, str(BACKEND))

from google import genai  # noqa: E402
from PIL import Image, UnidentifiedImageError  # noqa: E402
from schemas.ai import BrandDNASchema  # noqa: E402
from services.prompts import BRAND_DNA_SYSTEM_PROMPT  # noqa: E402


class BatchReading(BrandDNASchema):
    """One batch's reading: the app's DNA fields, plus what the model refused to read.

    `skipped_images` never reaches the app — `push` writes only `DNA_FIELDS`. It exists so a
    field that came back thin can be checked against what the model threw away, which is the
    difference between "the brand has no loyalty badge" and "the two assets carrying it were
    read as somebody else's ad".
    """

    skipped_images: list[str] = []


DEFAULT_MODEL = "gemini-3.6-flash"
DEFAULT_API = os.environ.get("ONE_BRIEF_API", "http://localhost:8000/api")


def api_key() -> str:
    """`GEMINI_API_KEY`, falling back to the backend's own `.env`.

    Same key, same folder, already there — reading it saves exporting it into every shell
    this is run from, and keeps one place to rotate.
    """
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    env = BACKEND / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                return value.strip().strip("'\"")
    return ""


IMAGE_SUFFIXES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                  ".webp": "image/webp"}

# Images per map call. Small enough that each asset gets read rather than glanced at, large
# enough that "what recurs" is a question the batch can answer at all — a batch of one has
# no invariants, only a description.
DEFAULT_BATCH_SIZE = 12

# `medium` is the floor for this material. The rules being extracted are typographic — casing,
# weight relationships, price lockup structure — and at `low` the model reports the colours
# correctly and invents the type.
DEFAULT_RESOLUTION = "medium"

DNA_FIELDS = tuple(BrandDNASchema.model_fields)

# The run's learnings, in the folder they were learned from, next to the images.
DEFAULT_NOTES_NAME = "brand-learnings.md"

MAP_INSTRUCTION = """These are {count} creatives from Carrefour Romania's advertising, numbered in order.

Read every one before answering. Describe the design system they share — the rules that hold
across the whole set, not the contents of any single asset. Where the set disagrees with
itself, say which treatment dominates and name the exception rather than averaging them into
something no asset actually looks like.

This is a subset of a larger library, so state what you see rather than what you assume the
brand does elsewhere. If a field has no evidence in these images, say so in that field
instead of guessing.

NOT EVERY IMAGE HERE IS EVIDENCE
These were scraped from an ad transparency archive, so the set carries things that are not
Carrefour brand creative. Reading one into the design system corrupts it for every visual the
brand will generate. Ignore an image when:
- the identity on it is somebody else's — a supplier's or manufacturer's ad placed through
  Carrefour's account, where the logo, palette and type belong to the product brand rather
  than to the retailer. Carrefour's own creative is the retailer speaking;
- it is not a finished creative — viewer or player chrome, a screenshot, a UI fragment, a crop
  showing part of a layout, a near-blank or single-colour frame, a spacer;
- it is a video frame or thumbnail rather than a designed still;
- it is too small, too compressed or too low-contrast for you to read its type at all.

Name every file you ignored in `skipped_images`, formatted "filename — reason". Then read the
rest as though the ignored ones had not been in the set.

Ignoring is for assets that cannot inform a brand rule, never for assets that disagree with
the others. A different format, a different campaign, an unfamiliar crop, a layout you did not
expect — that is evidence about the range of the system, and it stays. If more than half of
the batch looks skippable you are being too strict: keep them and describe what they share."""

REDUCE_INSTRUCTION = """Below are {count} independent readings of the same brand's creative
library. Each covers a different batch of assets from it.

Merge them into one set of brand constants.

- Keep a rule when the readings agree on it, or when one states it and none contradict it.
- Drop a rule that only one reading saw and the others describe differently — that is one
  campaign's habit, not the brand's constant.
- Keep the concrete detail. Hex codes, percentages, positions and ratios survive the merge;
  do not summarise them away into "a warm palette" or "clear hierarchy".
- Contradictions are information: where the readings genuinely disagree, state the dominant
  rule and note the variant, e.g. "wordmark top-left on square and portrait, centred on
  story".
- Write nothing that is not in the readings. This step has no images.
- A reading that describes somebody else's identity — a supplier's palette and logo rather
  than the retailer's — got through the filter it was given. Do not merge it in.

READINGS
{readings}"""


def _as_markdown(dna: dict) -> str:
    """A reading as markdown — every field, including the ones that came back empty.

    An empty field is a finding: it says the set carries no rule for that device, which is
    the difference between "the brand has no loyalty badge" and "nobody looked".
    """
    return "\n".join(
        f"- **{field}** — {str(dna.get(field) or '').strip() or '_nothing in this set_'}"
        for field in DNA_FIELDS
    )


class Notes:
    """The run's learnings, appended to a markdown file as each batch returns.

    Appended rather than rewritten, and written as the batches land rather than at the end.
    Both for the same reason: this file is the only durable record of what the model saw. The
    DNA that reaches the app is one merged summary of a hundred images, and the merge is
    lossy on purpose — it keeps what recurs and drops the rest. What it dropped is often the
    interesting part, and a run that dies on batch nine should not take the first eight
    readings with it.

    Learnings are recorded per batch, not per file, because that is the unit that has any:
    one asset in isolation has no invariants, only a description. Every filename is listed
    under the batch that read it, so a rule can be traced back to the images behind it.
    """

    def __init__(self, path: Path | None) -> None:
        self.path = path
        self._lock = asyncio.Lock()

    def _write(self, block: str) -> None:
        if self.path is None:
            return
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(block.rstrip() + "\n\n")

    def open_run(self, directory: Path, model: str, images: int, batches: int,
                 rejected: list[str]) -> None:
        if self.path is None:
            return
        new = not self.path.exists()
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        header = f"# Brand learnings — {directory.name}\n" if new else ""
        skipped = ""
        if rejected:
            listed = "\n".join(f"- {line}" for line in rejected)
            skipped = (
                f"\n\nNot sent, {len(rejected)} file(s) — rejected before the scan:\n{listed}"
            )
        self._write(
            f"{header}\n## {stamp}\n\n"
            f"`{model}` read {images} images from `{directory}` in {batches} batches."
            f"{skipped}"
        )

    async def batch(self, label: str, batch: list[Path], reading: dict) -> None:
        async with self._lock:
            files = ", ".join(f"`{path.name}`" for path in batch)
            ignored = reading.get("skipped_images") or []
            ignored_block = ""
            if ignored:
                listed = "\n".join(f"- {line}" for line in ignored)
                ignored_block = (
                    f"\n\nIgnored by the model as not Carrefour brand evidence "
                    f"({len(ignored)}):\n{listed}"
                )
            self._write(
                f"### {label} — {len(batch)} images\n\n{files}{ignored_block}\n\n"
                f"{_as_markdown(reading)}"
            )

    async def failure(self, label: str, batch: list[Path], error: object) -> None:
        async with self._lock:
            files = ", ".join(f"`{path.name}`" for path in batch)
            self._write(
                f"### {label} — failed\n\n{files}\n\n"
                f"Not read: `{error}`. These images contributed nothing to the merge below."
            )

    def refused(self, paths: list[Path]) -> None:
        """Images the API itself would not decode, found by bisecting a failing batch."""
        if not paths:
            return
        listed = "\n".join(f"- `{path.name}`" for path in paths)
        self._write(
            f"### Refused by the API ({len(paths)})\n\n"
            f"Sent, but not decodable at the other end — bisected out of their batches so "
            f"the rest of each batch was still read.\n\n{listed}"
        )

    def merged(self, dna: dict, kept: int, total: int) -> None:
        self._write(
            f"### Merged brand constants\n\n"
            f"From {kept} of {total} batch readings — what held across them.\n\n"
            f"{_as_markdown(dna)}"
        )

    def outcome(self, line: str) -> None:
        self._write(f"**Outcome:** {line}")


def discover(directory: Path) -> tuple[list[Path], list[str]]:
    """Distinct, decodable images in `directory`, and a note on everything rejected.

    Two filters, both of which are paid for in wasted calls otherwise.

    Duplicates: the downloader names files by content hash, but the same asset reaches the
    folder under both a `.png` and a `.jpg` name often enough to be worth hashing again — a
    duplicate can only reinforce what its twin already said.

    Non-images: a `.jpg` from an ad archive is not necessarily a JPEG. Two files in the
    Carrefour folder are the transparency viewer's own JavaScript and HTML, saved under image
    names, and the API's answer to one of them is a flat `Unable to process input image` that
    fails the entire twelve-image batch it happened to be in. Cheaper to find here, with the
    same Pillow the app uses on uploads, than to have the model's batch die on it.
    """
    seen: set[str] = set()
    paths: list[Path] = []
    rejected: list[str] = []
    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            rejected.append(f"{path.name} — duplicate of an image already in the set")
            continue
        try:
            with Image.open(path) as image:
                image.verify()
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            rejected.append(f"{path.name} — not a readable image ({type(exc).__name__})")
            continue
        seen.add(digest)
        paths.append(path)
    return paths, rejected


#: What the API takes, keyed by what Pillow calls it.
_MIME_BY_FORMAT = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def image_payload(path: Path) -> tuple[bytes, str]:
    """An image's bytes and its *actual* mime type, re-encoded if the API won't take it.

    The extension is not evidence. This folder holds PNGs named `.jpg` — the downloader takes
    the name from the ad server, which serves whatever it stored — and declaring the wrong
    mime type is its own way of earning `Unable to process input image`. Anything outside
    PNG/JPEG/WebP (a GIF, a palettised oddity) is re-encoded to PNG rather than sent and
    refused.
    """
    with Image.open(path) as image:
        mime = _MIME_BY_FORMAT.get((image.format or "").upper())
        if mime:
            return path.read_bytes(), mime
        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="PNG")
        return buffer.getvalue(), "image/png"


def _image_part(path: Path, resolution: str) -> dict:
    data, mime = image_payload(path)
    return {
        "type": "image",
        "data": base64.b64encode(data).decode(),
        "mime_type": mime,
        "resolution": resolution,
    }


def _json_response_format(schema: type[BrandDNASchema] = BrandDNASchema) -> dict:
    """Structured output for the Interactions API — the app's own DNA schema, as JSON schema.

    The map pass asks for `BatchReading`, which adds the skip list; the merge asks for plain
    `BrandDNASchema`, so the thing that reaches the app has only the app's own fields in it.

    The mime type goes inside the response format, not beside it: passing the top-level
    `response_mime_type` as well is rejected with "responseFormat must be set when
    responseMimeType is set", which reads like the opposite of what it means.
    """
    return {
        "type": "text",
        "mime_type": "application/json",
        "schema": schema.model_json_schema(),
    }


def _parse(interaction) -> dict:
    if interaction.status != "completed":
        raise RuntimeError(f"interaction {interaction.status}: {interaction.output_text!r}")
    text = (interaction.output_text or "").strip()
    if not text:
        raise RuntimeError("model returned an empty response")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Structured output is enforced, but a truncated response is still truncated JSON.
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(text[start : end + 1])


async def _create(client, **kwargs) -> dict:
    """One Gemini call, retried once. A batch is expensive to redo and cheap to retry."""
    for attempt in (1, 2):
        try:
            return _parse(await client.aio.interactions.create(**kwargs))
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"    retrying after {type(exc).__name__}: {exc}", file=sys.stderr)
            await asyncio.sleep(4)
    raise AssertionError("unreachable")


def _is_rejected_image(exc: BaseException) -> bool:
    """Whether a call failed because the API would not decode one of its images.

    That failure is a property of the input, so the retry in `_create` cannot help: the same
    bytes are sent again and rejected again.
    """
    text = str(exc).lower()
    return "unable to process input image" in text or "invalid_request" in text


async def read_batch(client, model: str, batch: list[Path], resolution: str,
                     max_tokens: int) -> tuple[list[tuple[list[Path], dict]], list[Path]]:
    """Map — the design system shared by one batch of creatives.

    Returns the readings, each paired with the images behind it, and any images the API
    refused. Normally one reading and no refusals.

    A refused image is bisected out rather than being allowed to fail its batch. Twelve
    creatives cost one call and are the unit that makes "what recurs here" answerable; losing
    all twelve to one malformed file is the difference between a gap in the log and eleven
    assets that were never read. Splitting costs at most log2(12) extra calls and finds the
    file, which then gets named in the log instead of silently taking its neighbours with it.
    """
    listing = "\n".join(f"{i}. {p.name}" for i, p in enumerate(batch, 1))
    try:
        reading = await _create(
            client,
            model=model,
            system_instruction=BRAND_DNA_SYSTEM_PROMPT,
            input=[
                {"type": "text", "text": MAP_INSTRUCTION.format(count=len(batch))},
                *(_image_part(path, resolution) for path in batch),
                {"type": "text", "text": f"The images, in order:\n{listing}"},
            ],
            response_format=_json_response_format(BatchReading),
            generation_config={"thinking_level": "high", "max_output_tokens": max_tokens},
        )
        return [(batch, reading)], []
    except Exception as exc:  # noqa: BLE001
        if not _is_rejected_image(exc):
            raise
        if len(batch) == 1:
            print(f"    {batch[0].name}: the API will not read this image — dropped",
                  file=sys.stderr)
            return [], [batch[0]]

        half = len(batch) // 2
        print(f"    an image in this group was refused — splitting {len(batch)} "
              f"into {half} + {len(batch) - half}", file=sys.stderr)
        left = await read_batch(client, model, batch[:half], resolution, max_tokens)
        right = await read_batch(client, model, batch[half:], resolution, max_tokens)
        return left[0] + right[0], left[1] + right[1]


async def merge_readings(client, model: str, readings: list[dict], max_tokens: int,
                         search: bool) -> dict:
    """Reduce — one set of constants from the batch readings."""
    if len(readings) == 1:
        return readings[0]

    # Search is off by default and deliberately so: the DNA must describe the assets in
    # hand. Given the web, the model fills a thin field with the brand's published guidelines
    # — plausible, unverifiable against these creatives, and reproduced into every visual.
    tools = [{"type": "google_search"}, {"type": "url_context"}] if search else []
    # The skip lists stay out of the merge: they are filenames and housekeeping, and the
    # merge is told to write nothing that is not in the readings. They are in the log.
    body = REDUCE_INSTRUCTION.format(
        count=len(readings),
        readings="\n\n".join(
            f"--- reading {i} ---\n"
            + json.dumps({f: r.get(f) for f in DNA_FIELDS}, ensure_ascii=False, indent=2)
            for i, r in enumerate(readings, 1)
        ),
    )
    kwargs = {
        "model": model,
        "system_instruction": BRAND_DNA_SYSTEM_PROMPT,
        "input": body,
        "response_format": _json_response_format(),
        "generation_config": {"thinking_level": "high", "max_output_tokens": max_tokens},
    }
    if tools:
        kwargs["tools"] = tools
    return await _create(client, **kwargs)


async def scan(paths: list[Path], model: str, batch_size: int, concurrency: int,
               resolution: str, max_tokens: int, search: bool, notes: Notes,
               rejected: list[str]) -> tuple[dict, list[dict], list[Path]]:
    """Every image, read in batches, merged into one set of brand constants."""
    client = genai.Client(api_key=api_key())
    batches = [paths[i : i + batch_size] for i in range(0, len(paths), batch_size)]
    limit = asyncio.Semaphore(concurrency)
    notes.open_run(paths[0].parent, model, len(paths), len(batches), rejected)

    async def run(index: int, batch: list[Path]) -> tuple[list[dict], list[Path]]:
        async with limit:
            print(f"  batch {index}/{len(batches)}: {len(batch)} images")
            groups, refused = await read_batch(client, model, batch, resolution, max_tokens)
            # Recorded here rather than after the gather, so a batch that lands is kept
            # whether or not the ones after it do.
            for part, (group, reading) in enumerate(groups, 1):
                label = f"Batch {index}/{len(batches)}"
                if len(groups) > 1:
                    label += f", part {part}/{len(groups)}"
                await notes.batch(label, group, reading)
            print(f"  batch {index}/{len(batches)} done")
            return [reading for _, reading in groups], refused

    results = await asyncio.gather(
        *(run(i, b) for i, b in enumerate(batches, 1)), return_exceptions=True
    )

    kept: list[dict] = []
    refused: list[Path] = []
    failed = 0
    for index, result in enumerate(results, 1):
        if isinstance(result, BaseException):
            failed += 1
            print(f"  batch {index} failed: {result}", file=sys.stderr)
            await notes.failure(f"Batch {index}/{len(batches)}", batches[index - 1], result)
        else:
            kept.extend(result[0])
            refused.extend(result[1])
    if not kept:
        raise SystemExit("every batch failed — nothing to merge")
    if failed:
        print(f"  {failed} of {len(batches)} batches failed; merging the rest")
    notes.refused(refused)

    print(f"  merging {len(kept)} readings")
    merged = await merge_readings(client, model, kept, max_tokens, search)
    notes.merged(merged, len(kept), len(batches))
    return merged, kept, refused


async def resolve_brand(http: httpx.AsyncClient, name: str) -> str:
    """The named brand's id, creating the brand if the app does not have it yet."""
    existing = (await http.get("/brands")).raise_for_status().json()
    for brand in existing:
        if brand["name"].casefold() == name.casefold():
            return brand["id"]
    created = (await http.post("/brands", json={"name": name})).raise_for_status().json()
    print(f"  created brand {name!r} ({created['id']})")
    return created["id"]


def named_in(lines: list[str], paths: list[Path]) -> set[Path]:
    """The images these skip lines are about, matched by filename appearing in the line.

    Substring matching rather than parsing, because the format is the model's: it was asked
    for "filename — reason" and mostly complies, but a backtick or a stray path prefix should
    not decide whether an off-brand asset stays out of the reference library.
    """
    return {path for path in paths if any(path.name in line for line in lines)}


def _plain(value: str) -> str:
    """The model's markdown, flattened.

    Handed a request for hex codes the model writes them as `` `#0033A0` ``, which is correct
    markdown and wrong here: the Brand Studio prints these fields as prose, not as markdown,
    so the backticks reach the brand team as literal backticks. The swatch strip reads hexes
    out with a regex and does not care either way. The markdown log keeps the ticks — that
    file *is* markdown.
    """
    return value.replace("`", "").replace("**", "").strip()


async def upload_references(http: httpx.AsyncClient, brand_id: str, paths: list[Path],
                            chunk: int = 20) -> int:
    """Stage 4 — the same creatives as reference assets, so the matching engine has stock.

    Separate from the DNA write, and after it, because the app analyses these in the
    background and finishes by re-deriving stage 5 from them. Locked DNA survives that
    (`pipeline.analyze_reference_assets` skips a locked brand); unlocked DNA is replaced by
    the app's own extraction a minute later, which is the app working as designed and not
    this script's write coming undone.

    Chunked because one request carrying a hundred images is one request that either arrives
    or does not, and because each chunk's analysis starts as soon as its upload lands.
    """
    sent = 0
    for start in range(0, len(paths), chunk):
        group = paths[start : start + chunk]
        files = [("files", (path.name, *image_payload(path))) for path in group]
        response = await http.post(f"/brands/{brand_id}/references", files=files)
        response.raise_for_status()
        sent += len(response.json())
        print(f"  uploaded {sent}/{len(paths)} references")
    return sent


async def upload_logo(http: httpx.AsyncClient, brand_id: str, logo: Path) -> None:
    """The logo asset, passed to the composition model so it renders rather than approximates."""
    files = {"file": (logo.name, *image_payload(logo))}
    (await http.put(f"/brands/{brand_id}/dna/logo", files=files)).raise_for_status()
    print(f"  uploaded logo {logo.name}")


async def push(api: str, brand_name: str | None, brand_id: str | None, dna: dict,
               lock: bool, force: bool, paths: list[Path], references: bool,
               logo: Path | None) -> str:
    async with httpx.AsyncClient(base_url=api, timeout=180.0) as http:
        if brand_id is None:
            brand_id = await resolve_brand(http, brand_name)

        current = await http.get(f"/brands/{brand_id}/dna")
        if current.status_code == 200 and current.json().get("locked") and not force:
            raise SystemExit(
                f"brand {brand_id} already has locked DNA (version "
                f"{current.json()['version']}) — someone has reviewed it. Re-run with "
                f"--force to replace it, or --dry-run to see what this would write."
            )
        if current.status_code not in (200, 404):
            current.raise_for_status()

        payload = {field: _plain(dna[field]) for field in DNA_FIELDS if dna.get(field)}
        payload["locked"] = lock
        written = (
            (await http.put(f"/brands/{brand_id}/dna", json=payload))
            .raise_for_status()
            .json()
        )

        outcome = (
            f"stage 5 — wrote {len(payload) - 1} of {len(DNA_FIELDS)} DNA fields to brand "
            f"`{brand_id}`, version {written['version']}, locked={written['locked']}, "
            f"read from {len(paths)} creatives"
        )
        if logo:
            await upload_logo(http, brand_id, logo)
            outcome += f"; logo set from `{logo.name}`"
        if references:
            sent = await upload_references(http, brand_id, paths)
            outcome += (
                f"; stage 4 — uploaded {sent} reference assets, analysing in the background"
            )

    print(f"\n{outcome}")
    if not references:
        print(
            "Stage 4 is untouched: the reference library still has nothing in it, so the "
            "matching engine has no technique to rank. Re-run with --upload-references, or "
            "upload from the Brand Studio."
        )
    print(
        "Stage 8 (product packshots) is a different job — real product photography per "
        "product, not brand identity. Use the Brand Studio's 'Find it' or the products API."
    )
    return outcome


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path, help="folder of downloaded creatives")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--brand", help="brand name in the app; created if absent")
    group.add_argument("--brand-id", help="existing brand id, when the name is ambiguous")
    parser.add_argument("--api", default=DEFAULT_API, help=f"default {DEFAULT_API}")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"default {DEFAULT_MODEL}")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--concurrency", type=int, default=4,
                        help="batches in flight at once (default 4)")
    parser.add_argument("--resolution", default=DEFAULT_RESOLUTION,
                        choices=("low", "medium", "high", "ultra_high"))
    parser.add_argument("--max-output-tokens", type=int, default=65536)
    parser.add_argument("--limit", type=int, help="read only the first N images (a cheap trial)")
    parser.add_argument("--search", action="store_true",
                        help="let the merge step use Google Search and URL context")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the extraction, write nothing")
    parser.add_argument("--no-lock", dest="lock", action="store_false",
                        help="leave the DNA unlocked, so a stage-5 refresh may overwrite it")
    parser.add_argument("--force", action="store_true",
                        help="replace DNA that is already locked")
    parser.add_argument("--save", type=Path,
                        help="also write the extraction (and the per-batch readings) as JSON")
    parser.add_argument("--notes", type=Path,
                        help=f"markdown log, appended (default <directory>/{DEFAULT_NOTES_NAME})")
    parser.add_argument("--no-notes", dest="notes_enabled", action="store_false",
                        help="do not write the markdown log")
    parser.add_argument("--upload-references", action="store_true",
                        help="stage 4 — also upload these creatives as reference assets")
    parser.add_argument("--logo", type=Path, help="brand logo to upload (PNG with alpha reads best)")
    args = parser.parse_args()

    if not args.directory.is_dir():
        raise SystemExit(f"{args.directory} is not a directory")
    if args.logo and not args.logo.is_file():
        raise SystemExit(f"{args.logo} is not a file")
    if args.logo and args.logo.suffix.lower() not in IMAGE_SUFFIXES:
        raise SystemExit(f"{args.logo}: the app takes PNG, JPEG or WebP")
    if not api_key():
        raise SystemExit("no GEMINI_API_KEY — export it, or set it in app/backend/.env")

    paths, rejected = discover(args.directory)
    if not paths:
        raise SystemExit(f"no readable images in {args.directory}")
    for line in rejected:
        print(f"  not sent: {line}")
    if args.limit:
        paths = paths[: args.limit]
    print(f"scanning {len(paths)} images from {args.directory} with {args.model}")

    notes = Notes(
        (args.notes or args.directory / DEFAULT_NOTES_NAME) if args.notes_enabled else None
    )
    dna, readings, refused = asyncio.run(
        scan(paths, args.model, args.batch_size, args.concurrency, args.resolution,
             args.max_output_tokens, args.search, notes, rejected)
    )
    if refused:
        paths = [path for path in paths if path not in set(refused)]

    print()
    for field in DNA_FIELDS:
        value = dna.get(field)
        print(f"{field}:\n  {value if value else '(nothing)'}")

    ignored = [line for reading in readings for line in reading.get("skipped_images") or []]
    print(
        f"\n{len(paths)} images read; {len(rejected)} not sent, {len(refused)} refused by the "
        f"API, {len(ignored)} ignored by the model as not Carrefour brand evidence"
    )
    for line in ignored[:10]:
        print(f"  ignored: {line}")
    if len(ignored) > 10:
        print(f"  … {len(ignored) - 10} more, all of them in the log")

    # An asset the model would not read into the brand's constants has no business seeding
    # the reference library either — stage 4 is what the matching engine ranks technique on,
    # and a supplier's ad in there is a supplier's layout offered as a Carrefour precedent.
    off_brand = named_in(ignored, paths)
    if off_brand and args.upload_references:
        print(f"  {len(off_brand)} ignored image(s) held back from the reference upload")
        paths = [path for path in paths if path not in off_brand]

    if args.save:
        args.save.write_text(
            json.dumps({"brand_dna": dna, "batch_readings": readings,
                        "not_sent": rejected, "refused": [p.name for p in refused]},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\nsaved to {args.save}")
    if notes.path:
        print(f"\nlearnings appended to {notes.path}")

    if args.dry_run:
        print("\n--dry-run: nothing written to the app")
        notes.outcome("Dry run — nothing written to the app.")
        return

    outcome = asyncio.run(
        push(args.api, args.brand, args.brand_id, dna, args.lock, args.force, paths,
             args.upload_references, args.logo)
    )
    notes.outcome(outcome)


if __name__ == "__main__":
    main()
