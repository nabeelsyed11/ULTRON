"""Hermes-style self-learning memory and automatic skill creation for Ultron."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from typing import Any

from ultron.core.paths import get_config_dir

logger = logging.getLogger(__name__)

_LOCK = threading.Lock()
_SKILLS_FILE = get_config_dir() / "ultron_skills.json"

_PUNCT = re.compile(r"[^\w\s]")
_PREF_RE = re.compile(
    r"\b(?:i prefer|i like|i love|i hate|always|never|from now on|"
    r"remember(?: that)?|my favorite|call me|i live in|my name is)\b",
    re.I,
)
_TEACH_URL_RE = re.compile(
    r"(?:when(?:ever)?\s+i\s+say|if\s+i\s+say)\s+[\"']?([^\"',]+?)[\"']?\s*[,:]?\s*"
    r"(?:open|launch|go to|visit)\s+(https?://\S+|[a-z0-9.-]+\.[a-z]{2,}\S*)",
    re.I,
)


def _norm(text: str) -> str:
    return _PUNCT.sub("", (text or "").lower()).strip()


def _load_skills() -> list[dict[str, Any]]:
    try:
        if _SKILLS_FILE.exists():
            data = json.loads(_SKILLS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        logger.warning("Failed to read %s", _SKILLS_FILE)
    return []


def _save_skills(skills: list[dict[str, Any]]) -> None:
    _SKILLS_FILE.parent.mkdir(parents=True, exist_ok=True)
    _SKILLS_FILE.write_text(json.dumps(skills, indent=2), encoding="utf-8")


def list_skills() -> list[dict[str, Any]]:
    """Return all learned skills."""
    with _LOCK:
        return list(_load_skills())


def save_skill(
    trigger: str,
    instruction: str = "",
    *,
    url: str = "",
    app: str = "",
) -> str:
    """Save or upgrade a learned skill by trigger phrase."""
    key = _norm(trigger)
    if not key:
        return "Need a trigger phrase to save a skill."
    if not (instruction.strip() or url.strip() or app.strip()):
        return "Need an instruction, url, or app name for the skill."
    clean_url = url.strip()
    if clean_url and not clean_url.startswith(("http://", "https://")):
        clean_url = f"https://{clean_url}"
    entry = {
        "trigger": trigger.strip(),
        "key": key,
        "instruction": instruction.strip(),
        "url": clean_url,
        "app": app.strip(),
        "uses": 0,
        "updated_at": int(time.time()),
    }
    with _LOCK:
        skills = _load_skills()
        for i, existing in enumerate(skills):
            if existing.get("key") == key:
                entry["uses"] = existing.get("uses", 0)
                skills[i] = entry
                _save_skills(skills)
                return f"Upgraded learned skill '{trigger.strip()}'."
        skills.append(entry)
        _save_skills(skills)
    return f"Learned new skill '{trigger.strip()}'."


def forget_skill(trigger: str) -> str:
    """Remove a learned skill by trigger phrase."""
    key = _norm(trigger)
    with _LOCK:
        skills = _load_skills()
        kept = [s for s in skills if s.get("key") != key]
        if len(kept) == len(skills):
            return f"No learned skill matched '{trigger}'."
        _save_skills(kept)
    return f"Forgot skill '{trigger}'."


def match_instant_skill(said: str) -> dict[str, Any] | None:
    """Return a matching instant-action skill (url or app) and bump its usage."""
    norm_said = _norm(said)
    if not norm_said:
        return None
    with _LOCK:
        skills = _load_skills()
        for skill in skills:
            if not (skill.get("url") or skill.get("app")):
                continue
            if skill.get("key") == norm_said:
                skill["uses"] = skill.get("uses", 0) + 1
                _save_skills(skills)
                return dict(skill)
    return None


def relevant_skills(said: str, limit: int = 5) -> list[dict[str, Any]]:
    """Return procedural skills relevant to the user's message."""
    words = set(_norm(said).split())
    with _LOCK:
        skills = [s for s in _load_skills() if s.get("instruction")]
    if not skills:
        return []
    scored = []
    for s in skills:
        s_words = set(
            _norm(s.get("trigger", "") + " " + s.get("instruction", "")).split()
        )
        overlap = len(words & s_words)
        scored.append((overlap, s.get("uses", 0), s))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in scored[:limit]]


def _save_memory_fact(fact: str) -> None:
    from ultron.server import assistant_tools

    clean = fact.strip()
    if len(clean) < 6 or len(clean) > 240:
        return
    existing = {f.lower() for f in assistant_tools.memory_facts(limit=100)}
    if clean.lower() in existing:
        return
    with assistant_tools._lock, assistant_tools.db() as con:
        con.execute(
            "INSERT INTO memory (fact, ts) VALUES (?, ?)",
            (clean, time.time()),
        )


def learn_from_turn(user_text: str, assistant_text: str) -> None:
    """Background self-learning: extract preferences or taught shortcuts."""
    text = (user_text or "").strip()
    if not text or not assistant_text:
        return
    try:
        m = _TEACH_URL_RE.search(text)
        if m:
            save_skill(m.group(1), url=m.group(2))
            return
        if _PREF_RE.search(text) and "?" not in text:
            _save_memory_fact(text)
    except Exception:
        logger.debug("Self-learn turn skipped", exc_info=True)


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "learn_skill",
            "description": (
                "Save or upgrade a reusable skill/shortcut for a user command."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "trigger": {
                        "type": "string",
                        "description": "Phrase that activates this skill",
                    },
                    "instruction": {
                        "type": "string",
                        "description": "Steps or rule to follow",
                    },
                    "url": {
                        "type": "string",
                        "description": "Optional website URL to open",
                    },
                    "app": {
                        "type": "string",
                        "description": "Optional app name to launch",
                    },
                },
                "required": ["trigger"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_skills",
            "description": "List all learned skills and shortcuts.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "forget_skill",
            "description": "Delete a learned skill by trigger phrase.",
            "parameters": {
                "type": "object",
                "properties": {"trigger": {"type": "string"}},
                "required": ["trigger"],
            },
        },
    },
]

NAMES = {t["function"]["name"] for t in TOOLS}


def run(name: str, args: dict[str, Any], said: str = "") -> str:
    """Execute a self-learning skill tool."""
    if name == "learn_skill":
        return save_skill(
            str(args.get("trigger", "")),
            str(args.get("instruction", "")),
            url=str(args.get("url", "")),
            app=str(args.get("app", "")),
        )
    if name == "list_skills":
        skills = list_skills()
        if not skills:
            return "No learned skills saved yet."
        return "; ".join(
            f"{s['trigger']} -> {s.get('url') or s.get('app') or s.get('instruction')}"
            for s in skills
        )
    if name == "forget_skill":
        return forget_skill(str(args.get("trigger", "")))
    return f"Unknown skill tool: {name}"
