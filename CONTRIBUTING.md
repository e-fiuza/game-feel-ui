# Contributing to `game-feel-ui`

Contributions of Game Feel mechanics, component recipes, Web Audio synthesizer patterns, and framework stack implementations are welcome.

## Project Structure

- `SKILL.md` — Agent entrypoint and workflow rules.
- `data/mechanics.csv` — Core game-dev mechanics translated to UI physics (slug IDs like `anticipation-press`, `hitstop-micro-pause`).
- `data/components.csv` — Component-level choreography (Anticipation, Impact, Settle, Forgiveness, Audio/Haptic, Code Recipe).
- `data/audio-haptics.csv` — Procedural Web Audio API recipes and vibration patterns.
- `data/physics-curves.csv` — CSS, Framer Motion, and GSAP curve presets.
- `data/app-profiles.csv` — Default calibration profiles by product archetype.
- `data/anti-patterns.csv` — UX and 60fps compositor guardrails.
- `data/stacks/*.csv` — Framework-specific implementation guidelines.
- `scripts/` — Zero-dependency Python 3 BM25 search engine, static codebase auditor, blueprint generator, and validator.
- `docs/` — Modular HTML/CSS/JS live sandbox and install guide (no build step).

## Validation Workflow

Before opening a Pull Request, run the validator and test suite (Python 3.8+ standard library only):

```bash
# 1. Validate CSV schemas, cross-references, reasoning_contract.py, catalog-summary.json, and doc counts
python scripts/validate_data.py

# 2. Run unit and regression tests
python scripts/tests/test_game_feel.py
```

When adding or removing rows in any CSV file, update the counts in `data/catalog-summary.json`, `SKILL.md`, `.claude-plugin/plugin.json`, and `README*.md` — `validate_data.py` will catch mismatches automatically.
