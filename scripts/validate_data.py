#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data Integrity & Single-Source-of-Truth Validator for game-feel-ui.
Verifies:
  1. All configured domain and stack CSV files exist and parse cleanly.
  2. All search_cols and output_cols exist in each CSV header.
  3. Primary key ('No' and ID column) uniqueness.
  4. Cross-references:
     - Every 'Recommended Mechanics' ID in app-profiles.csv resolves in mechanics.csv.
     - Every 'Mechanic Ref' in stacks/*.csv resolves in mechanics.csv.
     - Every Mechanic row defines a non-empty 'Reduced Motion Fallback'.
     - Every ID in reasoning_contract.RULE_ACTIONS resolves in mechanics/components/audio CSVs.
  5. data/catalog-summary.json counts match actual CSV row counts and stack count.
  6. SKILL.md and .claude-plugin/plugin.json do not drift from actual mechanic counts.

Exits 0 on success, 1 on any contract violation.
"""

import csv
import json
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from core import CSV_CONFIG, DATA_DIR, STACK_COLS, STACK_CONFIG
from reasoning_contract import RULE_ACTIONS

REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_csv(filepath: Path):
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


def validate_all() -> list:
    problems = []
    domain_rows = {}

    for domain, cfg in CSV_CONFIG.items():
        fpath = DATA_DIR / cfg["file"]
        if not fpath.exists():
            problems.append(f"[domain:{domain}] missing file {fpath}")
            continue
        headers, rows = _read_csv(fpath)
        domain_rows[domain] = rows
        if not rows:
            problems.append(f"[domain:{domain}] {fpath.name} has 0 data rows")
        hset = set(headers)
        for col in set(cfg["search_cols"]) | set(cfg["output_cols"]):
            if col not in hset:
                problems.append(f"[domain:{domain}] missing column '{col}' in {fpath.name}")

        seen_no = set()
        for i, r in enumerate(rows, 2):
            no_val = r.get("No", "")
            if no_val in seen_no:
                problems.append(f"[domain:{domain}] duplicate No '{no_val}' at line {i}")
            seen_no.add(no_val)

    # Check primary ID uniqueness across all domains
    id_columns = {
        "mechanics": "Mechanic ID",
        "components": "Component ID",
        "audio": "Sound ID",
        "physics": "Curve ID",
        "profiles": "Profile ID",
        "anti-patterns": "Anti-Pattern ID",
    }
    for dom, id_col in id_columns.items():
        seen_ids = set()
        for r in domain_rows.get(dom, []):
            val = r.get(id_col, "").strip()
            if not val:
                problems.append(f"[{dom}] row with empty {id_col}")
            elif val in seen_ids:
                problems.append(f"[{dom}] duplicate {id_col} '{val}'")
            seen_ids.add(val)

    mechanic_ids = {r.get("Mechanic ID", "").strip() for r in domain_rows.get("mechanics", [])}
    component_ids = {r.get("Component ID", "").strip() for r in domain_rows.get("components", [])}
    audio_ids = {r.get("Sound ID", "").strip() for r in domain_rows.get("audio", [])}

    # Check Reduced Motion Fallbacks
    for r in domain_rows.get("mechanics", []):
        mid = r.get("Mechanic ID", "").strip()
        if not r.get("Reduced Motion Fallback", "").strip():
            problems.append(f"[mechanics:{mid}] missing Reduced Motion Fallback")

    # Check Profile cross-references to Mechanic IDs
    for r in domain_rows.get("profiles", []):
        pid = r.get("Profile ID", "")
        rec = r.get("Recommended Mechanics", "")
        for mid in [m.strip() for m in rec.split("+") if m.strip()]:
            if mid not in mechanic_ids:
                problems.append(f"[profiles:{pid}] unresolved Mechanic ID '{mid}' in Recommended Mechanics")

    # Check Stack files and cross-references
    for stack, cfg in STACK_CONFIG.items():
        fpath = DATA_DIR / cfg["file"]
        if not fpath.exists():
            problems.append(f"[stack:{stack}] missing file {fpath}")
            continue
        headers, rows = _read_csv(fpath)
        if not rows:
            problems.append(f"[stack:{stack}] {fpath.name} has 0 rows")
        hset = set(headers)
        for col in set(STACK_COLS["search_cols"]) | set(STACK_COLS["output_cols"]):
            if col not in hset:
                problems.append(f"[stack:{stack}] missing column '{col}' in {fpath.name}")
        for r in rows:
            mref = r.get("Mechanic Ref", "").strip()
            if mref and mref not in mechanic_ids:
                problems.append(f"[stack:{stack}] unresolved Mechanic Ref '{mref}'")

    # Check reasoning_contract.py cross-references
    for cond, act in RULE_ACTIONS.items():
        for mid in act.get("mechanics", []):
            if mid not in mechanic_ids:
                problems.append(f"[reasoning_contract:{cond}] unresolved mechanic '{mid}'")
        for cid in act.get("components", []):
            if cid not in component_ids:
                problems.append(f"[reasoning_contract:{cond}] unresolved component '{cid}'")
        for aid in act.get("audio", []):
            if aid not in audio_ids:
                problems.append(f"[reasoning_contract:{cond}] unresolved audio '{aid}'")

    # Check data/catalog-summary.json counts
    expected_counts = {
        "mechanics": len(domain_rows.get("mechanics", [])),
        "components": len(domain_rows.get("components", [])),
        "audioHaptics": len(domain_rows.get("audio", [])),
        "physicsCurves": len(domain_rows.get("physics", [])),
        "appProfiles": len(domain_rows.get("profiles", [])),
        "antiPatterns": len(domain_rows.get("anti-patterns", [])),
        "stacks": len(STACK_CONFIG),
    }
    summary_path = DATA_DIR / "catalog-summary.json"
    if not summary_path.exists():
        problems.append("[catalog-summary.json] missing file")
    else:
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            counts = summary.get("counts", {})
            for key, expected in expected_counts.items():
                actual = counts.get(key)
                if actual != expected:
                    problems.append(
                        f"[catalog-summary.json] count mismatch for '{key}': got {actual}, expected {expected}"
                    )
        except Exception as exc:
            problems.append(f"[catalog-summary.json] invalid JSON: {exc}")

    # Check SKILL.md and .claude-plugin/plugin.json for stale mechanic/component counts
    mech_count = expected_counts["mechanics"]
    comp_count = expected_counts["components"]
    for rel in ("SKILL.md", ".claude-plugin/plugin.json"):
        doc_path = REPO_ROOT / rel
        if not doc_path.exists():
            continue
        text = doc_path.read_text(encoding="utf-8")
        for m in re.finditer(r"\b(\d+)\s+mechanics\b", text, re.IGNORECASE):
            val = int(m.group(1))
            if val != mech_count:
                problems.append(f"[{rel}] stale mechanic count '{val} mechanics' (actual: {mech_count})")
        for m in re.finditer(r"\b(\d+)\s+component\s+recipes\b", text, re.IGNORECASE):
            val = int(m.group(1))
            if val != comp_count:
                problems.append(f"[{rel}] stale component count '{val} component recipes' (actual: {comp_count})")

    return problems


if __name__ == "__main__":
    issues = validate_all()
    if issues:
        for item in issues:
            print(f"ERROR: {item}", file=sys.stderr)
        sys.exit(1)
    print("OK: All game-feel-ui datasets, contracts, and catalog counts passed validation.")
    sys.exit(0)
