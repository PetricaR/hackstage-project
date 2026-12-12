"""Consolidate a `brand-learnings.md` log into the brand's setup, and write it to the app.

The second half of the scan, separated from the first. `extract-brand-dna-from-creatives.py`
reads images and appends what each batch saw to a markdown log; this reads that log and
decides what is actually constant across it.

Worth having as its own step for three reasons. The log accumulates across runs — this folder
holds fourteen batch readings from two of them — and a merge inside one run can only see that
run. Re-deciding costs one text call instead of a hundred image calls, so the consolidation
rules can be argued with and re-run for the price of nothing. And the readings are evidence
worth keeping: when a field comes out thin, the observations behind it are on disk and can be
read.

    app/backend/.venv/bin/python utils/extract-brand-dna-from-learnings.py \
        utils/creatives/AR02973536838343458817/brand-learnings.md --brand "Carrefour Catalog"

What "consistent" means here is settled twice over. The arithmetic is done locally — how many
readings described each field, and how often each hex code appears — because a model asked to
count its own inputs will get it approximately right, and `--min-support` then blanks any field
too thinly attested to be a brand constant. The judgement is the model's: which of fourteen
descriptions of the same headline system is the rule, and which is one campaign's habit.

Writing to the app, the locked-DNA guard, the logo and the reference upload are all
`extract-brand-dna-from-creatives.py`'s, imported rather than restated.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCANNER_PATH = Path(__file__).with_name("extract-brand-dna-from-creatives.py")


def _load_scanner():
    """Import the scanner module — its filename has dashes, so this cannot be an import."""
    spec = importlib.util.spec_from_file_location("extract_brand_dna", SCANNER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scanner = _load_scanner()
BrandDNASchema = scanner.BrandDNASchema
DNA_FIELDS = scanner.DNA_FIELDS

#: `- **field** — value`, the field bullets `Notes._as_markdown` writes.
FIELD_RE = re.compile(r"^- \*\*(\w+)\*\* — (.*)$")
#: A section heading, and the batch sections among them.
SECTION_RE = re.compile(r"^### (.+)$")
BATCH_RE = re.compile(r"^Batch ([\d/]+)")
RUN_RE = re.compile(r"^## (.+)$")
FILE_RE = re.compile(r"`([^`]+\.(?:png|jpe?g|webp))`", re.I)
HEX_RE = re.compile(r"#(?:[0-9a-f]{3}|[0-9a-f]{6})\b", re.I)
#: What `_as_markdown` writes for a field the model left empty.
EMPTY_MARKER = "_nothing in this set_"

CONSOLIDATE_INSTRUCTION = """Below are {readings} independent readings of Carrefour Romania's
creative library, grouped by field. Each was extracted from a different batch of the brand's
own assets, and each observation is labelled with the run and batch it came from.

Decide the brand's setup: for each field, the one rule that is genuinely consistent across
these observations.

- A constant is what recurs. Keep what most of the observations support, and where they agree
  in substance but differ in wording, state it once and concretely.
- Drop what a single observation saw and the others did not. At this sample size that is one
  campaign's habit, not a brand constant.
- Where the observations genuinely conflict, state the dominant rule and name the variant
  beside it — "emblem top-centre on offer cards, full wordmark at the base of catalogue
  formats" — so the difference survives instead of being averaged into something no asset
  looks like.
- Keep the concrete detail. Hex codes, percentages, positions, ratios and the exact wording of
  a permanent legal line all survive; prefer a value several observations state over one that
  reads better. Where hex frequencies are given, they are counted from the observations
  themselves — treat the frequent ones as the palette and the rest as campaign colour.
- If a field has no consistent rule here, return an empty string for it. An empty field is a
  truthful answer that a brand team can fill in; an invented constant is reproduced into every
  visual this brand ever generates.
- `mandatory_footer` is one line of copy and nothing else. It is set verbatim as the footer of
  every visual the brand generates, so a list, a concatenation or two candidates joined by a
  slash gets typeset exactly as you wrote it. Choose the single line that recurs across the
  most observations, copy it exactly, and leave the rest out. A line naming a date or one
  campaign's mechanic is not a brand constant.
- Write nothing that is not in the observations. This step has no images.

