"""
Campaign Deep Research Service
==============================
Runs the "Complete Marketing Campaign Intelligence & Reconstruction" prompt
through the Gemini Deep Research agent for one campaign row from
data/campaigns.csv, then saves the report, the CSV tables and metadata.

Default flow = polling (background=True + interactions.get), per the official snippet.
Optional flow = streaming with reconnect, adapted from
services/deep_research_service.py (Bringo version, Stage 2).
"""
import base64
import csv
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

DEEP_RESEARCH_AGENT = "deep-research-preview-04-2026"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = PROJECT_ROOT / "prompts" / "campaign_deep_research.md"
CSV_PATH = PROJECT_ROOT / "data" / "campaigns.csv"
OUTPUT_DIR = PROJECT_ROOT / "output"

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
    return genai.Client(api_key=api_key)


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

    return {
        "CAMPAIGN_ID": _v(row, "campaign_id") or UNKNOWN,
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


def campaign_dir(campaign_id: str) -> Path:
    d = OUTPUT_DIR / re.sub(r"[^A-Za-z0-9._-]+", "_", campaign_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_meta(out_dir: Path, meta: Dict) -> None:
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def read_meta(out_dir: Path) -> Dict:
    p = out_dir / "meta.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


_CSV_BLOCK = re.compile(
    r"```csv[^\n]*?filename\s*=\s*[\"']?([\w.-]+\.csv)[\"']?[^\n]*\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)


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


def _output_text(interaction) -> str:
    text = getattr(interaction, "output_text", None)
    if text:
        return text
    parts = [
        item.text
        for item in (getattr(interaction, "outputs", None) or [])
        if getattr(item, "type", None) == "text" and getattr(item, "text", None)
    ]
    return "\n".join(parts)


def _save_images(interaction, out_dir: Path) -> List[str]:
    """Best effort: save image outputs produced by visualization='auto'."""
    saved: List[str] = []
    for i, item in enumerate(getattr(interaction, "outputs", None) or []):
        if getattr(item, "type", None) != "image" or not getattr(item, "data", None):
            continue
        data = item.data
        raw = data if isinstance(data, (bytes, bytearray)) else base64.b64decode(data)
        mime = getattr(item, "mime_type", None) or "image/png"
        ext = mime.split("/")[-1].split("+")[0] or "png"
        img_dir = out_dir / "images"
        img_dir.mkdir(exist_ok=True)
        path = img_dir / f"viz_{i:02d}.{ext}"
        path.write_bytes(raw)
        saved.append(str(path.relative_to(out_dir)))
    return saved


def save_outputs(out_dir: Path, text: str, interaction=None) -> Dict:
    (out_dir / "report.md").write_text(text or "", encoding="utf-8")

    tables = extract_csv_tables(text)
    if tables:
        tdir = out_dir / "tables"
        tdir.mkdir(exist_ok=True)
        for name, body in tables.items():
            (tdir / name).write_text(body, encoding="utf-8")

    images: List[str] = []
    if interaction is not None:
        try:
            images = _save_images(interaction, out_dir)
        except Exception as e:  # never lose the report because of an image
            logger.warning(f"Image extraction skipped: {e}")

    return {"chars": len(text or ""), "tables": sorted(tables), "images": images}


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

    def _consume(events):
        nonlocal interaction_id, last_event_id, text, done, error
        for chunk in events:
            et = getattr(chunk, "event_type", "")
            if et == "interaction.start" and getattr(chunk, "interaction", None):
                interaction_id = chunk.interaction.id
                on_start(interaction_id)
            if getattr(chunk, "event_id", None):
                last_event_id = chunk.event_id
            if et == "content.delta":
                d = chunk.delta
                if d.type == "text":
                    text += d.text
                elif d.type == "thought_summary":
                    on_thought(getattr(getattr(d, "content", None), "text", "") or "")
            if et in ("interaction.complete", "interaction.completed"):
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
    (out_dir / "prompt.md").write_text(prompt, encoding="utf-8")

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
        print(f"Research started: {iid}  (saved to {out_dir / 'meta.json'})", flush=True)

    interaction = None
    error: Optional[str] = None
    text = ""

    if stream and not resume_id:
        with open(out_dir / "thoughts.log", "a", encoding="utf-8") as thoughts:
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
            error = str(getattr(interaction, "error", None) or f"status={status}")
        text = _output_text(interaction)

    meta["finished_at"] = _now()
    meta["elapsed_seconds"] = round(time.time() - t0, 1)
    meta["status"] = "failed" if error else "completed"
    if error:
        meta["error"] = error
    if text:
        meta.update(save_outputs(out_dir, text, interaction))
    write_meta(out_dir, meta)
    meta["output_dir"] = str(out_dir)
    return meta
