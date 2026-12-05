import html
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class ParsedKill:
    name: str
    kills: int


@dataclass
class ParsedLootItem:
    name: str
    amount: int


def parse_hunt_analyser(text: str) -> list[ParsedKill]:
    """Extracts the 'Killed Monsters' section from a Tibia Hunt Analyser text."""
    json_rows = _parse_json_hunt_kills(text)
    if json_rows is not None:
        return json_rows

    normalized_text = html.unescape(text)
    lines = normalized_text.splitlines()
    start = None

    for idx, line in enumerate(lines):
        if line.strip().lower() == "killed monsters:":
            start = idx + 1
            break

    if start is None:
        return []

    parsed: list[ParsedKill] = []
    pattern = re.compile(r"^\s*([\d.,]+)x\s+(.+?)\s*$", re.IGNORECASE)

    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            if parsed:
                break
            continue

        if stripped.endswith(":") and parsed:
            break

        match = pattern.match(line)
        if not match:
            continue

        raw_count, raw_name = match.groups()
        count = int(raw_count.replace(".", "").replace(",", ""))
        parsed.append(ParsedKill(name=raw_name.strip(), kills=count))

    return parsed


def parse_looted_items(text: str) -> list[ParsedLootItem]:
    json_rows = _parse_json_looted_items(text)
    if json_rows is not None:
        return json_rows

    normalized_text = html.unescape(text)
    lines = normalized_text.splitlines()
    start = None

    for idx, line in enumerate(lines):
        if line.strip().lower() == "looted items:":
            start = idx + 1
            break

    if start is None:
        return []

    parsed: list[ParsedLootItem] = []
    pattern = re.compile(r"^\s*([\d.,]+)x\s+(.+?)\s*$", re.IGNORECASE)

    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            if parsed:
                break
            continue

        if stripped.endswith(":") and parsed:
            break

        match = pattern.match(line)
        if not match:
            continue

        raw_count, raw_name = match.groups()
        count = int(raw_count.replace(".", "").replace(",", ""))
        parsed.append(ParsedLootItem(name=raw_name.strip(), amount=count))

    return parsed


def parse_hunt_metadata(text: str) -> dict:
    json_metadata = _parse_json_hunt_metadata(text)
    if json_metadata is not None:
        return json_metadata
    return _parse_text_hunt_metadata(text)


def parse_hunt_duration_seconds(text: str) -> int:
    session_range = parse_hunt_session_range(text)
    if session_range is not None:
        start, end = session_range
        return int((end - start).total_seconds())

    metadata = parse_hunt_metadata(text)
    session_duration = _parse_duration_value(metadata.get("session"))
    if session_duration is not None:
        return session_duration

    return 0


def parse_hunt_session_range(text: str) -> tuple[datetime, datetime] | None:
    metadata = parse_hunt_metadata(text)
    session_data = metadata.get("session_data")
    if isinstance(session_data, str):
        parsed = _parse_session_data_range(session_data)
        if parsed is not None:
            return parsed

    payload = _load_json(text)
    if isinstance(payload, dict):
        start = _parse_session_datetime(str(_case_insensitive_get(payload, "Session start") or ""))
        end = _parse_session_datetime(str(_case_insensitive_get(payload, "Session end") or ""))
        if start is not None and end is not None and end > start:
            return start, end

    return None


