"""
Campaign Deep Research Service
==============================
Runs the "Complete Marketing Campaign Intelligence & Reconstruction" prompt
through the Gemini Deep Research agent for one campaign row from
data_campaigns/campaigns.csv, then saves the report, the CSV tables and metadata
to data_campaigns/<campaign_id>/.

Default flow = polling (background=True + interactions.get), per the official snippet.
Optional flow = streaming with reconnect, adapted from
services/deep_research_service.py (Bringo version, Stage 2).
"""
import base64
import csv
import io
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional

from services.kg_postprocess import known_entities_for_prompt, postprocess, slug
from services.youtube_check import check_videos

logger = logging.getLogger(__name__)

DEEP_RESEARCH_AGENT = "deep-research-preview-04-2026"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = PROJECT_ROOT / "prompts" / "campaign_deep_research.md"
DATA_DIR = PROJECT_ROOT / "data_campaigns"
CSV_PATH = DATA_DIR / "campaigns.csv"
OUTPUT_DIR = DATA_DIR  # one folder per campaign: data_campaigns/<campaign_id>/

DEFAULT_MARKET = "Romania"
UNKNOWN = "Unknown"

TOOLS = [
    {"type": "google_search"},
    {"type": "url_context"},
]

AGENT_CONFIG = {
    "type": "deep-research",
    "thinking_summaries": "auto",
    "visualization": "auto",
}

TERMINAL_OK = {"completed"}
TERMINAL_FAIL = {"failed", "cancelled", "canceled", "incomplete", "expired"}


# ── Client ──────────────────────────────────────────────────────────────────


