<div align="center">

<a href="https://e-fiuza.github.io/game-feel-ui/">
  <img src="./docs/assets/hero-banner.svg" alt="game-feel-ui — 0.25x slow-motion comparison of Standard UI vs Game Feel UI" width="100%" />
</a>

<br />

<p align="center">
  <a href="https://e-fiuza.github.io/game-feel-ui/"><strong>Live Sandbox</strong></a>
  &nbsp;·&nbsp;
  <a href="https://e-fiuza.github.io/game-feel-ui/install.html"><strong>Install Guide</strong></a>
  &nbsp;·&nbsp;
  <a href="#workflows"><strong>Workflows</strong></a>
  &nbsp;·&nbsp;
  <a href="./README.pt-BR.md"><strong>Português (PT-BR)</strong></a>
</p>

<p align="center">
  <a href="https://github.com/e-fiuza/game-feel-ui/actions/workflows/ci.yml"><img src="https://github.com/e-fiuza/game-feel-ui/actions/workflows/ci.yml/badge.svg?style=flat-square" alt="CI Validation" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-161614?style=flat-square" alt="MIT License" /></a>
</p>

</div>

---

When a character casts a spell in a well-made game, the projectile never just pops out of their hand on frame 0. The character leans back slightly (anticipation), fires with a brief recoil, the spell stretches in flight, and flattens on impact. Most players never consciously dissect those 120 milliseconds, they just notice the game feels responsive.

Most web interfaces (especially vibe-coded ones) do the opposite: a click swaps state in `0ms`, or hides behind a generic `transition: all 0.3s ease`.

**`game-feel-ui`** is an open-source agent skill (Claude Code, Cursor, Codex, Windsurf, Gemini CLI) that applies interaction techniques from game development to web and mobile UI, without turning serious software into distracting gamification.

### What changes in practice

```css
/* Before: flat state swap */
.btn { transition: all 0.3s ease; }

/* After: 55ms press preload + spring release + compositor-only + reduced-motion */
.btn {
  transition: transform 150ms cubic-bezier(0.22, 1, 0.36, 1), background-color 120ms ease;
}
.btn:active {
  transform: scale(0.965) translateY(1px);
  transition-duration: 55ms;
}
@media (prefers-reduced-motion: reduce) {
  .btn:active { transform: none; }
}
```

