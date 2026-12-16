#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Game Feel UI Codebase Auditor & Opportunity Scanner.
Scans frontend UI files (React, Next.js, Vue, Svelte, Tailwind, CSS, Flutter, RN)
to detect flat interactions and motion anti-patterns, compute a calibrated
readiness score (0-100), and emit file:line opportunities mapped to mechanics.
"""

import json
import os
import re
from pathlib import Path

IGNORE_DIRS = {
    "node_modules", ".git", ".next", "dist", "build", "out", ".nuxt",
    ".svelte-kit", "coverage", "__pycache__", ".venv", "venv", "vendor",
    ".turbo", ".cache", "game-feel",
}

UI_EXTENSIONS = {".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss", ".dart"}
MAX_FILE_BYTES = 512 * 1024
MAX_AVG_LINE_LEN = 2000

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
SEVERITY_PENALTY = {"CRITICAL": 5, "HIGH": 3, "MEDIUM": 2, "LOW": 1}

# Regex detectors (bounded quantifiers to prevent quadratic backtracking)
RE_BUTTON = re.compile(r"<(button|Button|motion\.button|Pressable)\b([^>]{0,800})", re.DOTALL)
RE_ACTIVE_PRESS = re.compile(r"active:scale|whileTap|:active\b|onPressIn|--gf-press-scale")
RE_GLOBAL_BUTTON_ACTIVE = re.compile(r"(?:^|[\s,}])button[^{;\n]{0,40}:active\b", re.MULTILINE)
RE_CSS_CLASS_ACTIVE = re.compile(r"\.([a-zA-Z0-9_-]+)[^{;\n,]{0,30}:active\b")
RE_ATTR_CLASS = re.compile(r"\bclass(?:Name)?=[\"']([^\"']+)[\"']")
RE_TRANSITION_ALL = re.compile(r"\btransition-all\b|transition:\s*all\b")
RE_LAYOUT_THRASH = re.compile(
    r"transition-\[[^\]]{0,160}\b(?:width|height|top|left|margin|padding)\b[^\]]{0,160}\]"
    r"|transition:\s*[^;\n]{0,120}\b(?:width|height|top|left|margin|padding)\b"
)
RE_WINDOW_CONFIRM = re.compile(r"\b(?:window\.)?confirm\s*\(")
RE_REDUCED_MOTION = re.compile(r"prefers-reduced-motion|motion-reduce:|useReducedMotion|reducedMotion")
RE_TABULAR_NUMS = re.compile(r"tabular-nums|font-variant-numeric:\s*tabular-nums")
RE_DYNAMIC_NUM = re.compile(
    r"\$\{[a-zA-Z0-9_.]{0,40}(?:count|total|price|score|balance|amount|percent|progress)[a-zA-Z0-9_.]{0,40}\}"
    r"|\{[a-zA-Z0-9_.]{0,40}(?:count|total|price|score|balance|amount|percent)[a-zA-Z0-9_.]{0,40}\}",
    re.IGNORECASE,
)
RE_HOVER_LEAVE_TRAP = re.compile(
    r"on(?:Mouse|Pointer)Leave=\{\s*\(\)\s*=>\s*set[A-Z][a-zA-Z0-9_]*\(\s*false\s*\)\s*\}"
)
RE_POINTER_STATE_THRASH = re.compile(
    r"on(?:Mouse|Pointer)Move=\{\s*\(?[a-zA-Z0-9_,\s]{0,40}\)?\s*=>\s*set[A-Z][a-zA-Z0-9_]*\("
)
RE_MODAL_DIALOG = re.compile(r"<(Dialog|Modal|Drawer|Sheet|Popover|DropdownMenu|Command)\b")
RE_CHECKBOX_TOGGLE = re.compile(r"type=[\"']checkbox[\"']|<(Checkbox|Switch|Toggle)\b")
RE_DRAGGABLE = re.compile(r"\bdraggable\b|useDraggable|useSortable|<Reorder\.|onDragStart|DragDropContext")
RE_DESTRUCTIVE_BTN = re.compile(
    r"variant=[\"']destructive[\"']|onClick=\{[^\}]{0,240}\b(?:delete|remove|destroy|revoke|cancel)\w*",
    re.IGNORECASE,
)
RE_COPY_CLIPBOARD = re.compile(r"navigator\.clipboard\.writeText|copyToClipboard")
RE_SPRING_CURVE = re.compile(
    r"cubic-bezier\(\s*0\.(?:16|22|34)|type:\s*['\"]spring['\"]|linear\(|back\.out|elastic\.out|SpringSimulation|withSpring"
)
RE_HITBOX_EXPAND = re.compile(r"after:-inset-|::after\s*\{[^\}]{0,200}inset:\s*-")
RE_OPTIMISTIC = re.compile(r"useOptimistic|optimistic")
RE_WEB_AUDIO = re.compile(r"AudioContext|webkitAudioContext|navigator\.vibrate|Haptics\.|HapticFeedback\.")


def detect_stack(root: Path) -> dict:
    stack = []
    libraries = []
    pkg_path = root / "package.json"
    if pkg_path.exists():
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8", errors="ignore"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "next" in deps:
                stack.append("nextjs")
            if "react-native" in deps:
                stack.append("react-native")
            elif "react" in deps:
                stack.append("react")
            if "vue" in deps:
                stack.append("vue")
            if "svelte" in deps:
                stack.append("svelte")
            if "tailwindcss" in deps:
                stack.append("html-tailwind")
            if "framer-motion" in deps or "motion" in deps:
                stack.append("framer-motion")
                libraries.append("framer-motion")
            if "gsap" in deps or "@gsap/react" in deps:
                stack.append("gsap")
                libraries.append("gsap")
            if any(k.startswith("@radix-ui/") for k in deps):
                stack.append("shadcn")
                libraries.append("radix/shadcn")
            if "@dnd-kit/core" in deps or "react-beautiful-dnd" in deps or "@hello-pangea/dnd" in deps:
                libraries.append("dnd-kit/sortable")
            if "sonner" in deps:
                libraries.append("sonner")
        except Exception:
            pass

    if (root / "pubspec.yaml").exists():
        stack.append("flutter")

    if not stack:
        stack.append("css-waapi")

    return {"detected_stacks": stack, "detected_libraries": libraries}


def _line_number(content: str, match_pos: int) -> int:
    return content.count("\n", 0, match_pos) + 1


def _should_skip_file(filepath: Path) -> bool:
    name_low = filepath.name.lower()
    if name_low.endswith(".min.css") or name_low.endswith(".min.js"):
        return True
    try:
        if filepath.stat().st_size > MAX_FILE_BYTES:
            return True
    except OSError:
        return True
    return False


def audit_codebase(target_path: str, max_opportunities: int = 15) -> dict:
    root = Path(target_path).resolve()
    if not root.exists():
        return {"error": f"Path does not exist: {target_path}"}

    stack_info = detect_stack(root if root.is_dir() else root.parent)
    files_to_scan = []
    files_skipped = 0

    if root.is_file():
        base_dir = root.parent
        if _should_skip_file(root):
            files_skipped += 1
        else:
            files_to_scan.append(root)
    else:
        base_dir = root
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix.lower() in UI_EXTENSIONS:
                    if _should_skip_file(p):
                        files_skipped += 1
                    else:
                        files_to_scan.append(p)

    stats = {
        "files_scanned": 0,
        "files_skipped": files_skipped,
        "total_buttons": 0,
        "tactile_buttons": 0,
        "spring_curves_used": 0,
        "reduced_motion_guards": 0,
        "tabular_nums_used": 0,
        "dynamic_numbers_found": 0,
        "optimistic_patterns": 0,
        "hitbox_expansions": 0,
        "sensory_audio_haptics": 0,
        "anti_patterns_found": 0,
    }

    opportunities = []
    anti_patterns = []
    hover_traps = 0
    confirm_dialogs = 0

    # Pre-read eligible files and collect project-wide CSS :active selectors
    loaded_files = []
    project_global_btn_active = False
    project_active_classes = set()

    for filepath in files_to_scan:
        try:
            content = filepath.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            stats["files_skipped"] += 1
            continue

        line_count = max(1, content.count("\n") + 1)
        if len(content) / line_count > MAX_AVG_LINE_LEN:
            stats["files_skipped"] += 1
            continue

        loaded_files.append((filepath, content))
        if filepath.suffix.lower() in {".css", ".scss", ".html", ".vue", ".svelte"}:
            if RE_GLOBAL_BUTTON_ACTIVE.search(content):
                project_global_btn_active = True
            for cm in RE_CSS_CLASS_ACTIVE.finditer(content):
                project_active_classes.add(cm.group(1))

    for filepath, content in loaded_files:
        stats["files_scanned"] += 1
        rel_path = str(filepath.relative_to(base_dir)).replace("\\", "/")

        if RE_SPRING_CURVE.search(content):
            stats["spring_curves_used"] += len(RE_SPRING_CURVE.findall(content))
        if RE_REDUCED_MOTION.search(content):
            stats["reduced_motion_guards"] += len(RE_REDUCED_MOTION.findall(content))
        if RE_TABULAR_NUMS.search(content):
            stats["tabular_nums_used"] += len(RE_TABULAR_NUMS.findall(content))
        if RE_OPTIMISTIC.search(content):
            stats["optimistic_patterns"] += 1
        if RE_HITBOX_EXPAND.search(content):
            stats["hitbox_expansions"] += 1
        if RE_WEB_AUDIO.search(content):
            stats["sensory_audio_haptics"] += 1

        # 1. Buttons: check tactile press per element or matched project CSS :active class
        for m in RE_BUTTON.finditer(content):
            stats["total_buttons"] += 1
            attrs = m.group(2)
            line_no = _line_number(content, m.start())
            cls_match = RE_ATTR_CLASS.search(attrs)
            btn_classes = set(cls_match.group(1).split()) if cls_match else set()
            has_css_active = project_global_btn_active or bool(btn_classes & project_active_classes)
            if RE_ACTIVE_PRESS.search(attrs) or has_css_active:
                stats["tactile_buttons"] += 1
            else:
                opportunities.append({
                    "priority": "HIGH",
                    "tier": "High-Frequency Subliminal",
                    "location": f"{rel_path}:{line_no}",
                    "element": f"<{m.group(1)}>",
                    "mechanic_id": "anticipation-press",
                    "mechanic_name": "Tactile Press Compression",
                    "observation": "Interactive button lacks :active / pointerdown scale compression.",
                    "suggestion": "Add 55ms inward compression (`active:scale-[0.97] active:translate-y-[1px] transition-transform duration-150 ease-[cubic-bezier(0.22,1,0.36,1)]` or `whileTap={{ scale: 0.965 }}`).",
                })

        # 2. Destructive actions
        for m in RE_DESTRUCTIVE_BTN.finditer(content):
            line_no = _line_number(content, m.start())
            opportunities.append({
                "priority": "HIGH",
                "tier": "Low-Frequency Hero / Forgiveness",
                "location": f"{rel_path}:{line_no}",
                "element": "Destructive Action",
                "mechanic_id": "charge-up-anticipation / coyote-time-undo-window",
                "mechanic_name": "Hold-to-Confirm Charge-Up OR 4.5s Deferred Undo",
                "observation": "Destructive action detected. Routine deletes work better with optimistic removal + 4.5s Undo toast; irreversible actions benefit from an 800ms hold-to-confirm charge bar.",
                "suggestion": "Use `coyote-time-undo-window` (routine) or `charge-up-anticipation` + 80ms `hitstop-micro-pause` (irreversible).",
            })

        # 3. Copy-to-Clipboard
        for m in RE_COPY_CLIPBOARD.finditer(content):
            line_no = _line_number(content, m.start())
            opportunities.append({
                "priority": "MEDIUM",
                "tier": "Medium-Frequency Kinetic",
                "location": f"{rel_path}:{line_no}",
                "element": "Copy Action",
                "mechanic_id": "icon-elastic-morph",
                "mechanic_name": "Stateful SVG Icon Elastic Morph",
                "observation": "Clipboard copy action detected.",
                "suggestion": "Morph the Copy icon into a Checkmark with spring overshoot (`scale(0.5) rotate(-25deg) -> scale(1) rotate(0deg)`, 220ms) at the cursor instead of spawning a distant toast.",
            })

        # 4. Checkboxes / Toggles
        for m in RE_CHECKBOX_TOGGLE.finditer(content):
            line_no = _line_number(content, m.start())
            opportunities.append({
                "priority": "MEDIUM",
                "tier": "Medium-Frequency Kinetic",
                "location": f"{rel_path}:{line_no}",
                "element": m.group(0)[:30],
                "mechanic_id": "squash-and-stretch-morph + strikethrough-sweep-decay",
                "mechanic_name": "Elastic Squash Pop & Strikethrough Sweep",
                "observation": "Checkbox or Toggle control found.",
                "suggestion": "Add 240ms elastic pop on check, left-to-right strikethrough sweep on completed labels, and optional `pitch-escalation-combo` audio on sequential checks.",
            })

        # 5. Draggable / Sortable items
        for m in RE_DRAGGABLE.finditer(content):
            line_no = _line_number(content, m.start())
            opportunities.append({
                "priority": "MEDIUM",
                "tier": "Medium-Frequency Kinetic",
                "location": f"{rel_path}:{line_no}",
                "element": "Draggable / Sortable Item",
                "mechanic_id": "drag-elevation-shadow + neighbor-knockback",
                "mechanic_name": "Physical Drag Lift, Velocity Tilt & Neighbor Knockback",
                "observation": "Drag-and-drop interaction detected.",
                "suggestion": "Lift dragged item to `scale(1.04)` with deeper shadow, tilt `±3deg` proportional to horizontal velocity, enforce a 5px drag threshold, and animate sibling slots via FLIP.",
            })

        # 6. Overlays / Modals / Popovers
        for m in RE_MODAL_DIALOG.finditer(content):
            line_no = _line_number(content, m.start())
            opportunities.append({
                "priority": "MEDIUM",
                "tier": "Medium-Frequency Kinetic",
                "location": f"{rel_path}:{line_no}",
                "element": f"<{m.group(1)}>",
                "mechanic_id": "asymmetric-enter-exit + follow-through-stagger",
                "mechanic_name": "Asymmetric Enter/Exit Velocity & Input Buffering",
                "observation": f"Overlay component `<{m.group(1)}>` detected.",
                "suggestion": "Make exit 40% faster than entrance (130ms ease-in vs 230ms spring out) with immediate `pointer-events: none` on close and Frame-0 input focus on open.",
            })

        # 7. Dynamic numbers without tabular-nums
        for m in RE_DYNAMIC_NUM.finditer(content):
            stats["dynamic_numbers_found"] += 1
            if not RE_TABULAR_NUMS.search(content):
                line_no = _line_number(content, m.start())
                opportunities.append({
                    "priority": "MEDIUM",
                    "tier": "Medium-Frequency Kinetic",
                    "location": f"{rel_path}:{line_no}",
                    "element": m.group(0),
                    "mechanic_id": "odometer-number-roll",
                    "mechanic_name": "Tabular Numeric Stability & Odometer Roll",
                    "observation": f"Dynamic number `{m.group(0)}` rendered without `tabular-nums`.",
                    "suggestion": "Add `tabular-nums` (`font-variant-numeric: tabular-nums`) to prevent horizontal jitter when digits change.",
                })

        # 8. Anti-Pattern: Zero Coyote Time hover leave trap
        for m in RE_HOVER_LEAVE_TRAP.finditer(content):
            hover_traps += 1
            stats["anti_patterns_found"] += 1
            line_no = _line_number(content, m.start())
            anti_patterns.append({
                "severity": "HIGH",
                "anti_pattern_id": "zero-coyote-hover-trap",
                "location": f"{rel_path}:{line_no}",
                "code": m.group(0),
                "issue": "Instant `setOpen(false)` on pointer/mouse leave snaps menus shut when crossing diagonal gaps.",
                "fix": "Use a 150ms grace timeout on `onPointerLeave` cleared on `onPointerEnter` (`coyote-time-hover-grace`).",
            })

        # 9. Anti-Pattern: React state thrashing on PointerMove
        for m in RE_POINTER_STATE_THRASH.finditer(content):
            stats["anti_patterns_found"] += 1
            line_no = _line_number(content, m.start())
            anti_patterns.append({
                "severity": "CRITICAL",
                "anti_pattern_id": "pointermove-state-thrash",
                "location": f"{rel_path}:{line_no}",
                "code": m.group(0),
                "issue": "Calling React `setState` inside `onMouseMove`/`onPointerMove` triggers 60-120 re-renders per second.",
                "fix": "Update CSS variables (`ref.current.style.setProperty('--x', ...)`) or `useMotionValue` outside the React render cycle.",
            })

        # 10. Anti-Pattern: Blocking window.confirm() dialog
        for m in RE_WINDOW_CONFIRM.finditer(content):
            confirm_dialogs += 1
            stats["anti_patterns_found"] += 1
            line_no = _line_number(content, m.start())
            anti_patterns.append({
                "severity": "HIGH",
                "anti_pattern_id": "blocking-confirm-dialog",
                "location": f"{rel_path}:{line_no}",
                "code": m.group(0),
                "issue": "Synchronous browser `confirm()` halts the main thread and breaks flow for routine actions.",
                "fix": "Replace with optimistic removal + 4.5s Undo toast (`coyote-time-undo-window`) or an 800ms hold-to-commit button (`charge-up-anticipation`).",
            })

        # 11. Anti-Pattern: Layout-thrashing property transitions
        for m in RE_LAYOUT_THRASH.finditer(content):
            stats["anti_patterns_found"] += 1
            line_no = _line_number(content, m.start())
            anti_patterns.append({
                "severity": "HIGH",
                "anti_pattern_id": "layout-thrashing-juice",
                "location": f"{rel_path}:{line_no}",
                "code": m.group(0),
                "issue": "Animating layout properties (`width`, `height`, `top`, `left`, `margin`, `padding`) forces main-thread reflow on every frame.",
                "fix": "Animate compositor-only properties (`transform`, `opacity`) or use FLIP / `grid-template-rows`.",
            })

        # 12. Anti-Pattern: transition-all
        for m in RE_TRANSITION_ALL.finditer(content):
            stats["anti_patterns_found"] += 1
            line_no = _line_number(content, m.start())
            anti_patterns.append({
                "severity": "MEDIUM",
                "anti_pattern_id": "layout-thrashing-juice",
                "location": f"{rel_path}:{line_no}",
                "code": m.group(0),
                "issue": "`transition-all` implicitly animates layout properties alongside transform.",
                "fix": "Scope transitions explicitly: `transition-transform` or `transition-[transform,opacity,background-color]`.",
            })

    # Calculate 4 calibrated sub-scores (0-100)
    if stats["files_scanned"] == 0:
        tactile_score = 0
        forgiveness_score = 0
        sensory_score = 0
        a11y_perf_score = 0
        total_score = 0
    else:
        if stats["total_buttons"] > 0:
            btn_pts = int((stats["tactile_buttons"] / stats["total_buttons"]) * 15)
        else:
            btn_pts = 8 if stats["spring_curves_used"] > 0 else 0
        tactile_score = min(25, btn_pts + min(10, stats["spring_curves_used"] * 3))

        no_traps_bonus = 7 if (hover_traps == 0 and confirm_dialogs == 0 and stats["total_buttons"] > 0) else 0
        forgiveness_score = min(
            25,
            min(10, stats["optimistic_patterns"] * 5)
            + min(8, stats["hitbox_expansions"] * 4)
            + no_traps_bonus,
        )

        if stats["dynamic_numbers_found"] > 0:
            ratio = min(1.0, stats["tabular_nums_used"] / stats["dynamic_numbers_found"])
            num_pts = int(ratio * 12)
        else:
            num_pts = 6 if stats["tabular_nums_used"] > 0 else 4
        sensory_score = min(20, num_pts + min(8, stats["sensory_audio_haptics"] * 4))

        penalty = sum(SEVERITY_PENALTY.get(ap["severity"], 2) for ap in anti_patterns)
        a11y_perf_score = min(15, stats["reduced_motion_guards"] * 5) + max(0, 15 - penalty)
        total_score = max(0, min(100, tactile_score + forgiveness_score + sensory_score + a11y_perf_score))

    # Sort anti-patterns by severity (CRITICAL -> HIGH -> MEDIUM -> LOW) before capping
    sorted_anti_patterns = sorted(
        anti_patterns,
        key=lambda ap: (SEVERITY_ORDER.get(ap["severity"], 9), ap["location"]),
    )

    # Deduplicate and cap opportunities
    seen_locs = set()
    deduped_opps = []
    limit = max(1, min(50, int(max_opportunities)))
    for opp in sorted(opportunities, key=lambda x: (0 if x["priority"] == "HIGH" else 1, x["location"])):
        key = (opp["location"], opp["mechanic_id"])
        if key not in seen_locs:
            seen_locs.add(key)
            deduped_opps.append(opp)
        if len(deduped_opps) >= limit:
            break

    return {
        "target": str(root),
        "stack_info": stack_info,
        "score": {
            "total": total_score,
            "tactile_physics": f"{tactile_score}/25",
            "forgiveness_coyote": f"{forgiveness_score}/25",
            "sensory_numeric": f"{sensory_score}/20",
            "compositor_a11y": f"{a11y_perf_score}/30",
        },
        "stats": stats,
        "total_anti_patterns": len(sorted_anti_patterns),
        "anti_patterns": sorted_anti_patterns[:15],
        "opportunities": deduped_opps,
    }


def format_audit_report(report: dict) -> str:
    if "error" in report:
        return f"Error: {report['error']}"

    sc = report["score"]
    st = report["stats"]
    stk = ", ".join(report["stack_info"]["detected_stacks"]) or "generic"
    libs = ", ".join(report["stack_info"]["detected_libraries"]) or "none"

    out = [
        "GAME FEEL UI — CODEBASE AUDIT REPORT",
        "-" * 72,
        f"Target:          {report['target']}",
        f"Detected Stack:  {stk} (libraries: {libs})",
        f"Files Scanned:   {st['files_scanned']} UI files ({st['files_skipped']} skipped)",
        f"Readiness Score: {sc['total']}/100",
        f"  - Tactile & Spring Physics:    {sc['tactile_physics']} (tactile buttons: {st['tactile_buttons']}/{st['total_buttons']}, spring curves: {st['spring_curves_used']})",
        f"  - Forgiveness (Coyote/Buffer): {sc['forgiveness_coyote']} (optimistic: {st['optimistic_patterns']}, hitbox expansions: {st['hitbox_expansions']})",
        f"  - Sensory & Numeric Polish:    {sc['sensory_numeric']} (tabular-nums: {st['tabular_nums_used']}, audio/haptics: {st['sensory_audio_haptics']})",
        f"  - Compositor & A11y Safety:    {sc['compositor_a11y']} (reduced-motion guards: {st['reduced_motion_guards']}, anti-patterns: {st['anti_patterns_found']})",
        "",
    ]

    if st["files_scanned"] == 0:
        out.append("No UI files found in target path.")
        return "\n".join(out)

    if report["anti_patterns"]:
        shown = len(report["anti_patterns"])
        total = report.get("total_anti_patterns", shown)
        hdr = f"## Anti-Patterns (showing {shown} of {total}, sorted by severity)"
        out.append(hdr)
        for i, ap in enumerate(report["anti_patterns"], 1):
            out.append(f"{i}. [{ap['severity']}] `{ap['location']}` — {ap['anti_pattern_id']}")
            out.append(f"   - Issue: {ap['issue']}")
            out.append(f"   - Fix:   {ap['fix']}")
        out.append("")

    if report["opportunities"]:
        out.append("## Top Opportunities (file:line)")
        for i, opp in enumerate(report["opportunities"], 1):
            out.append(f"{i}. [{opp['priority']} | {opp['tier']}] `{opp['location']}` ({opp['element']})")
            out.append(f"   - Mechanic: `{opp['mechanic_id']}` ({opp['mechanic_name']})")
            out.append(f"   - Why:      {opp['observation']}")
            out.append(f"   - Apply:    {opp['suggestion']}")
        out.append("")
    else:
        out.append("No static opportunities flagged. Run `--blueprint` to calibrate system tokens.")

    return "\n".join(out)