def normalize_hunt_payload(text: str) -> str:
    parsed_json = _load_json(text)
    if parsed_json is not None:
        return json.dumps(parsed_json, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    lines = [" ".join(html.unescape(line).strip().split()) for line in text.strip().splitlines()]
    return "\n".join(line for line in lines if line)


def _load_json(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _parse_json_hunt_kills(text: str) -> list[ParsedKill] | None:
    payload = _load_json(text)
    if not isinstance(payload, dict):
        return None

    raw_rows = _case_insensitive_get(payload, "Killed Monsters")
    if raw_rows is None:
        return []

    parsed: list[ParsedKill] = []
    if isinstance(raw_rows, dict):
        for name, kills in raw_rows.items():
            parsed_row = _parsed_kill_from_values(name, kills)
            if parsed_row is not None:
                parsed.append(parsed_row)
        return parsed

    if not isinstance(raw_rows, list):
        return []

    for row in raw_rows:
        parsed_row = _parsed_kill_from_json_row(row)
        if parsed_row is not None:
            parsed.append(parsed_row)
    return parsed


def _parse_json_looted_items(text: str) -> list[ParsedLootItem] | None:
    payload = _load_json(text)
    if not isinstance(payload, dict):
        return None

    raw_rows = _case_insensitive_get(payload, "Looted Items")
    if raw_rows is None:
        return []

    parsed: list[ParsedLootItem] = []
    if isinstance(raw_rows, dict):
        for name, amount in raw_rows.items():
            parsed_row = _parsed_loot_item_from_values(name, amount)
            if parsed_row is not None:
                parsed.append(parsed_row)
        return parsed

    if not isinstance(raw_rows, list):
        return []

    for row in raw_rows:
        parsed_row = _parsed_loot_item_from_json_row(row)
        if parsed_row is not None:
            parsed.append(parsed_row)
    return parsed


def _parsed_kill_from_json_row(row: Any) -> ParsedKill | None:
    if isinstance(row, str):
        match = re.match(r"^\s*([\d.,]+)x\s+(.+?)\s*$", row, re.IGNORECASE)
        if match:
            raw_count, raw_name = match.groups()
            return _parsed_kill_from_values(raw_name, raw_count)
        return None

    if not isinstance(row, dict):
        return None

    name = (
        _case_insensitive_get(row, "name")
        or _case_insensitive_get(row, "creature")
        or _case_insensitive_get(row, "monster")
    )
    kills = (
        _case_insensitive_get(row, "kills")
        or _case_insensitive_get(row, "count")
        or _case_insensitive_get(row, "amount")
    )
    return _parsed_kill_from_values(name, kills)


def _parsed_loot_item_from_json_row(row: Any) -> ParsedLootItem | None:
    if isinstance(row, str):
        match = re.match(r"^\s*([\d.,]+)x\s+(.+?)\s*$", row, re.IGNORECASE)
        if match:
            raw_count, raw_name = match.groups()
            return _parsed_loot_item_from_values(raw_name, raw_count)
        return None

    if not isinstance(row, dict):
        return None

    name = (
        _case_insensitive_get(row, "name")
        or _case_insensitive_get(row, "item")
        or _case_insensitive_get(row, "loot")
    )
    amount = (
        _case_insensitive_get(row, "amount")
        or _case_insensitive_get(row, "count")
        or _case_insensitive_get(row, "quantity")
        or _case_insensitive_get(row, "total")
    )
    return _parsed_loot_item_from_values(name, amount)


def _parsed_kill_from_values(name: Any, kills: Any) -> ParsedKill | None:
    if not isinstance(name, str):
        return None
    count = _parse_int(kills)
    if count is None:
        return None
    return ParsedKill(name=name.strip(), kills=count)


def _parsed_loot_item_from_values(name: Any, amount: Any) -> ParsedLootItem | None:
    if not isinstance(name, str):
        return None
    count = _parse_int(amount)
    if count is None:
        return None
    return ParsedLootItem(name=name.strip(), amount=count)


def _parse_json_hunt_metadata(text: str) -> dict | None:
    payload = _load_json(text)
    if not isinstance(payload, dict):
        return None

    session_start = _case_insensitive_get(payload, "Session start")
    session_end = _case_insensitive_get(payload, "Session end")
    session_data = None
    if session_start or session_end:
        session_data = f"From {session_start or '-'} to {session_end or '-'}"

    return {
        "session_data": session_data,
        "session": _case_insensitive_get(payload, "Session length"),
        "raw_xp_gain": _parse_int(_case_insensitive_get(payload, "Raw XP Gain")),
        "xp_gain": _parse_int(_case_insensitive_get(payload, "XP Gain")),
        "loot": _parse_int(_case_insensitive_get(payload, "Loot")),
        "supplies": _parse_int(_case_insensitive_get(payload, "Supplies")),
        "balance": _parse_int(_case_insensitive_get(payload, "Balance")),
    }


def _parse_text_hunt_metadata(text: str) -> dict:
    metadata: dict[str, str | int | None] = {
        "session_data": None,
        "session": None,
        "raw_xp_gain": None,
        "xp_gain": None,
        "loot": None,
        "supplies": None,
        "balance": None,
    }
    labels = {
        "session data": "session_data",
        "session": "session",
        "raw xp gain": "raw_xp_gain",
        "xp gain": "xp_gain",
        "loot": "loot",
        "supplies": "supplies",
        "balance": "balance",
    }

    for line in html.unescape(text).splitlines():
        stripped = line.strip()
        if stripped.lower() == "killed monsters:":
            break
        if ":" not in stripped:
            continue
        raw_label, raw_value = stripped.split(":", 1)
        key = labels.get(raw_label.strip().lower())
        if key is None:
            continue
        value = raw_value.strip()
        if key in {"raw_xp_gain", "xp_gain", "loot", "supplies", "balance"}:
            metadata[key] = _parse_int(value)
        else:
            metadata[key] = value

    return metadata


def _parse_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return None
    normalized = value.replace(",", "").replace(".", "").strip()
    return int(normalized) if normalized.lstrip("-").isdigit() and normalized.count("-") <= 1 and ("-" not in normalized or normalized.startswith("-")) else None


def _parse_duration_value(value: Any) -> int | None:
    if not isinstance(value, str):
        return None

    normalized = value.strip().lower().removesuffix("h").strip()
    match = re.match(r"^(\d{1,3}):(\d{2})(?::(\d{2}))?$", normalized)
    if not match:
        return None

    hours = int(match.group(1))
    minutes = int(match.group(2))
    seconds = int(match.group(3) or 0)
    return (hours * 3600) + (minutes * 60) + seconds


def _parse_session_data_duration(value: str) -> int | None:
    parsed = _parse_session_data_range(value)
    if parsed is None:
        return None

    start, end = parsed
    seconds = int((end - start).total_seconds())
    return seconds if seconds > 0 else None


def _parse_session_data_range(value: str) -> tuple[datetime, datetime] | None:
    match = re.search(
        r"from\s+(.+?)\s+to\s+(.+?)\s*$",
        value.strip(),
        flags=re.IGNORECASE,
    )
    if not match:
        return None

    start = _parse_session_datetime(match.group(1))
    end = _parse_session_datetime(match.group(2))
    if start is None or end is None:
        return None
    if end <= start:
        return None
    return start, end


def _parse_session_datetime(value: str) -> datetime | None:
    normalized = value.strip()
    for fmt in ("%Y-%m-%d, %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(normalized, fmt)
        except ValueError:
            continue
    return None


def _case_insensitive_get(payload: dict, key: str) -> Any:
    target = key.lower()
    for raw_key, value in payload.items():
        if str(raw_key).lower() == target:
            return value
    return None