OBSERVATIONS
{observations}"""


def parse(markdown: str) -> tuple[list[dict], list[str], list[str]]:
    """The log's batch readings, the filenames they read, and the ones the model ignored.

    Only `### Batch …` sections are read. A `### Merged brand constants` section is a previous
    consolidation of the very sections beside it, so counting it would let one run's conclusion
    vote against the readings it came from.

    Values run to several lines, and a continuation line can itself start with `- ` (the model
    writes lists inside `recurring_visual_devices`), so a line only opens a new field when it
    matches the `- **field** — ` bullet exactly. Continuations are collected only after the
    first field bullet of a section, which is what keeps the `Ignored by the model` block above
    it out of the values.
    """
    readings: list[dict] = []
    files: list[str] = []
    ignored: list[str] = []

    run = "?"
    section: str | None = None
    reading: dict[str, list[str]] = {}
    field: str | None = None
    in_ignored = False

    def close() -> None:
        nonlocal reading, field
        if section and BATCH_RE.match(section) and reading:
            readings.append(
                {"source": f"{run} batch {BATCH_RE.match(section).group(1)}"}
                | {name: "\n".join(lines).strip() for name, lines in reading.items()}
            )
        reading, field = {}, None

    for line in markdown.splitlines():
        if run_match := RUN_RE.match(line):
            close()
            section, run = None, run_match.group(1).strip()
            continue
        if section_match := SECTION_RE.match(line):
            close()
            section = section_match.group(1).strip()
            in_ignored = False
            continue
        if section is None or not BATCH_RE.match(section):
            continue

        if line.startswith("Ignored by the model"):
            in_ignored = True
            continue
        if field_match := FIELD_RE.match(line):
            in_ignored = False
            field = field_match.group(1)
            reading[field] = [field_match.group(2)]
            continue
        if in_ignored and line.startswith("- "):
            ignored.append(line[2:].strip())
            continue
        if field is not None and line.strip():
            reading[field].append(line)
            continue
        if field is None:
            files.extend(FILE_RE.findall(line))

    close()
    return readings, files, ignored


def observations(readings: list[dict]) -> dict[str, list[tuple[str, str]]]:
    """Per field, every non-empty thing the readings said about it, with its source."""
    grouped: dict[str, list[tuple[str, str]]] = {field: [] for field in DNA_FIELDS}
    for reading in readings:
        for field in DNA_FIELDS:
            value = (reading.get(field) or "").strip()
            if value and value != EMPTY_MARKER:
                grouped[field].append((reading["source"], value))
    return grouped


def hex_frequency(grouped: dict[str, list[tuple[str, str]]]) -> list[tuple[str, int]]:
    """Hex codes across the palette observations, most-stated first.

    Counted here rather than asked for, because this is arithmetic and the model is being paid
    for judgement. A colour eleven readings saw is the brand's; one that appears once is a
    campaign's, and the difference is the whole question.
    """
    counts: Counter[str] = Counter()
    for _, value in grouped["palette"]:
        counts.update(code.upper() for code in HEX_RE.findall(value))
    return counts.most_common()


def build_prompt(grouped: dict[str, list[tuple[str, str]]], readings: int) -> str:
    blocks = []
    for field in DNA_FIELDS:
        entries = grouped[field]
        listed = "\n".join(
            f"{i}. [{source}] {value}" for i, (source, value) in enumerate(entries, 1)
        ) or "(no reading described this field)"
        block = f"## {field} — {len(entries)} of {readings} readings\n{listed}"
        if field == "palette":
            frequency = hex_frequency(grouped)
            if frequency:
                counted = ", ".join(f"{code} ({n})" for code, n in frequency)
                block += f"\n\nHex codes by how many observations state them: {counted}"
        blocks.append(block)
    return CONSOLIDATE_INSTRUCTION.format(readings=readings, observations="\n\n".join(blocks))


async def consolidate(prompt: str, model: str, max_tokens: int) -> dict:
    client = scanner.genai.Client(api_key=scanner.api_key())
    return await scanner._create(
        client,
        model=model,
        system_instruction=scanner.BRAND_DNA_SYSTEM_PROMPT,
        input=prompt,
        response_format=scanner._json_response_format(BrandDNASchema),
        generation_config={"thinking_level": "high", "max_output_tokens": max_tokens},
    )


def single_footer(dna: dict, grouped: dict[str, list[tuple[str, str]]]) -> str | None:
    """Reduce `mandatory_footer` to one line, by how many readings state each candidate.

    The prompt asks for one line; this makes sure of it, because nothing downstream will. The
    app sets this value verbatim as the footer of every visual it renders, so the consolidation
    handing back three candidates joined with a slash — a competition rules line, an app line
    and one naming a September start date — is not a description to be tidied later, it is copy
    that gets typeset. Candidates are scored by how many of the footer observations contain
    them, which is countable and needs no second opinion.
    """
    value = (dna.get("mandatory_footer") or "").strip()
    candidates = [part.strip(" ·—-") for part in re.split(r"\s+/\s+|\n", value) if part.strip()]
    if len(candidates) < 2:
        return None

    seen = [text.lower() for _, text in grouped["mandatory_footer"]]
    best = max(candidates, key=lambda c: (sum(c.lower() in line for line in seen), -len(c)))
    dna["mandatory_footer"] = best
    return best


def enforce_support(dna: dict, grouped: dict[str, list[tuple[str, str]]],
                    minimum: int) -> list[str]:
    """Blank any field too thinly attested to be a constant. Returns the fields blanked.

    The model is told to do this and mostly does; this makes it a rule rather than a request.
    One reading out of fourteen is a single batch of twelve images, which is one campaign burst
    — not something to hold every future visual to.
    """
    blanked = []
    for field in DNA_FIELDS:
        if dna.get(field) and len(grouped[field]) < minimum:
            dna[field] = ""
            blanked.append(field)
    return blanked


def append_to_log(path: Path, dna: dict, grouped: dict[str, list[tuple[str, str]]],
                  readings: int, outcome: str) -> None:
    """Record the consolidation in the log it came from.

    Written as its own section rather than as a batch, so a later run of this script reads the
    same fourteen readings and not its own previous answer.
    """
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"### Consolidated brand setup — {stamp}",
        "",
        f"From {readings} batch readings in this log. Support is how many of them described "
        f"the field.",
        "",
    ]
    for field in DNA_FIELDS:
        value = (dna.get(field) or "").strip()
        support = f"{len(grouped[field])}/{readings}"
        lines.append(f"- **{field}** ({support}) — {value or '_no consistent rule_'}")
    lines += ["", f"**Outcome:** {outcome}"]
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("markdown", type=Path, help="a brand-learnings.md written by the scanner")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--brand", help="brand name in the app; created if absent")
    group.add_argument("--brand-id", help="existing brand id")
    parser.add_argument("--api", default=scanner.DEFAULT_API, help=f"default {scanner.DEFAULT_API}")
    parser.add_argument("--model", default=scanner.DEFAULT_MODEL,
                        help=f"default {scanner.DEFAULT_MODEL}")
    parser.add_argument("--max-output-tokens", type=int, default=65536)
    parser.add_argument("--min-support", type=int, default=2,
                        help="readings a field needs before it counts as constant (default 2)")
    parser.add_argument("--dry-run", action="store_true", help="print it, write nothing")
    parser.add_argument("--no-lock", dest="lock", action="store_false",
                        help="leave the DNA unlocked, so a stage-5 refresh may overwrite it")
    parser.add_argument("--force", action="store_true", help="replace DNA that is already locked")
    parser.add_argument("--logo", type=Path, help="brand logo to upload")
    parser.add_argument("--upload-references", action="store_true",
                        help="stage 4 — upload the creatives this log names, minus the ignored")
    parser.add_argument("--save", type=Path, help="also write the result and its inputs as JSON")
    parser.add_argument("--no-log", dest="log", action="store_false",
                        help="do not append the consolidation to the markdown file")
    args = parser.parse_args()

    if not args.markdown.is_file():
        raise SystemExit(f"{args.markdown} is not a file")
    if not scanner.api_key():
        raise SystemExit("no GEMINI_API_KEY — export it, or set it in app/backend/.env")

    readings, files, ignored = parse(args.markdown.read_text(encoding="utf-8"))
    if not readings:
        raise SystemExit(f"no batch readings found in {args.markdown}")
    grouped = observations(readings)

    print(f"{len(readings)} batch readings in {args.markdown.name}")
    for reading in readings:
        described = sum(1 for f in DNA_FIELDS if (reading.get(f) or "").strip())
        print(f"  {reading['source']}: {described}/{len(DNA_FIELDS)} fields")
    frequency = hex_frequency(grouped)
    if frequency:
        top = ", ".join(f"{code}×{n}" for code, n in frequency[:8])
        print(f"  palette hexes, most stated first: {top}")

    print(f"\nconsolidating with {args.model}")
    dna = asyncio.run(consolidate(build_prompt(grouped, len(readings)), args.model,
                                  args.max_output_tokens))
    if footer := single_footer(dna, grouped):
        print(f"  mandatory_footer held several candidates — kept the most stated: {footer!r}")
    blanked = enforce_support(dna, grouped, args.min_support)
    if blanked:
        print(f"  blanked for support below {args.min_support}: {', '.join(blanked)}")

    print()
    for field in DNA_FIELDS:
        value = (dna.get(field) or "").strip()
        print(f"{field} ({len(grouped[field])}/{len(readings)}):")
        print(f"  {value or '(no consistent rule)'}")

    filled = sum(1 for field in DNA_FIELDS if (dna.get(field) or "").strip())
    print(f"\n{filled} of {len(DNA_FIELDS)} fields consistent across {len(readings)} readings")

    if args.save:
        args.save.write_text(
            json.dumps({"brand_dna": dna, "readings": readings,
                        "hex_frequency": frequency, "ignored": ignored},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"saved to {args.save}")

    if args.dry_run:
        print("\n--dry-run: nothing written to the app")
        if args.log:
            append_to_log(args.markdown, dna, grouped, len(readings),
                          "Dry run — nothing written to the app.")
        return

    # The images this log names, for the optional stage-4 upload: only the ones still on disk
    # beside it, and none the model ignored as not Carrefour brand evidence.
    folder = args.markdown.parent
    held_back = {name for name in files if any(name in line for line in ignored)}
    paths = [folder / name for name in dict.fromkeys(files)
             if name not in held_back and (folder / name).is_file()]
    if args.upload_references:
        print(f"\n{len(paths)} creatives named in the log will be uploaded as references "
              f"({len(held_back)} held back as ignored)")

    outcome = asyncio.run(
        scanner.push(args.api, args.brand, args.brand_id, dna, args.lock, args.force, paths,
                     args.upload_references, args.logo)
    )
    if args.log:
        append_to_log(args.markdown, dna, grouped, len(readings), outcome)


if __name__ == "__main__":
    main()
