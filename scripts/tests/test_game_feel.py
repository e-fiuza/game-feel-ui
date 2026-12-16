#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated test suite for game-feel-ui skill (core search, blueprint, audit, CLI, data contracts).
Run with: python scripts/tests/test_game_feel.py
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from core import AVAILABLE_STACKS, CSV_CONFIG, detect_domain, search, search_stack, _load_csv, DATA_DIR
from blueprint import generate_blueprint
from audit import audit_codebase, format_audit_report, MAX_FILE_BYTES
from search import build_parser
from validate_data import validate_all
from reasoning_contract import RULE_ACTIONS, evaluate_context_rules


class TestGameFeelSkill(unittest.TestCase):

    def test_data_contracts_valid(self):
        problems = validate_all()
        self.assertEqual(problems, [], f"Data contract errors: {problems}")

    def test_reasoning_contract_references(self):
        mech_ids = {r["Mechanic ID"] for r in _load_csv(DATA_DIR / "mechanics.csv")}
        comp_ids = {r["Component ID"] for r in _load_csv(DATA_DIR / "components.csv")}
        audio_ids = {r["Sound ID"] for r in _load_csv(DATA_DIR / "audio-haptics.csv")}
        for cond, act in RULE_ACTIONS.items():
            for m in act["mechanics"]:
                self.assertIn(m, mech_ids, f"Condition {cond} references unknown mechanic {m}")
            for c in act["components"]:
                self.assertIn(c, comp_ids, f"Condition {cond} references unknown component {c}")
            for a in act["audio"]:
                self.assertIn(a, audio_ids, f"Condition {cond} references unknown audio {a}")

        eval_res = evaluate_context_rules("kanban drag and drop with delete button and otp input")
        self.assertIn("if_kanban_drag", eval_res["activated_conditions"])
        self.assertIn("if_destructive", eval_res["activated_conditions"])
        self.assertIn("if_forms_validation", eval_res["activated_conditions"])

    def test_domain_search(self):
        for domain in CSV_CONFIG:
            res = search("button press spring click", domain=domain, max_results=2)
            self.assertNotIn("error", res)

    def test_mechanic_queries(self):
        hitstop = search("hitstop freeze frame", domain="mechanics")
        self.assertGreater(hitstop["count"], 0)
        self.assertEqual(hitstop["results"][0]["Mechanic ID"], "hitstop-micro-pause")

        coyote = search("coyote time hover dropdown", domain="mechanics")
        self.assertGreater(coyote["count"], 0)
        self.assertEqual(coyote["results"][0]["Mechanic ID"], "coyote-time-hover-grace")

    def test_auto_domain_detection(self):
        dom, _ = detect_domain("web audio synth pitch semitone oscillator")
        self.assertEqual(dom, "audio")
        dom2, _ = detect_domain("cubic-bezier spring config stiffness damping")
        self.assertEqual(dom2, "physics")
        dom3, _ = detect_domain("kanban card modal checkbox button")
        self.assertEqual(dom3, "components")

    def test_stack_search(self):
        for stack in AVAILABLE_STACKS:
            res = search_stack(stack, stack)
            self.assertNotIn("error", res)
            self.assertGreater(res["count"], 0, f"Stack {stack} returned 0 results")

    def test_blueprint_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            res = generate_blueprint(
                "SaaS productivity issue tracker kanban delete",
                project_name="Linear Clone",
                output_format="markdown",
                persist=True,
                component="kanban-card",
                output_dir=tmpdir,
                juice=5,
                forgiveness=7,
                audio=4,
            )
            self.assertIn("Game Feel UI Blueprint", res["text"])
            self.assertIn("Context Constraints", res["text"])
            self.assertIn("--gf-coyote-grace-ms", res["text"])
            self.assertIn("--gf-hitstop-ms", res["text"])
            self.assertIn("--gf-audio-max-gain", res["text"])
            comp_ids = [c["Component ID"] for c in res["blueprint"]["components"]]
            self.assertIn("kanban-draggable-card", comp_ids)
            self.assertGreater(len(res["blueprint"]["audio_recipes"]), 0)
            self.assertEqual(res["persistence"]["status"], "success")
            self.assertEqual(len(res["persistence"]["created_files"]), 2)

            # Second run without --force should skip overwriting MASTER.md
            res_skip = generate_blueprint(
                "SaaS productivity",
                project_name="Linear Clone",
                persist=True,
                output_dir=tmpdir,
            )
            self.assertEqual(res_skip["persistence"]["status"], "skipped_exists")

    def test_blueprint_audio_zero_muted(self):
        res = generate_blueprint("fintech dashboard", audio=0)
        self.assertEqual(res["blueprint"]["dials"]["audio"]["value"], 0)
        self.assertEqual(res["blueprint"]["tokens"]["--gf-audio-max-gain"], "0")
        self.assertEqual(res["blueprint"]["audio_recipes"], [])

    def test_cli_validation(self):
        parser = build_parser()
        args = parser.parse_args(["fintech", "--blueprint", "--audio", "0", "-n", "5"])
        self.assertEqual(args.audio, 0)
        self.assertEqual(args.max_results, 5)

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["query", "-n", "0"])
            with self.assertRaises(SystemExit):
                parser.parse_args(["query", "-n", "-3"])
            with self.assertRaises(SystemExit):
                parser.parse_args(["query", "-n", "25"])

    def test_codebase_auditor_external_css_active(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / "styles.css").write_text(".tactile-btn:active { transform: scale(0.96); }", encoding="utf-8")
            (tmp_path / "index.html").write_text(
                '<button class="tactile-btn">Save</button><button class="flat-btn">Cancel</button>',
                encoding="utf-8",
            )
            report = audit_codebase(tmpdir)
            self.assertEqual(report["stats"]["total_buttons"], 2)
            self.assertEqual(report["stats"]["tactile_buttons"], 1)

    def test_codebase_auditor_detections_and_severity(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / "package.json").write_text(
                '{"dependencies": {"react": "^19.0.0", "tailwindcss": "^4.0.0"}}',
                encoding="utf-8",
            )
            (tmp_path / "App.tsx").write_text(
                """
                export function App({ totalCount }) {
                  const onRemove = () => {
                    if (window.confirm("Delete?")) deleteWorkspace();
                  };
                  return (
                    <div onMouseLeave={() => setOpen(false)} onMouseMove={(e) => setPos(e.clientX)}>
                      <button className="active:scale-95 transition-transform">Good Button</button>
                      <button className="transition-all transition-[width,height] bg-blue-500">Flat Button</button>
                      <button onClick={onRemove}>Delete</button>
                      <span>{totalCount}</span>
                    </div>
                  );
                }
                """,
                encoding="utf-8",
            )
            report = audit_codebase(tmpdir)
            self.assertIn("react", report["stack_info"]["detected_stacks"])
            # Per-button check: 1 of 3 buttons is tactile, 2 are flat
            self.assertEqual(report["stats"]["total_buttons"], 3)
            self.assertEqual(report["stats"]["tactile_buttons"], 1)

            ap_ids = [ap["anti_pattern_id"] for ap in report["anti_patterns"]]
            self.assertIn("pointermove-state-thrash", ap_ids)
            self.assertIn("blocking-confirm-dialog", ap_ids)
            self.assertIn("layout-thrashing-juice", ap_ids)
            self.assertIn("zero-coyote-hover-trap", ap_ids)
            # CRITICAL must be sorted first
            self.assertEqual(report["anti_patterns"][0]["severity"], "CRITICAL")

    def test_codebase_auditor_empty_and_large_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            report_empty = audit_codebase(tmpdir)
            self.assertEqual(report_empty["stats"]["files_scanned"], 0)
            self.assertEqual(report_empty["score"]["total"], 0)
            self.assertIn("No UI files found", format_audit_report(report_empty))

            # Oversized and minified files must be skipped safely
            tmp_path = Path(tmpdir)
            (tmp_path / "bundle.min.css").write_text(".a{transition:all 0.2s}", encoding="utf-8")
            (tmp_path / "huge.html").write_text("<div>x</div>\n" * ((MAX_FILE_BYTES // 10) + 100), encoding="utf-8")
            report_skip = audit_codebase(tmpdir)
            self.assertEqual(report_skip["stats"]["files_scanned"], 0)
            self.assertEqual(report_skip["stats"]["files_skipped"], 2)


if __name__ == "__main__":
    unittest.main()
