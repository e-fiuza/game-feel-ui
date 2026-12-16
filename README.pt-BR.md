<div align="center">

<a href="https://e-fiuza.github.io/game-feel-ui/">
  <img src="./docs/assets/hero-banner.svg" alt="game-feel-ui — Comparação em câmera lenta 0.25x entre Standard UI e Game Feel UI" width="100%" />
</a>

<br />

<p align="center">
  <a href="https://e-fiuza.github.io/game-feel-ui/"><strong>Sandbox ao Vivo</strong></a>
  &nbsp;·&nbsp;
  <a href="https://e-fiuza.github.io/game-feel-ui/install.html"><strong>Guia de Instalação</strong></a>
  &nbsp;·&nbsp;
  <a href="#fluxos-de-uso"><strong>Fluxos de Uso</strong></a>
  &nbsp;·&nbsp;
  <a href="./README.md"><strong>English</strong></a>
</p>

<p align="center">
  <a href="https://github.com/e-fiuza/game-feel-ui/actions/workflows/ci.yml"><img src="https://github.com/e-fiuza/game-feel-ui/actions/workflows/ci.yml/badge.svg?style=flat-square" alt="CI Validation" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-161614?style=flat-square" alt="MIT License" /></a>
</p>

</div>

---

Quando um personagem solta uma magia em um bom jogo, o projétil nunca aparece pronto na mão dele no frame 0. O personagem se inclina levemente para trás (antecipação), dispara com um pequeno recuo, a magia estica durante o trajeto e achata no impacto. A maioria dos jogadores não analisa esses 120 milissegundos — apenas sente que o jogo responde bem.

Na web — especialmente em frontends vibe-codados — acontece o oposto: um clique troca o estado em `0ms` ou fica atrás de um `transition: all 0.3s ease` genérico.

A **`game-feel-ui`** é uma skill open-source para agentes de código (Claude Code, Cursor, Codex, Windsurf, Gemini CLI) que aplica técnicas de interação do desenvolvimento de jogos em interfaces web e mobile, sem transformar software sério em gamificação exagerada.

### O que muda na prática

```css
/* Antes: troca seca de estado */
.btn { transition: all 0.3s ease; }

/* Depois: pré-carga de 55ms + retorno em mola + compositor-only + reduced-motion */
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

Quer sentir a diferença em câmera lenta (`0.25x`) e velocidade normal? Abra o **[Sandbox ao Vivo](https://e-fiuza.github.io/game-feel-ui/)**.

---

## Instalação

```bash
npx skills add e-fiuza/game-feel-ui
```

Passo a passo e prompts prontos: **[Guia de Instalação](https://e-fiuza.github.io/game-feel-ui/install.html)**.

<details>
<summary>Claude Code Plugin Marketplace</summary>

```text
/plugin marketplace add e-fiuza/game-feel-ui
/plugin install game-feel-ui
```
</details>

<details>
<summary>Clone Manual (Projeto ou Global)</summary>

```bash
# Escopo de projeto
git clone https://github.com/e-fiuza/game-feel-ui.git .claude/skills/game-feel-ui

