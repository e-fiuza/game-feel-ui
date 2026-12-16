---
name: game-feel-ui
description: "Upgrade flat, static, or generic frontends using subtle Game Feel physics, micro-interactions, and UX forgiveness. Activate when a user asks to make a UI more tactile, responsive, fluid, or less static; when auditing an existing codebase for interaction quality (--audit); or when implementing spring physics, hitstop, squash-and-stretch, Coyote Time hover/undo forgiveness, hold-to-commit buttons, procedural Web Audio SFX, or haptics. Includes 49 mechanics, 23 component recipes, 11 Web Audio synths, and 11 stack guides."
---

# Game Feel UI

Applies interaction craft from game development (Steve Swink's *Game Feel*, Jonasson & Purho's *Juice*, Coyote Time, Input Buffering, and animation principles) to Web and Mobile UI without turning serious software into distracting gamification.

## When to Apply

1. Upgrading static or generic UI controls (buttons, toggles, checkboxes, Kanban boards, modals, dropdowns, command palettes, forms, counters, streaming inputs).
2. Auditing an existing frontend codebase (`--audit`) to find flat interactions, blocking `confirm()` dialogs, zero-grace hover traps, or layout-thrashing transitions.
3. Generating calibrated CSS motion tokens (`--blueprint`) for a product archetype.
4. Adding zero-dependency procedural Web Audio SFX or mobile haptics.

---

## Frequency × Intensity Matrix (Apply Before Coding)

Classify every control before picking mechanics:

| Tier | Frequency | Max Duration | Scale Delta | Allowed Mechanics | Avoid |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. High-Frequency Subliminal** | 50+ / session *(nav, buttons, tabs, inputs, filters, Cmd+K)* | `100–180ms` | `0.965–1.02` | Tactile press (`active:scale-[0.97]`), 150ms Coyote Time hover grace, Frame-0 input focus, invisible `::after` hitbox, FLIP pill glide, fast exit (`130ms`) | Hitstop, particles, shake, chime melodies, >5% overshoot |
| **2. Medium-Frequency Kinetic** | 5–30 / session *(toggles, checkboxes, Kanban drag, copy, modals, sliders, KPIs)* | `180–320ms` | `0.90–1.12` | Subtle spring overshoot, thumb squash & stretch, FLIP neighbor knockback, damped error shake, `tabular-nums` odometer roll, detent ticks, optimistic commit | Full-screen confetti, `window.confirm()` for routine deletes, >150ms total stagger |
| **3. Low-Frequency Hero** | 1–3 / session *(deploy, publish, checkout, onboarding 100%, delete workspace)* | `300–650ms` *(+800ms hold if destructive)* | `0.92–1.20` | Hold-to-commit charge gauge, 65–85ms hitstop, localized micro-burst (6–12 sparks), specular sheen, background depth scale, triad chime | Uninterruptible multi-second cutscenes |

---

## CLI Usage (`scripts/search.py`)

Resolve `<SKILL_DIR>` to this skill's directory. Requires Python 3.8+ (stdlib only).

### 1. Audit an Existing Codebase (`--audit`)
```bash
python "<SKILL_DIR>/scripts/search.py" --audit "<path-to-src>"
```
Returns detected stacks/libraries, a calibrated 0–100 readiness score, severity-sorted anti-patterns (`file:line`), and prioritized mechanic opportunities.

### 2. Generate & Persist a Calibrated Blueprint (`--blueprint`)
```bash
python "<SKILL_DIR>/scripts/search.py" "saas issue tracker kanban" --blueprint --juice 5 --forgiveness 8 --audio 0 -p "TaskFlow"
python "<SKILL_DIR>/scripts/search.py" "saas workspace" --blueprint --persist -p "TaskFlow" --output-dir "<project-root>" --component "command-palette"
```

Dials:
- `--juice` (`1–10`): `1–3` crisp/no bounce, `4–7` balanced spring, `8–10` expressive.
- `--forgiveness` (`1–10`): `1–3` 100ms grace / +4px hitbox, `4–7` 150ms / +8px, `8–10` 180ms / +12px.
- `--audio` (`0–10`): `0` muted, `1–3` mobile haptics only, `4–7` subtle opt-in ticks (`<=0.035` gain), `8–10` full procedural suite (`<=0.06` gain).

Persisting writes:
- `game-feel/<project-slug>/MASTER.md` — Global CSS tokens (`--gf-press-scale`, `--gf-press-duration`, `--gf-release-duration`, `--gf-ease-spring`, `--gf-ease-exit`, `--gf-exit-duration`, `--gf-coyote-grace-ms`, `--gf-hitbox-expand`, `--gf-hitstop-ms`, `--gf-audio-max-gain`), context constraints, and core mechanics.
- `game-feel/<project-slug>/components/<component-slug>.md` — Component-specific override.

### 3. Query Specific Mechanics, Components, or Stack Guides
```bash
python "<SKILL_DIR>/scripts/search.py" "hitstop freeze frame" --domain mechanics
python "<SKILL_DIR>/scripts/search.py" "kanban draggable card" --domain components
python "<SKILL_DIR>/scripts/search.py" "optimistic press" --stack react
```

**Domains (`--domain`):** `mechanics` (49), `components` (23), `audio` (11), `physics` (7), `profiles` (8), `anti-patterns` (8).  
**Stacks (`--stack`):** `react`, `nextjs`, `framer-motion`, `html-tailwind`, `css-waapi`, `gsap`, `shadcn`, `vue`, `svelte`, `react-native`, `flutter`.

---

## On-Demand Reference Guides (`references/`)

Read only when needed:
- `references/game-feel-principles.md` — Theory bridge (Swink, Vlambeer, Disney's 12 Principles in the DOM).
- `references/coyote-time-and-forgiveness.md` — `useCoyoteHover`, Safe Triangles, Input Buffering, invisible hitboxes, and optimistic rollback.
- `references/procedural-web-audio.md` — Drop-in TypeScript `GameFeelSensoryEngine` (`click`, `pop`, `combo`, `error`, `heroChime`, `dispose`).
- `references/pre-delivery-checklist.md` — 17-point verification checklist before shipping UI changes.
