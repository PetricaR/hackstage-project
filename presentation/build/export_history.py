"""Exports the Claude Code conversation history of this project as one Markdown file, with secrets and personal data removed.

    .venv/bin/python presentation/build/export_history.py [transcripts_dir] [out.md]

Kept: what the person asked, what the assistant answered, and one line per tool call (which tool, on what).
Dropped: tool outputs, file contents, images, the model's private reasoning, system and IDE reminders.
Redacted: API keys and tokens, every value of the local .env, e-mail addresses, private links (hackstage.ai/pass),
the home folder in paths, and account identifiers.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".claude/projects/-Users-radanpetrica-PFA-Projects-hackstage-project"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "presentation/ai-conversation-history.md"

MAX_TEXT = 6000        # characters per message, the rest is cut with a note
MAX_SUBAGENT = 1500    # characters per sub-agent message

# ── redaction ──────────────────────────────────────────────────────────────
PATTERNS = [
    (re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{20,}"), "[REDACTED_KEY]"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"ya29\.[A-Za-z0-9_\-\.]{20,}"), "[REDACTED_OAUTH_TOKEN]"),
    (re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"), "[REDACTED_JWT]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9_\-\.=]{16,}"), r"\1 [REDACTED]"),
    (re.compile(r"(?i)\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|SESSION_?ID|APP_ID)[A-Z0-9_]*)\s*[=:]\s*['\"]?[^\s'\"`,;]{6,}"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)(sessionid|csrftoken|ds_user_id)=[^;\s'\"]+"), r"\1=[REDACTED]"),
    (re.compile(r"https?://hackstage\.ai/pass\?[^\s)\"'>]+"), "https://hackstage.ai/pass?[REDACTED]"),
    (re.compile(r"\b(?:HS-[A-Z0-9]{6})\b"), "[REDACTED_PASS]"),
    (re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), "[REDACTED_EMAIL]"),
    (re.compile(r"/Users/[^/\s]+"), "~"),
    (re.compile(r"/private/tmp/claude-\d+/[^\s)`'\"]*"), "[temp]"),
]


def env_values() -> list[str]:
    env = ROOT / ".env"
    vals = []
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                v = line.split("=", 1)[1].strip().strip("'\"")
                if len(v) >= 8:
                    vals.append(v)
    return vals


ENV_VALUES = env_values()


def redact(text: str) -> str:
    for v in ENV_VALUES:
        text = text.replace(v, "[REDACTED_ENV_VALUE]")
    for rx, rep in PATTERNS:
        text = rx.sub(rep, text)
    return text


# ── cleaning ───────────────────────────────────────────────────────────────
DROP_TAGS = ["system-reminder", "browser_instruction", "ide_selection", "ide_opened_file", "ide_diagnostics", "command-message", "command-args",
             "local-command-stdout", "local-command-stderr", "local-command-caveat", "task-notification", "user-prompt-submit-hook", "functions"]
TAG_RX = re.compile(r"<(%s)\b[^>]*>[\s\S]*?</\1>" % "|".join(map(re.escape, DROP_TAGS)))
PASTE_RX = re.compile(r"<pasted_content\b[^>]*>([\s\S]*?)</pasted_content[^>]*>")


def clean_user(text: str) -> str:
    if text.startswith("This session is being continued from a previous conversation"):
        return "_[The context was compacted here: the automatic summary of the earlier conversation is omitted.]_"
    m = re.search(r"<command-name>(.*?)</command-name>", text)
    text = PASTE_RX.sub(lambda m: "\n> [pasted text]\n" + "\n".join("> " + ln for ln in m.group(1).strip().splitlines()[:40]) + "\n", text)
    text = TAG_RX.sub("", text)
    text = re.sub(r"<command-name>.*?</command-name>", "", text)
    text = re.sub(r"\[Image: [^\]]*\]", "[image]", text).strip()
    if m and not text:
        return f"`{m.group(1)}`"
    return text


def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + f" … _[{len(text) - limit:,} more characters cut]_"


def tool_line(block: dict) -> str:
    name = block.get("name", "tool")
    inp = block.get("input") or {}
    short = name.replace("mcp__", "").replace("claude-in-chrome__", "chrome:")
    detail = (inp.get("description") or inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("query") or inp.get("url")
              or inp.get("prompt") or inp.get("action") or inp.get("skill") or "")
    if isinstance(detail, str) and detail.startswith(str(ROOT)):
        detail = detail[len(str(ROOT)) + 1:]
    detail = " ".join(str(detail).split())[:140]
    return f"- 🔧 `{short}`" + (f" — {detail}" if detail else "")


# ── reading ────────────────────────────────────────────────────────────────
def read(path: Path, limit: int) -> tuple[str | None, list[str], int]:
    """(first timestamp, markdown lines, number of turns) for one transcript."""
    lines: list[str] = []
    first = None
    turns = 0
    tools: list[str] = []

    def flush_tools():
        if tools:
            if len(tools) > 12:
                lines.extend(tools[:10] + [f"- … and {len(tools) - 10} more tool calls"])
            else:
                lines.extend(tools)
            lines.append("")
            tools.clear()

    for raw in path.open(encoding="utf-8", errors="replace"):
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if e.get("type") not in ("user", "assistant") or e.get("isMeta") or e.get("isCompactSummary") and False:
            continue
        first = first or e.get("timestamp")
        content = (e.get("message") or {}).get("content")
        blocks = [{"type": "text", "text": content}] if isinstance(content, str) else (content or [])
        if e["type"] == "user":
            texts = [clean_user(b.get("text", "")) for b in blocks if b.get("type") == "text"]
            texts = [t for t in texts if t]
            if not texts:
                continue
            flush_tools()
            turns += 1
            ts = (e.get("timestamp") or "")[11:16]
            lines += [f"#### 🧑 User · {ts}", "", cut("\n\n".join(texts), limit), ""]
        else:
            for b in blocks:
                if b.get("type") == "text" and b.get("text", "").strip():
                    flush_tools()
                    lines += ["**🤖 Claude:**", "", cut(b["text"].strip(), limit), ""]
                elif b.get("type") == "tool_use":
                    tools.append(tool_line(b))
    flush_tools()
    return first, lines, turns


def main() -> None:
    sessions = []
    for p in sorted(SRC.glob("*.jsonl")):
        first, body, turns = read(p, MAX_TEXT)
        if not body or turns == 0:
            continue
        subs = []
        for sp in sorted((SRC / p.stem / "subagents").glob("*.jsonl")) if (SRC / p.stem / "subagents").is_dir() else []:
            _, sbody, _ = read(sp, MAX_SUBAGENT)
            if sbody:
                subs.append((sp.stem, sbody))
        sessions.append((first or "", p.stem, body, turns, subs))
    sessions.sort()

    out = ["# AI conversation history: WBT Influence Room (HACKSTAGE 2026)", "",
           "The build sessions of team Formare AI with Claude Code (Anthropic), exported from the local transcripts by "
           "`presentation/build/export_history.py`. The app's own model (Gemini) and Gemini Deep Research ran inside the product and the pipelines; "
           "those runs are in the repository (`data/campaigns/*/research_run/`), not here.", "",
           "**What is kept:** every prompt, every answer, and one line per tool call (🔧). **What is left out:** tool outputs, file contents, images, "
           "the model's private reasoning, system reminders. **Redacted:** API keys and tokens, every value of the local `.env`, e-mail addresses, "
           "private links, home-folder paths. Long messages are cut, with a note.", "",
           f"{len(sessions)} sessions, {sum(s[3] for s in sessions)} prompts, from {sessions[0][0][:16].replace('T', ' ')} to {sessions[-1][0][:16].replace('T', ' ')} (UTC).", "",
           "## Sessions", ""]
    for i, (first, sid, body, turns, subs) in enumerate(sessions, 1):
        title = next((ln for ln in body[2:6] if ln and not ln.startswith("#")), "")[:90].replace("\n", " ")
        out.append(f"{i}. [{first[:16].replace('T', ' ')} · {turns} prompts](#session-{i}) — {title}")
    out.append("")
    for i, (first, sid, body, turns, subs) in enumerate(sessions, 1):
        out += ["---", "", f'<a id="session-{i}"></a>', f"## Session {i} · {first[:16].replace('T', ' ')} UTC · {turns} prompts", ""] + body
        for name, sbody in subs:
            out += [f"<details><summary>Sub-agent {name}</summary>", "", *sbody, "</details>", ""]
    text = redact("\n".join(out))
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT} · {len(text) / 1e6:.1f} MB · {len(sessions)} sessions")


if __name__ == "__main__":
    main()