def make_client():
    """Gemini API client (not Vertex: the Interactions API returns 403 on Vertex)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(PROJECT_ROOT / ".env")
    except ImportError:
        pass

    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY (or GOOGLE_API_KEY) in the environment or in .env")
    # The deep-research agent is only exposed on v1beta; newer SDKs default to v1.
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


# ── Input: CSV row -> prompt ────────────────────────────────────────────────


def load_campaigns(csv_path: Path = CSV_PATH) -> List[Dict[str, str]]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_campaign(csv_path: Path = CSV_PATH, index: int = 0, campaign_id: Optional[str] = None) -> Dict[str, str]:
    rows = load_campaigns(csv_path)
    if campaign_id:
        for row in rows:
            if (row.get("campaign_id") or "").strip() == campaign_id:
                return row
        raise KeyError(f"campaign_id {campaign_id!r} not found in {csv_path}")
    if not 0 <= index < len(rows):
        raise IndexError(f"index {index} out of range (0..{len(rows) - 1})")
    return rows[index]


def _v(row: Dict[str, str], key: str) -> str:
    return (row.get(key) or "").strip()


def campaign_to_placeholders(row: Dict[str, str]) -> Dict[str, str]:
    period = _v(row, "period") or UNKNOWN
    evidence = _v(row, "period_evidence")
    if evidence:
        period = f"{period} (evidence: {evidence})"

    notes = [n for n in (
        _v(row, "notes"),
        f"Period evidence / known social leads: {evidence}" if evidence else "",
        f"Initial source type: {_v(row, 'source_type')}" if _v(row, "source_type") else "",
        f"Input data last checked: {_v(row, 'checked_at')}" if _v(row, "checked_at") else "",
    ) if n]

    campaign_key = _v(row, "campaign_id") or UNKNOWN
    graph_id, known = known_entities_for_prompt(campaign_key)
    graph_id = graph_id or f"campaign:{slug(_v(row, 'campaign_title') or campaign_key)}"

    return {
        "CAMPAIGN_ID": campaign_key,
        "CAMPAIGN_GRAPH_ID": graph_id,
        "KNOWN_GRAPH_ENTITIES": known,
        "CAMPAIGN_TITLE": _v(row, "campaign_title") or UNKNOWN,
        "BRAND": _v(row, "brand") or UNKNOWN,
        "BRAND_INDUSTRY": _v(row, "brand_industry_analyst") or UNKNOWN,
        "MARKET": _v(row, "market") or DEFAULT_MARKET,
        "PERIOD": period,
        "CAMPAIGN_FORMAT": _v(row, "format") or UNKNOWN,
        "AGENCIES_AND_PARTNERS": _v(row, "ecosystem_credit") or UNKNOWN,
        "ARTISTS_AND_CREATORS": _v(row, "artists")
        or "Unknown – see Additional notes / period evidence for social handles",
        "AWARDS": _v(row, "recognition") or UNKNOWN,
        "SOURCE_URL": _v(row, "source_url") or UNKNOWN,
        "NOTES": " | ".join(notes) or UNKNOWN,
    }


def build_prompt(row: Dict[str, str], template_path: Path = PROMPT_PATH) -> str:
    prompt = template_path.read_text(encoding="utf-8")
    for key, value in campaign_to_placeholders(row).items():
        prompt = prompt.replace(f"[{key}]", value)
    leftover = re.findall(r"\[[A-Z_]{4,}\]", prompt)
    if leftover:
        raise ValueError(f"Unfilled placeholders in prompt: {sorted(set(leftover))}")
    return prompt


# ── Output helpers ──────────────────────────────────────────────────────────


# Layout of one campaign folder (data_campaigns/<campaign_id>/):
#   data/                 CSV tables for the knowledge graph
#   report/report.md      narrative report
#   report/images/        charts generated by the agent
#   research_run/         prompt.md, thoughts.log, run_meta.json (how the data was produced)
DATA_SUBDIR = "data"
REPORT_SUBDIR = "report"
RUN_SUBDIR = "research_run"
RAW_TABLES_SUBDIR = "research_run/raw_tables"
RUN_META = "run_meta.json"


def campaign_dir(campaign_id: str) -> Path:
    d = OUTPUT_DIR / re.sub(r"[^A-Za-z0-9._-]+", "_", campaign_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def sub_dir(out_dir: Path, name: str) -> Path:
    d = out_dir / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_meta(out_dir: Path, meta: Dict) -> None:
    path = sub_dir(out_dir, RUN_SUBDIR) / RUN_META
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def read_meta(out_dir: Path) -> Dict:
    p = out_dir / RUN_SUBDIR / RUN_META
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


_CSV_BLOCK = re.compile(
    r"```csv[^\n]*?filename\s*=\s*[\"']?([\w.-]+\.csv)[\"']?[^\n]*\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)


def check_csv_shape(body: str) -> Optional[str]:
    """Describe rows whose field count differs from the header, or None if all match."""
    rows = list(csv.reader(io.StringIO(body)))
    if not rows:
        return "empty table"
    width = len(rows[0])
    bad = [f"row {i}: {len(r)}" for i, r in enumerate(rows[1:], 2) if r and len(r) != width]
    if not bad:
        return None
    return f"header has {width} fields; mismatched rows: " + ", ".join(bad[:10])


def extract_csv_tables(text: str) -> Dict[str, str]:
    """{filename: csv_text} for every ```csv filename=x.csv block.
    If the same file appears twice, the second block's rows (minus header) are appended."""
    tables: Dict[str, str] = {}
    for name, body in _CSV_BLOCK.findall(text or ""):
        body = body.strip()
        if not body:
            continue
        if name in tables:
            rows = body.split("\n", 1)[1] if "\n" in body else ""
            if rows:
                tables[name] += rows.strip() + "\n"
        else:
            tables[name] = body + "\n"
    return tables


def _output_items(interaction) -> list:
    """Flat list of output content items.

    Older SDKs expose `interaction.outputs`; google-genai >= 3.x exposes
    `interaction.steps`, where model_output steps carry a `content` list.
    """
    items = list(getattr(interaction, "outputs", None) or [])
    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) in ("model_output", None) or getattr(step, "content", None):
            items.extend(getattr(step, "content", None) or [])
    single = getattr(interaction, "output_image", None)
    if single is not None:
        items.append(single)
    return items


def _output_text(interaction) -> str:
    text = getattr(interaction, "output_text", None)
    if text:
        return text
    parts = [
        item.text
        for item in _output_items(interaction)
        if getattr(item, "type", None) == "text" and getattr(item, "text", None)
    ]
    return "\n".join(parts)


def _interaction_error(interaction) -> Optional[str]:
    err = getattr(interaction, "error", None) or getattr(interaction, "errors", None)
    return str(err) if err else None


def _save_images(interaction, out_dir: Path) -> List[str]:
    """Best effort: save image outputs produced by visualization='auto'."""
    saved: List[str] = []
    seen: set = set()  # output_image usually repeats the last image already in steps
    for i, item in enumerate(_output_items(interaction)):
        if getattr(item, "type", None) != "image" or not getattr(item, "data", None):
            continue
        data = item.data
        raw = data if isinstance(data, (bytes, bytearray)) else base64.b64decode(data)
        if raw in seen:
            continue
        seen.add(raw)
        mime = getattr(item, "mime_type", None) or "image/png"
        ext = mime.split("/")[-1].split("+")[0] or "png"
        img_dir = sub_dir(out_dir, f"{REPORT_SUBDIR}/images")
        path = img_dir / f"viz_{i:02d}.{ext}"
        path.write_bytes(raw)
        saved.append(str(path.relative_to(out_dir)))
    return saved


def save_outputs(out_dir: Path, text: str, interaction=None, campaign_key: Optional[str] = None) -> Dict:
    (sub_dir(out_dir, REPORT_SUBDIR) / "report.md").write_text(text or "", encoding="utf-8")

    tables = extract_csv_tables(text)
    table_issues: Dict[str, str] = {}
    if tables:
        # Agent output is kept untouched; data/ is produced by kg_postprocess below.
        tdir = sub_dir(out_dir, RAW_TABLES_SUBDIR)
        for name, body in tables.items():
            (tdir / name).write_text(body, encoding="utf-8")
            issue = check_csv_shape(body)
            if issue:
                table_issues[name] = issue
                logger.warning(f"{name}: {issue}")

    images: List[str] = []
    if interaction is not None:
        try:
            images = _save_images(interaction, out_dir)
        except Exception as e:  # never lose the report because of an image
            logger.warning(f"Image extraction skipped: {e}")

    out = {"chars": len(text or ""), "tables": sorted(tables), "images": images}
    if table_issues:
        out["table_issues"] = table_issues
    if tables and campaign_key:
        try:
            videos = check_videos(tables.values(), sub_dir(out_dir, RUN_SUBDIR))
            out["youtube_videos"] = {s: sum(v["status"] == s for v in videos.values()) for s in ("ok", "missing", "unreadable")}
        except Exception as e:
            logger.warning(f"YouTube check failed: {e}")
            out["youtube_error"] = str(e)
        try:
            out["postprocess"] = postprocess(out_dir, campaign_key)
        except Exception as e:  # never lose the raw output because of post-processing
            logger.warning(f"Post-processing failed: {e}")
            out["postprocess_error"] = str(e)
    return out


# ── Deep Research: polling (default) ────────────────────────────────────────


def start_interaction(client, prompt: str):
    return client.interactions.create(
        agent=DEEP_RESEARCH_AGENT,
        input=prompt,
        background=True,
        tools=TOOLS,
        agent_config=AGENT_CONFIG,
    )


def poll_interaction(client, interaction_id: str, poll_seconds: int = 10,
                     on_status: Optional[Callable[[str, float], None]] = None):
    t0 = time.time()
    while True:
        try:
            interaction = client.interactions.get(interaction_id)
        except Exception as e:  # transient network error: keep polling
            logger.warning(f"Poll failed ({e}); retrying in {poll_seconds}s")
            time.sleep(poll_seconds)
            continue
        status = str(getattr(interaction, "status", "unknown"))
        if on_status:
            on_status(status, time.time() - t0)
        if status in TERMINAL_OK or status in TERMINAL_FAIL:
            return interaction
        time.sleep(poll_seconds)


# ── Deep Research: streaming with reconnect (optional) ─────────────────────


def stream_interaction(client, prompt: str, on_start: Callable[[str], None],
                       on_thought: Callable[[str], None]):
    """Returns (interaction_id, text, error)."""
    interaction_id: Optional[str] = None
    last_event_id: Optional[str] = None
    text = ""
    done = False
    error: Optional[str] = None

    # Event names differ across SDK versions:
    #   old: interaction.start / content.delta
    #   new (google-genai >= 3.x): interaction.created / step.delta
    start_events = ("interaction.start", "interaction.created", "interaction.create")
    delta_events = ("content.delta", "step.delta")
    done_events = ("interaction.complete", "interaction.completed")

    def _consume(events):
        nonlocal interaction_id, last_event_id, text, done, error
        for chunk in events:
            et = getattr(chunk, "event_type", "")
            if et in start_events and getattr(chunk, "interaction", None):
                # Continuation hops emit a fresh interaction.created; track the latest id.
                new_id = getattr(chunk.interaction, "id", None)
                if new_id and new_id != interaction_id:
                    interaction_id = new_id
                    on_start(interaction_id)
            elif et == "interaction.status_update" and not interaction_id and getattr(chunk, "interaction_id", None):
                interaction_id = chunk.interaction_id
                on_start(interaction_id)
            if getattr(chunk, "event_id", None):
                last_event_id = chunk.event_id
            if et in delta_events:
                d = chunk.delta
                dt = getattr(d, "type", None)
                if dt == "text":
                    text += d.text or ""
                elif dt == "thought_summary":
                    on_thought(getattr(getattr(d, "content", None), "text", "") or "")
            if et in done_events:
                # Intermediate continuation hops also end with interaction.completed.
                status = str(getattr(getattr(chunk, "interaction", None), "status", "") or "")
                if status != "requires_continuation":
                    done = True
            elif et == "interaction.status_update" and str(getattr(chunk, "status", "")) in TERMINAL_FAIL:
                error = f"status={chunk.status}"
                done = True
            elif et == "error":
                error = str(getattr(chunk, "error", chunk))
                done = True

    try:
        _consume(client.interactions.create(
            agent=DEEP_RESEARCH_AGENT,
            input=prompt,
            background=True,
            store=True,
            stream=True,
            tools=TOOLS,
            agent_config=AGENT_CONFIG,
        ))
    except Exception as e:
        logger.warning(f"Initial stream dropped: {e}")

    while not done and interaction_id:
        logger.info(f"Reconnecting (last event: {last_event_id})…")
        time.sleep(5)
        try:
            _consume(client.interactions.get(id=interaction_id, stream=True, last_event_id=last_event_id))
        except Exception as e:
            logger.warning(f"Reconnect failed: {e}")

    return interaction_id, text, error


# ── High-level entry point ──────────────────────────────────────────────────


def run_campaign(row: Dict[str, str], client=None, stream: bool = False,
                 resume_id: Optional[str] = None, poll_seconds: int = 10) -> Dict:
    cid = _v(row, "campaign_id") or "UNKNOWN"
    out_dir = campaign_dir(cid)
    prompt = build_prompt(row)
    run_dir = sub_dir(out_dir, RUN_SUBDIR)
    (run_dir / "prompt.md").write_text(prompt, encoding="utf-8")

    client = client or make_client()
    meta = read_meta(out_dir) if resume_id else {}
    meta.update({
        "campaign_id": cid,
        "campaign_title": _v(row, "campaign_title"),
        "agent": DEEP_RESEARCH_AGENT,
        "mode": "resume" if resume_id else ("stream" if stream else "poll"),
    })
    meta.setdefault("started_at", _now())
    t0 = time.time()

    def _log_status(status: str, elapsed: float):
        print(f"  [{elapsed / 60:5.1f} min] status={status}", flush=True)

    def _register(iid: str):
        meta["interaction_id"] = iid
        write_meta(out_dir, meta)
        print(f"Research started: {iid}  (saved to {run_dir / RUN_META})", flush=True)

    interaction = None
    error: Optional[str] = None
    text = ""

    if stream and not resume_id:
        with open(run_dir / "thoughts.log", "a", encoding="utf-8") as thoughts:
            def _on_thought(t: str):
                thoughts.write(f"[{_now()}] {t}\n\n")
                thoughts.flush()
                print(f"  ◦ {t[:160].replace(chr(10), ' ')}", flush=True)

            iid, text, error = stream_interaction(client, prompt, _register, _on_thought)
        if iid and not error:
            # Final object: output_text fallback + visualization images.
            interaction = poll_interaction(client, iid, poll_seconds, _log_status)
            text = text or _output_text(interaction)
        elif not iid:
            error = error or "stream ended before an interaction id was received"
    else:
        if resume_id:
            iid = resume_id
            meta["interaction_id"] = iid
            write_meta(out_dir, meta)
            print(f"Resuming: {iid}", flush=True)
        else:
            iid = start_interaction(client, prompt).id
            _register(iid)

        interaction = poll_interaction(client, iid, poll_seconds, _log_status)
        status = str(getattr(interaction, "status", ""))
        if status not in TERMINAL_OK:
            error = _interaction_error(interaction) or f"status={status}"
        text = _output_text(interaction)

    meta["finished_at"] = _now()
    meta["elapsed_seconds"] = round(time.time() - t0, 1)
    meta["status"] = "failed" if error else "completed"
    if error:
        meta["error"] = error
    if text:
        meta.update(save_outputs(out_dir, text, interaction, campaign_key=cid))
    write_meta(out_dir, meta)
    meta["output_dir"] = str(out_dir)
    return meta
