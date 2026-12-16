#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Game Feel Blueprint Generator — Aggregates product profiles, mechanics,
components, physics curves, audio recipes, and deterministic context constraints
into a calibrated Game Feel Blueprint.
Supports --juice (1-10), --forgiveness (1-10), --audio (0-10), and --persist.
"""

import re
from datetime import datetime
from pathlib import Path
from core import DATA_DIR, search, _load_csv
from reasoning_contract import evaluate_context_rules

DIAL_TIERS = {
    "juice": [
        (1, 3, {
            "label": "Subliminal & Crisp (Precision First)",
            "max_high_ms": "120ms",
            "max_med_ms": "200ms",
            "press_scale": "0.975",
            "hitstop_ms": "0ms",
            "curve_id": "snappy-decelerate",
        }),
        (4, 7, {
            "label": "Kinetic & Tactile (Balanced Spring Feel)",
            "max_high_ms": "150ms",
            "max_med_ms": "260ms",
            "press_scale": "0.965",
            "hitstop_ms": "65ms",
            "curve_id": "spring-subtle-overshoot",
        }),
        (8, 10, {
            "label": "Expressive & Celebratory (High-Reward)",
            "max_high_ms": "170ms",
            "max_med_ms": "320ms",
            "press_scale": "0.95",
            "hitstop_ms": "85ms",
            "curve_id": "spring-juicy-bounce",
        }),
    ],
    "forgiveness": [
        (1, 3, {"label": "Standard Hitboxes & 100ms Grace", "coyote_ms": "100ms", "hitbox_px": "4px"}),
        (4, 7, {"label": "Generous Coyote Time (150ms) & +8px Hitboxes", "coyote_ms": "150ms", "hitbox_px": "8px"}),
        (8, 10, {"label": "Maximum Assist (180ms Grace, +12px Hitbox, 5s Undo)", "coyote_ms": "180ms", "hitbox_px": "12px"}),
    ],
    "audio": [
        (0, 0, {
            "label": "Muted (Zero Audio & Haptics)",
            "policy": "Silent visual-only; no Web Audio synthesis or vibration",
            "max_gain": "0",
        }),
        (1, 3, {
            "label": "Silent Desktop + Mobile Haptics",
            "policy": "Haptics only (navigator.vibrate(4)); zero desktop audio",
            "max_gain": "0",
        }),
        (4, 7, {
            "label": "Subtle Hardware Ticks (Opt-in, <=0.035 Gain)",
            "policy": "10ms triangle switch clicks + combo pitch ramp on streaks",
            "max_gain": "0.035",
        }),
        (8, 10, {
            "label": "Full Procedural Synth Suite (<=0.06 Gain)",
            "policy": "Switch clicks, bubble pops, combo semitone ramps, drop thuds & Hero triad chimes",
            "max_gain": "0.06",
        }),
    ],
}


def _resolve_dial(name: str, value) -> dict:
    if value is None:
        return None
    min_val = 0 if name == "audio" else 1
    val = max(min_val, min(10, int(value)))
    for lo, hi, info in DIAL_TIERS[name]:
        if lo <= val <= hi:
            return {**info, "value": val}
    return None


def generate_blueprint(
    query: str,
    project_name: str = None,
    output_format: str = "ascii",
    persist: bool = False,
    component: str = None,
    output_dir: str = None,
    juice: int = None,
    forgiveness: int = None,
    audio: int = None,
    force: bool = False,
) -> dict:
    profiles = _load_csv(DATA_DIR / "app-profiles.csv")
    mechanics_all = _load_csv(DATA_DIR / "mechanics.csv")
    mechanics_by_id = {m.get("Mechanic ID"): m for m in mechanics_all}
    components_all = _load_csv(DATA_DIR / "components.csv")
    components_by_id = {c.get("Component ID"): c for c in components_all}
    audio_all = _load_csv(DATA_DIR / "audio-haptics.csv")
    audio_by_id = {a.get("Sound ID"): a for a in audio_all}
    curves_all = _load_csv(DATA_DIR / "physics-curves.csv")
    curves_by_id = {c.get("Curve ID"): c for c in curves_all}

    # 1. Match best App Profile
    prof_res = search(query, "profiles", max_results=1)
    matched_profile = prof_res["results"][0] if prof_res.get("results") else (profiles[0] if profiles else {})

    default_juice = 5
    budget_str = matched_profile.get("Recommended Juice Budget", "5/10")
    m_num = re.search(r"(\d+)\s*/\s*10", budget_str)
    if m_num:
        default_juice = int(m_num.group(1))

    juice_info = _resolve_dial("juice", juice if juice is not None else default_juice)
    forgive_info = _resolve_dial("forgiveness", forgiveness if forgiveness is not None else 6)
    audio_info = _resolve_dial("audio", audio if audio is not None else (7 if default_juice >= 7 else 4))

    # 2. Evaluate context rules + resolve mechanics, components, and audio
    context_rules = evaluate_context_rules(query)

    rec_mech_ids = (
        context_rules["priority_mechanics"]
        + [
            mid.strip()
            for mid in matched_profile.get("Recommended Mechanics", "").split("+")
            if mid.strip()
        ]
    )
    mech_search = search(query, "mechanics", max_results=4).get("results", [])
    selected_mechanics = []
    seen_mech_ids = set()
    for mid in rec_mech_ids:
        if mid in mechanics_by_id and mid not in seen_mech_ids and len(selected_mechanics) < 6:
            selected_mechanics.append(mechanics_by_id[mid])
            seen_mech_ids.add(mid)
    for m in mech_search:
        mid = m.get("Mechanic ID")
        if mid and mid not in seen_mech_ids and len(selected_mechanics) < 6:
            selected_mechanics.append(m)
            seen_mech_ids.add(mid)

    # Merge priority components from reasoning contract ahead of BM25 results
    comp_search = search(query, "components", max_results=3).get("results", [])
    selected_components = []
    seen_comp_ids = set()
    for cid in context_rules["priority_components"]:
        if cid in components_by_id and cid not in seen_comp_ids and len(selected_components) < 4:
            selected_components.append(components_by_id[cid])
            seen_comp_ids.add(cid)
    for c in comp_search:
        cid = c.get("Component ID")
        if cid and cid not in seen_comp_ids and len(selected_components) < 4:
            selected_components.append(c)
            seen_comp_ids.add(cid)

    # Merge priority audio when audio dial > 0
    selected_audio = []
    if audio_info["value"] > 0:
        audio_search = search(query, "audio", max_results=2).get("results", [])
        seen_audio_ids = set()
        for aid in context_rules["priority_audio"]:
            if aid in audio_by_id and aid not in seen_audio_ids and len(selected_audio) < 3:
                selected_audio.append(audio_by_id[aid])
                seen_audio_ids.add(aid)
        for a in audio_search:
            aid = a.get("Sound ID")
            if aid and aid not in seen_audio_ids and len(selected_audio) < 3:
                selected_audio.append(a)
                seen_audio_ids.add(aid)

    primary_curve = curves_by_id.get(juice_info["curve_id"], curves_all[0] if curves_all else {})
    exit_curve = curves_by_id.get("crisp-exit-accelerate", {})

    blueprint = {
        "project_name": project_name or query.upper(),
        "query": query,
        "profile": matched_profile,
        "dials": {
            "juice": juice_info,
            "forgiveness": forgive_info,
            "audio": audio_info,
        },
        "mechanics": selected_mechanics,
        "components": selected_components,
        "audio_recipes": selected_audio,
        "activated_rules": context_rules,
        "curves": {
            "primary": primary_curve,
            "exit": exit_curve,
        },
        "tokens": {
            "--gf-press-scale": juice_info["press_scale"],
            "--gf-press-duration": "55ms",
            "--gf-release-duration": juice_info["max_high_ms"],
            "--gf-ease-spring": primary_curve.get("CSS Easing / linear()", "cubic-bezier(0.22, 1, 0.36, 1)"),
            "--gf-ease-exit": exit_curve.get("CSS Easing / linear()", "cubic-bezier(0.4, 0, 1, 1)"),
            "--gf-exit-duration": "130ms",
            "--gf-coyote-grace-ms": forgive_info["coyote_ms"],
            "--gf-hitbox-expand": f"-{forgive_info['hitbox_px']}",
            "--gf-hitstop-ms": juice_info["hitstop_ms"],
            "--gf-audio-max-gain": audio_info["max_gain"],
        },
    }

    text = format_markdown_blueprint(blueprint) if output_format == "markdown" else format_ascii_blueprint(blueprint)

    persistence_info = None
    if persist:
        persistence_info = _persist_blueprint(blueprint, output_dir, component, force)

    return {
        "blueprint": blueprint,
        "text": text,
        "persistence": persistence_info,
    }


def format_ascii_blueprint(bp: dict) -> str:
    prof = bp["profile"]
    dials = bp["dials"]
    constraints = bp.get("activated_rules", {}).get("constraints", [])

    lines = [
        f"GAME FEEL UI BLUEPRINT — {bp['project_name']}",
        "-" * 72,
        f"Archetype:   {prof.get('Product Archetype', 'General Application')}",
        f"Juice:       {dials['juice']['value']}/10 — {dials['juice']['label']}",
        f"Forgiveness: {dials['forgiveness']['value']}/10 — {dials['forgiveness']['label']}",
        f"Audio/SFX:   {dials['audio']['value']}/10 — {dials['audio']['label']}",
        "",
        "FREQUENCY x INTENSITY BUDGET",
        f"  1. High-Freq (Subliminal): {prof.get('High-Freq Tier Strategy', '')}",
        f"  2. Med-Freq (Kinetic):     {prof.get('Medium-Freq Tier Strategy', '')}",
        f"  3. Low-Freq (Hero):        {prof.get('Hero Moment Strategy', '')}",
        "",
        "CSS DESIGN TOKENS",
    ]
    for k, v in bp["tokens"].items():
        lines.append(f"  {k}: {v};")

    if constraints:
        lines.append("")
        lines.append("CONTEXT CONSTRAINTS")
        for c in constraints:
            lines.append(f"  - {c}")

    lines.append("")
    lines.append("CORE MECHANICS")
    for i, m in enumerate(bp["mechanics"][:6], 1):
        lines.append(f"  {i}. [{m.get('Mechanic ID')}] {m.get('Mechanic Name')} ({m.get('Frequency Tier')})")
        lines.append(f"     Spec: {m.get('Timing / Physics Spec', '')}")

    if bp["components"]:
        lines.append("")
        lines.append("COMPONENT CHOREOGRAPHY")
        for c in bp["components"][:3]:
            lines.append(f"  * {c.get('Component Name')} ({c.get('Component ID')})")
            lines.append(f"    Wind-up:     {c.get('Anticipation (Wind-up)')}")
            lines.append(f"    Impact:      {c.get('Impact (Activation)')}")
            lines.append(f"    Settle:      {c.get('Follow-Through (Settle)')}")
            lines.append(f"    Forgiveness: {c.get('Forgiveness (Invisible Feel)')}")

    if bp["audio_recipes"]:
        lines.append("")
        lines.append("AUDIO & HAPTIC RECIPES")
        for a in bp["audio_recipes"]:
            lines.append(f"  * [{a.get('Sound ID')}] {a.get('Sound Name')} ({a.get('Duration')}, max gain {a.get('Max Gain')})")

    lines.append("")
    lines.append("ANTI-PATTERNS TO AVOID")
    lines.append(f"  - {prof.get('Avoid (Anti-Patterns)', 'Avoid slot-machine fatigue and blocking animations.')}")
    return "\n".join(lines)


def format_markdown_blueprint(bp: dict) -> str:
    prof = bp["profile"]
    dials = bp["dials"]
    constraints = bp.get("activated_rules", {}).get("constraints", [])

    out = [
        f"# Game Feel UI Blueprint — {bp['project_name']}",
        "",
        f"- **Product Archetype:** {prof.get('Product Archetype', 'General Application')}",
        f"- **Juice Dial:** `{dials['juice']['value']}/10` — {dials['juice']['label']}",
        f"- **Forgiveness Dial:** `{dials['forgiveness']['value']}/10` — {dials['forgiveness']['label']}",
        f"- **Audio & Haptics Dial:** `{dials['audio']['value']}/10` — {dials['audio']['label']}",
        "",
        "## 1. Frequency x Intensity Budget",
        f"- **High-Frequency (Subliminal, 50+ uses/session):** {prof.get('High-Freq Tier Strategy', '')}",
        f"- **Medium-Frequency (Kinetic, 5–30 uses/session):** {prof.get('Medium-Freq Tier Strategy', '')}",
        f"- **Low-Frequency (Hero Moments, 1–3 uses/session):** {prof.get('Hero Moment Strategy', '')}",
        "",
        "## 2. Global Game Feel CSS Tokens",
        "```css",
        ":root {",
    ]
    for k, v in bp["tokens"].items():
        out.append(f"  {k}: {v};")
    out.extend([
        "}",
        "@media (prefers-reduced-motion: reduce) {",
        "  :root {",
        "    --gf-press-scale: 1;",
        "    --gf-release-duration: 0ms;",
        "    --gf-hitstop-ms: 0ms;",
        "  }",
        "}",
        "```",
        "",
    ])

    if constraints:
        out.append("## 3. Context Constraints")
        for c in constraints:
            out.append(f"- {c}")
        out.append("")

    out.append("## 4. Recommended Mechanics")
    for m in bp["mechanics"]:
        out.extend([
            f"### `{m.get('Mechanic ID')}` — {m.get('Mechanic Name')} ({m.get('Frequency Tier')})",
            f"- **Game Dev Origin:** {m.get('Game Dev Origin')}",
            f"- **UI Equivalent:** {m.get('UI Equivalent')}",
            f"- **Timing / Physics Spec:** {m.get('Timing / Physics Spec')}",
            f"- **Reduced Motion Fallback:** {m.get('Reduced Motion Fallback')}",
            "```css",
            m.get("CSS / JS Snippet", ""),
            "```",
            "",
        ])

    if bp["components"]:
        out.append("## 5. Component Choreography Recipes")
        for c in bp["components"]:
            out.extend([
                f"### {c.get('Component Name')} (`{c.get('Component ID')}`)",
                f"- **Anticipation (Wind-up):** {c.get('Anticipation (Wind-up)')}",
                f"- **Impact (Activation):** {c.get('Impact (Activation)')}",
                f"- **Follow-Through (Settle):** {c.get('Follow-Through (Settle)')}",
                f"- **Forgiveness (Invisible Feel):** {c.get('Forgiveness (Invisible Feel)')}",
                f"- **Audio & Haptics:** {c.get('Audio & Haptic Pairing')}",
                f"- **Code Recipe:** `{c.get('Code Recipe')}`",
                "",
            ])

    if bp["audio_recipes"]:
        out.append("## 6. Audio & Haptic Recipes")
        for a in bp["audio_recipes"]:
            out.extend([
                f"### `{a.get('Sound ID')}` — {a.get('Sound Name')}",
                f"- **Synthesis:** {a.get('Waveform / Synthesis')} | **Duration:** {a.get('Duration')} | **Max Gain:** {a.get('Max Gain')}",
                f"- **Haptic Pattern (ms):** `{a.get('Haptic Pattern (ms)')}`",
                f"- **Guardrails:** {a.get('Guardrails')}",
                "",
            ])

    out.extend([
        "## 7. Anti-Patterns to Avoid",
        f"- {prof.get('Avoid (Anti-Patterns)', '')}",
    ])
    return "\n".join(out)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "project").lower()).strip("-")
    return slug or "project"


def _persist_blueprint(bp: dict, output_dir: str, component: str, force: bool) -> dict:
    base_dir = Path(output_dir).resolve() if output_dir else Path.cwd()
    slug = _slugify(bp["project_name"])
    gf_dir = base_dir / "game-feel" / slug
    comp_dir = gf_dir / "components"
    master_file = gf_dir / "MASTER.md"

    created = []
    if master_file.exists() and not force and not component:
        return {
            "status": "skipped_exists",
            "design_system_dir": str(gf_dir),
            "message": f"MASTER.md already exists at {master_file}. Pass --force to overwrite.",
            "created_files": [],
        }

    gf_dir.mkdir(parents=True, exist_ok=True)
    comp_dir.mkdir(parents=True, exist_ok=True)

    if not master_file.exists() or force:
        master_file.write_text(format_markdown_blueprint(bp), encoding="utf-8")
        created.append(str(master_file))

    if component:
        comp_slug = _slugify(component)
        comp_file = comp_dir / f"{comp_slug}.md"
        if not comp_file.exists() or force:
            comp_search = search(component, "components", max_results=2).get("results", [])
            lines = [
                f"# Component Game Feel Override — {component}",
                f"Generated: {datetime.now().strftime('%Y-%m-%d')}",
                "",
            ]
            for c in comp_search:
                lines.extend([
                    f"## {c.get('Component Name')} (`{c.get('Component ID')}`)",
                    f"- **Frequency Tier:** {c.get('Frequency Tier')}",
                    f"- **Anticipation:** {c.get('Anticipation (Wind-up)')}",
                    f"- **Impact:** {c.get('Impact (Activation)')}",
                    f"- **Follow-Through:** {c.get('Follow-Through (Settle)')}",
                    f"- **Forgiveness:** {c.get('Forgiveness (Invisible Feel)')}",
                    f"- **Audio & Haptics:** {c.get('Audio & Haptic Pairing')}",
                    f"- **Code Recipe:** `{c.get('Code Recipe')}`",
                    f"- **Avoid:** {c.get('Avoid')}",
                    "",
                ])
            comp_file.write_text("\n".join(lines), encoding="utf-8")
            created.append(str(comp_file))

    return {
        "status": "success",
        "design_system_dir": str(gf_dir),
        "created_files": created,
    }