# Escopo global
git clone https://github.com/e-fiuza/game-feel-ui.git ~/.claude/skills/game-feel-ui
```
</details>

---

## Fluxos de Uso

Descreva o que quer em linguagem natural ou execute a CLI diretamente:

| Modo | Exemplo de prompt | O que executa |
| :--- | :--- | :--- |
| **Polimento de Componente** | `"Melhore nossos botões primários, toggles e menus dropdown com a game-feel-ui."` | Consulta mecânicas, receitas de componentes e guias de stack entregando física segura para o compositor (`transform`/`opacity`), 150ms de tolerância no hover e fallback para `prefers-reduced-motion`. |
| **Auditoria de Código** | `"Faça uma auditoria em src/ com a game-feel-ui e corrija as 3 principais interações mortas."` | Executa `scripts/search.py --audit <path>`, calcula a nota de prontidão (0–100) e aponta botões secos, `confirm()` bloqueantes, menus sem tolerância e animações que causam reflow por `arquivo:linha`. |
| **Blueprint do Sistema** | `"Gere um blueprint para B2B SaaS com juice 5, forgiveness 8, audio 0 e salve no projeto."` | Executa `scripts/search.py --blueprint --persist`, calibra as CSS Custom Properties e grava o contrato em `game-feel/<project-slug>/MASTER.md`. |

---

## Mecânicas de Jogos → Padrões de UI

| Mecânica (`Mechanic ID`) | Nos Jogos | Em Web & Mobile UI |
| :--- | :--- | :--- |
| **Antecipação** (`anticipation-press`) | Personagem recua o corpo antes de atacar. | Compressão de 55ms (`scale(0.965)`) no `pointerdown` antes de soltar no `pointerup`. |
| **Hitstop** (`hitstop-micro-pause`) | 3–5 frames congelados no impacto para transmitir peso. | Pausa de 65–85ms no pico da compressão em CTAs raros antes de exibir a confirmação. |
| **Squash & Stretch** (`squash-and-stretch-morph`) | Projétil estica no trajeto e achata no impacto. | Pino do toggle estica no meio do percurso e assenta com leve overshoot elástico. |
| **Coyote Time** (`coyote-time-hover-grace`) | Jogador ainda consegue pular ~120ms após sair da borda. | Timeout de tolerância de 150ms no `pointerleave` de dropdowns/popovers para trajetos diagonais do cursor. |
| **Hold-to-Commit** (`charge-up-anticipation`) | Carregar um golpe pesado com tensão e cancelamento ao soltar. | Barra de 800ms para ações destrutivas irreversíveis, eliminando `window.confirm()`. |
| **Escala de Pitch** (`pitch-escalation-combo`) | Coletas em sequência sobem a nota musical. | Streaks em checklists/Kanban sobem semitons (`f * 2^(n/12)`) com síntese Web Audio de 0 KB. |
| **Recuo Amortecido** (`trauma-error-shake`) | Alvo treme e estabiliza rápido ao levar dano. | Tremor horizontal amortecido (`±6px → 0px`) em erro de validação com grave contido. |

---

## Dials de Calibração (Frequência × Intensidade)

Controles de alta frequência (tabelas, navegação, filtros) devem ser quase imperceptíveis (`100–180ms`, sem quique). Momentos raros (deploy, checkout, exclusão de workspace) podem ter mais peso. Três dials na CLI regulam o equilíbrio:

- **`--juice` (`1–10`)**: Cinemática visual (`--gf-press-scale`, `--gf-release-duration`, `--gf-ease-spring`, `--gf-hitstop-ms`).
- **`--forgiveness` (`1–10`)**: Ergonomia invisível (`--gf-coyote-grace-ms`, `--gf-hitbox-expand`). Recomendado em `6–9` para ferramentas de produtividade.
- **`--audio` (`0–10`)**: `0` = mudo, `1–3` = apenas háptico mobile, `4–7` = cliques sutis opt-in (`--gf-audio-max-gain: 0.035`), `8–10` = suíte procedural completa (`0.06`).

---

## Catálogo

| Dataset | Linhas | Escopo |
| :--- | :---: | :--- |
| [`data/mechanics.csv`](./data/mechanics.csv) | **49** | Spatial & Physics, Visual & Surface, Forgiveness & Input, Temporal & Impact, Audio & Haptic |
| [`data/components.csv`](./data/components.csv) | **23** | Antecipação, Impacto, Assentamento, Perdão, Áudio/Háptico e Receita de Código por componente |
| [`data/audio-haptics.csv`](./data/audio-haptics.csv) | **11** | Receitas procedurais via Web Audio API (0 KB de assets) + padrões `navigator.vibrate` |
| [`data/physics-curves.csv`](./data/physics-curves.csv) | **7** | Curvas CSS `cubic-bezier()`, `linear()`, molas Framer Motion e eases GSAP |
| [`data/app-profiles.csv`](./data/app-profiles.csv) | **8** | SaaS, Fintech, E-Commerce, AI Workspace, EdTech, Analytics, Creative Tool, Marketing |
| [`data/anti-patterns.csv`](./data/anti-patterns.csv) | **8** | Performance de compositor, fadiga sonora, input buffering e `prefers-reduced-motion` |
| [`data/stacks/*.csv`](./data/stacks/) | **11** | `react`, `nextjs`, `framer-motion`, `html-tailwind`, `css-waapi`, `gsap`, `shadcn`, `vue`, `svelte`, `react-native`, `flutter` |

---

## Validação e Testes

Zero dependências externas (biblioteca padrão do Python 3.8+):

```bash
python scripts/validate_data.py
python scripts/tests/test_game_feel.py
```

---

## Licença

MIT © [Eduardo Fiuza](https://github.com/e-fiuza)
