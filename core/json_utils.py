"""Strict JSON parsing helpers for user-entered project data."""

import json


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_nonstandard_constant(value):
    raise ValueError(f"Non-standard JSON numeric constant is not allowed: {value}")


def loads_strict_json(raw_text, field_name="JSON input"):
    """Parse JSON while rejecting duplicate keys, NaN, and Infinity tokens."""
    if not isinstance(raw_text, str):
        raise ValueError(f"{field_name} must be text")
    try:
        return json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"{field_name} must contain valid JSON") from exc
