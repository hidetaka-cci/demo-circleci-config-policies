#!/usr/bin/env python3
"""
Exit 0 if a `circleci policy diff` (dry-run) JSON payload means no push is needed.
Exit 1 if a push may still be required.

The Policy API response shape is not fully documented; this uses conservative heuristics.
Adjust if your org returns a different empty-diff shape.
"""
from __future__ import annotations

import json
import sys


def _is_empty(val: object) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        return len(val.strip()) == 0
    if isinstance(val, (list, tuple, set)):
        return len(val) == 0
    if isinstance(val, dict):
        return len(val) == 0
    return False


def is_noop_diff(obj: object) -> bool:
    """Return True when dry-run JSON indicates no bundle changes."""
    if obj is None:
        return True
    if isinstance(obj, list):
        return len(obj) == 0
    if not isinstance(obj, dict):
        return False
    if len(obj) == 0:
        return True

    # Common CRUD-style diff payloads
    for key in ("created", "updated", "deleted", "added", "removed", "changes"):
        if key in obj:
            v = obj[key]
            if isinstance(v, list) and len(v) > 0:
                return False
            if isinstance(v, dict) and len(v) > 0:
                return False

    if "policies" in obj and _is_empty(obj.get("policies")):
        return True

    # If only metadata-like keys remain with empty values, treat as noop
    if all(_is_empty(v) for v in obj.values()):
        return True

    return False


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path:
        with open(path, encoding="utf-8") as f:
            raw = f.read().strip()
    else:
        raw = sys.stdin.read().strip()

    if not raw:
        sys.exit(0)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("policy_bundle_noop: invalid JSON from policy diff", file=sys.stderr)
        sys.exit(1)

    sys.exit(0 if is_noop_diff(data) else 1)


if __name__ == "__main__":
    main()