Want to feel the difference at `0.25x` slow motion and normal speed? Open the **[Live Sandbox](https://e-fiuza.github.io/game-feel-ui/)**.

---

## Install

```bash
npx skills add e-fiuza/game-feel-ui
```

Step-by-step instructions and example prompts: **[Install Guide](https://e-fiuza.github.io/game-feel-ui/install.html)**.

<details>
<summary>Claude Code Plugin Marketplace</summary>

```text
/plugin marketplace add e-fiuza/game-feel-ui
/plugin install game-feel-ui
```
</details>

<details>
<summary>Manual Clone (Project or Global)</summary>

```bash
# Project-scoped
git clone https://github.com/e-fiuza/game-feel-ui.git .claude/skills/game-feel-ui

# Global
git clone https://github.com/e-fiuza/game-feel-ui.git ~/.claude/skills/game-feel-ui
```
</details>

---

## Workflows

Describe what you want in natural language, or invoke the CLI directly:

| Mode | Example prompt | What it runs |
| :--- | :--- | :--- |
| **Component Polish** | `"Upgrade our primary buttons, toggles, and dropdown menus with game-feel-ui."` | Queries mechanics, component recipes, and stack guides for compositor-safe (`transform`/`opacity`) physics, 150ms hover grace, and `prefers-reduced-motion` fallbacks. |
| **Codebase Audit** | `"Audit src/ with game-feel-ui and fix the top 3 flat interactions."` | Runs `scripts/search.py --audit <path>`, computes a 0–100 readiness score, and flags flat buttons, blocking `confirm()` calls, zero-grace hover traps, and layout-thrashing transitions by `file:line`. |
| **System Blueprint** | `"Generate a B2B SaaS blueprint with juice 5, forgiveness 8, audio 0 and persist it."` | Runs `scripts/search.py --blueprint --persist`, calibrates CSS Custom Properties, and writes the contract to `game-feel/<project-slug>/MASTER.md`. |

---

## Game Dev Mechanics → UI Patterns

| Mechanic (`Mechanic ID`) | In Games | In Web & Mobile UI |
| :--- | :--- | :--- |
| **Anticipation** (`anticipation-press`) | Character leans back before launching an attack. | 55ms inward compression (`scale(0.965)`) on `pointerdown` before rebounding on `pointerup`. |
| **Hitstop** (`hitstop-micro-pause`) | 3–5 freeze frames on heavy impact to sell weight. | 65–85ms hold at peak compression on low-frequency hero CTAs before revealing confirmation. |
| **Squash & Stretch** (`squash-and-stretch-morph`) | Projectile stretches in flight and compresses on impact. | Switch thumb elongates mid-travel and settles with subtle spring overshoot. |
| **Coyote Time** (`coyote-time-hover-grace`) | Player can still jump ~120ms after walking off a ledge. | 150ms `pointerleave` grace timeout on dropdowns/popovers so diagonal mouse movement does not snap them shut. |
| **Hold-to-Commit** (`charge-up-anticipation`) | Charging a heavy move with visual tension and cancel-on-release. | 800ms hold gauge for irreversible destructive actions, replacing modal `window.confirm()` dialogs. |
| **Pitch Escalation** (`pitch-escalation-combo`) | Consecutive pickups step up a musical scale. | Checklist/Kanban streaks ascend by semitones (`f * 2^(n/12)`) using zero-asset Web Audio synthesis. |
| **Damped Recoil** (`trauma-error-shake`) | Target recoils and settles rapidly on hit. | Damped horizontal shake (`±6px → 0px`) on invalid input paired with a muted low-frequency thud. |

---

## Calibration Dials (Frequency × Intensity Guardrail)

High-frequency controls (tables, nav links, filters) should stay subliminal (`100–180ms`, zero bounce). Low-frequency milestones (deploy, checkout, workspace delete) can carry more weight. Three orthogonal CLI dials control the balance:

- **`--juice` (`1–10`)**: Visual kinematics (`--gf-press-scale`, `--gf-release-duration`, `--gf-ease-spring`, `--gf-hitstop-ms`).
- **`--forgiveness` (`1–10`)**: Invisible ergonomics (`--gf-coyote-grace-ms`, `--gf-hitbox-expand`). Recommended at `6–9` for productivity tools.
- **`--audio` (`0–10`)**: `0` = muted, `1–3` = mobile haptics only, `4–7` = opt-in subtle ticks (`--gf-audio-max-gain: 0.035`), `8–10` = full procedural Web Audio suite (`0.06`).

---

## Catalog

| Dataset | Rows | Scope |
| :--- | :---: | :--- |
| [`data/mechanics.csv`](./data/mechanics.csv) | **49** | Spatial & Physics, Visual & Surface, Forgiveness & Input, Temporal & Impact, Audio & Haptic |
| [`data/components.csv`](./data/components.csv) | **23** | Wind-up, Impact, Settle, Forgiveness, Audio/Haptic, and Code Recipe per component |
| [`data/audio-haptics.csv`](./data/audio-haptics.csv) | **11** | Procedural Web Audio API recipes (0 KB audio assets) + `navigator.vibrate` patterns |
| [`data/physics-curves.csv`](./data/physics-curves.csv) | **7** | CSS `cubic-bezier()`, `linear()`, Framer Motion springs, and GSAP eases |
| [`data/app-profiles.csv`](./data/app-profiles.csv) | **8** | SaaS, Fintech, E-Commerce, AI Workspace, EdTech, Analytics, Creative Tool, Marketing |
| [`data/anti-patterns.csv`](./data/anti-patterns.csv) | **8** | Compositor performance, audio fatigue, input buffering, and `prefers-reduced-motion` |
| [`data/stacks/*.csv`](./data/stacks/) | **11** | `react`, `nextjs`, `framer-motion`, `html-tailwind`, `css-waapi`, `gsap`, `shadcn`, `vue`, `svelte`, `react-native`, `flutter` |

---

## Validation & Tests

Zero external dependencies (Python 3.8+ standard library):

```bash
python scripts/validate_data.py
python scripts/tests/test_game_feel.py
```

---

## License

MIT © [Eduardo Fiuza](https://github.com/e-fiuza)
