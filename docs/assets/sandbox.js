/* ==========================================================================
   game-feel-ui — Interactive Hero Bench + 12 Live Side-by-Side Demos
   ========================================================================== */

(function () {
  'use strict';

  const I18N = {
    en: {
      navSandbox: 'Sandbox',
      navWorkflows: 'Workflows',
      navInstall: 'Install Guide',
      eyebrow: 'Interaction Physics for Web & Mobile UI',
      heroTitle: 'Borrow the first 120ms from game development.',
      heroLead:
        'In games, an action rarely snaps from A to B in 0ms. There is anticipation, release, deformation in flight, and settle. This skill brings those mechanics—plus Coyote Time forgiveness and 0 KB Web Audio—to your frontend.',
      btnExplore: 'Try 12 Live Demos',
      btnInstall: 'Install & Prompts',
      benchTitle: 'LIVE BENCH · SQUASH & STRETCH',
      labHeading: '12 Side-by-Side Mechanics',
      labSub: 'Click, hover, hold, or drag both columns. Click any mechanic slug to copy it for your agent prompt.',
      fAll: 'All (12)',
      fAnticipation: 'Anticipation & Impact',
      fSpring: 'Spring & Morph',
      fForgiveness: 'Forgiveness',
      fAudio: 'Audio & Progression',
      wfHeading: 'Three Workflows',
      wfSub: 'Use natural language in your coding agent, or invoke scripts/search.py directly.',
      wf1Title: '01 · Component Polish',
      wf1Desc: 'Queries 49 mechanics and 11 stack guides for compositor-safe (transform/opacity) springs, 150ms hover grace, and reduced-motion fallbacks.',
      wf2Title: '02 · Codebase Audit',
      wf2Desc: 'Static scanner that scores your UI (0–100) and flags flat buttons, window.confirm() calls, hover traps, and layout-thrashing transitions by file:line.',
      wf3Title: '03 · System Blueprint',
      wf3Desc: 'Calibrates 10 CSS custom properties via --juice, --forgiveness, and --audio (0–10) and writes the contract to game-feel/<slug>/MASTER.md.',
    },
    pt: {
      navSandbox: 'Sandbox',
      navWorkflows: 'Fluxos',
      navInstall: 'Guia de Instalação',
      eyebrow: 'Física de Interação para Web & Mobile UI',
      heroTitle: 'Traga os primeiros 120ms dos jogos para a sua UI.',
      heroLead:
        'Em jogos, uma ação raramente salta de A para B em 0ms. Existe antecipação, disparo, deformação no trajeto e assentamento. Esta skill leva essas técnicas — mais Coyote Time e Web Audio de 0 KB — para o seu frontend.',
      btnExplore: 'Testar 12 Demos',
      btnInstall: 'Instalação e Prompts',
      benchTitle: 'BANCADA AO VIVO · SQUASH & STRETCH',
      labHeading: '12 Mecânicas Lado a Lado',
      labSub: 'Clique, passe o mouse, segure ou arraste nas duas colunas. Clique no slug da mecânica para copiar para o seu prompt.',
      fAll: 'Todas (12)',
      fAnticipation: 'Antecipação e Impacto',
      fSpring: 'Mola e Morph',
      fForgiveness: 'Perdão (UX)',
      fAudio: 'Áudio e Progressão',
      wfHeading: 'Três Fluxos de Uso',
      wfSub: 'Peça em linguagem natural no seu agente ou execute scripts/search.py diretamente.',
      wf1Title: '01 · Polimento de Componente',
      wf1Desc: 'Consulta 49 mecânicas e 11 guias de stack entregando molas compositor-safe (transform/opacity), 150ms de tolerância no hover e fallback para reduced-motion.',
      wf2Title: '02 · Auditoria de Código',
      wf2Desc: 'Scanner estático que pontua sua UI (0–100) e aponta botões secos, window.confirm(), menus sem tolerância e animações com reflow por arquivo:linha.',
      wf3Title: '03 · Blueprint do Sistema',
      wf3Desc: 'Calibra 10 CSS custom properties via --juice, --forgiveness e --audio (0–10) e grava o contrato em game-feel/<slug>/MASTER.md.',
    },
  };

  function init() {
    const { audio, isReducedMotion } = window.GameFeelShared;
    window.GameFeelShared.initShared(I18N);

    // ---------- Hero Interactive Slow-Mo Bench + Live Curve Canvas ----------
    const speedBtn = document.getElementById('benchSpeedBtn');
    const triggerBtn = document.getElementById('benchTriggerBtn');
    const stdSwitch = document.getElementById('heroStdSwitch');
    const gfSwitch = document.getElementById('heroGfSwitch');
    const gfThumb = gfSwitch ? gfSwitch.querySelector('.hero-switch-thumb') : null;
    const phaseCells = Array.from(document.querySelectorAll('.phase-cell'));
    const curveCanvas = document.getElementById('curveCanvas');

    let slowMo = false;
    let benchOn = false;
    let animFrame = null;

    function getColor(varName) {
      return getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
    }

    function drawCurve(progress) {
      if (!curveCanvas) return;
      const ctx = curveCanvas.getContext('2d');
      const dpr = window.devicePixelRatio || 1;
      const rect = curveCanvas.getBoundingClientRect();
      if (rect.width === 0) return;
      curveCanvas.width = Math.round(rect.width * dpr);
      curveCanvas.height = Math.round(rect.height * dpr);
      ctx.scale(dpr, dpr);

      const w = rect.width;
      const h = rect.height;
      const padX = 12;
      const padY = 14;
      const plotW = w - padX * 2;
      const plotH = h - padY * 2;

      ctx.clearRect(0, 0, w, h);

      // Subtle horizontal reference lines (0% and 100% target)
      ctx.strokeStyle = getColor('--border');
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(padX, padY + plotH * 0.22);
      ctx.lineTo(w - padX, padY + plotH * 0.22);
      ctx.moveTo(padX, h - padY);
      ctx.lineTo(w - padX, h - padY);
      ctx.stroke();
      ctx.setLineDash([]);

      // Standard Linear Curve
      ctx.strokeStyle = getColor('--ink-muted');
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(padX, h - padY);
      ctx.lineTo(padX + plotW * 0.55, padY + plotH * 0.22);
      ctx.lineTo(w - padX, padY + plotH * 0.22);
      ctx.stroke();

      // Game Feel Spring Curve (preload dip -> fast launch -> overshoot -> damped settle)
      const evalGf = (t) => {
        if (t < 0.14) return -0.07 * Math.sin((t / 0.14) * Math.PI);
        const u = (t - 0.14) / 0.86;
        return 1 - Math.exp(-6.2 * u) * Math.cos(11.2 * u);
      };

      ctx.strokeStyle = getColor('--accent');
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i <= 80; i++) {
        const t = i / 80;
        const val = evalGf(t);
        const x = padX + t * plotW;
        const y = (h - padY) - val * (plotH * 0.78);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      // Playhead marker
      if (typeof progress === 'number' && progress > 0 && progress < 1) {
        const x = padX + progress * plotW;
        const y = (h - padY) - evalGf(progress) * (plotH * 0.78);
        ctx.fillStyle = getColor('--accent');
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function setPhase(idx) {
      phaseCells.forEach((cell, i) => {
        cell.classList.toggle('active', i === idx);
      });
    }

    function runHeroToggle() {
      benchOn = !benchOn;
      audio.pop(benchOn);
      const mult = slowMo ? 4 : 1;
      if (stdSwitch) {
        stdSwitch.style.setProperty('--bench-dur', `${190 * mult}ms`);
        stdSwitch.setAttribute('data-on', String(benchOn));
      }
      if (!gfSwitch || !gfThumb) return;
      gfSwitch.setAttribute('data-on', String(benchOn));

      if (isReducedMotion()) {
        gfThumb.style.transform = `translateX(${benchOn ? 52 : 0}px)`;
        setPhase(3);
        drawCurve(1);
        return;
      }

      if (animFrame) cancelAnimationFrame(animFrame);
      const duration = 360 * mult;
      const start = performance.now();
      const fromX = benchOn ? 0 : 52;
      const toX = benchOn ? 52 : 0;
      const dir = benchOn ? 1 : -1;

      function tick(now) {
        const t = Math.min(1, (now - start) / duration);
        let x, sx = 1, sy = 1;

        if (t < 0.16) {
          setPhase(0);
          const p = t / 0.16;
          x = fromX - dir * 3.5 * Math.sin(p * Math.PI);
          sx = 1 - 0.12 * Math.sin(p * Math.PI);
          sy = 1 + 0.12 * Math.sin(p * Math.PI);
        } else if (t < 0.5) {
          setPhase(1);
          const p = (t - 0.16) / 0.34;
          const ease = 1 - Math.pow(1 - p, 3);
          x = fromX + (toX - fromX) * ease;
          const stretch = Math.sin(p * Math.PI);
          sx = 1 + 0.34 * stretch;
          sy = 1 - 0.22 * stretch;
        } else if (t < 0.72) {
          setPhase(2);
          const p = (t - 0.5) / 0.22;
          const over = Math.sin(p * Math.PI);
          x = toX + dir * 5.5 * over;
          sx = 1 - 0.14 * over;
          sy = 1 + 0.14 * over;
        } else {
          setPhase(3);
          const p = (t - 0.72) / 0.28;
          const settle = Math.sin(p * Math.PI) * (1 - p);
          x = toX - dir * 2.5 * settle;
          sx = 1 + 0.04 * settle;
          sy = 1 - 0.04 * settle;
        }

        gfThumb.style.transform = `translateX(${x.toFixed(2)}px) scale(${sx.toFixed(3)}, ${sy.toFixed(3)})`;
        drawCurve(t);

        if (t < 1) {
          animFrame = requestAnimationFrame(tick);
        } else {
          gfThumb.style.transform = `translateX(${toX}px) scale(1, 1)`;
          drawCurve(1);
        }
      }

      animFrame = requestAnimationFrame(tick);
    }

    if (speedBtn) {
      speedBtn.addEventListener('click', () => {
        audio.click();
        slowMo = !slowMo;
        speedBtn.textContent = slowMo ? '0.25x Slow-Mo' : '1x Normal';
        speedBtn.setAttribute('aria-pressed', String(slowMo));
      });
    }
    if (triggerBtn) triggerBtn.addEventListener('click', runHeroToggle);
    if (stdSwitch) stdSwitch.addEventListener('click', runHeroToggle);
    if (gfSwitch) gfSwitch.addEventListener('click', runHeroToggle);

    drawCurve(0);
    window.addEventListener('resize', () => drawCurve(0));
    window.addEventListener('gf:themechange', () => drawCurve(0));

    // ---------- Category Filters ----------
    const filterBtns = Array.from(document.querySelectorAll('.filter-btn'));
    const demoCards = Array.from(document.querySelectorAll('.demo-card'));
    filterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        audio.click();
        const cat = btn.getAttribute('data-filter');
        filterBtns.forEach((b) => b.classList.toggle('active', b === btn));
        demoCards.forEach((card) => {
          const match = cat === 'all' || card.getAttribute('data-cat') === cat;
          card.classList.toggle('hidden', !match);
        });
      });
    });

    // ---------- Demo 1: Tactile Press ----------
    let d1StdCount = 0;
    let d1GfCount = 0;
    const d1Std = document.getElementById('d1StdBtn');
    const d1Gf = document.getElementById('d1GfBtn');
    if (d1Std) {
      d1Std.addEventListener('click', () => {
        d1StdCount += 1;
        document.getElementById('d1StdOut').textContent = `clicks: ${d1StdCount}`;
      });
    }
    if (d1Gf) {
      d1Gf.addEventListener('click', () => {
        audio.click();
        d1GfCount += 1;
        document.getElementById('d1GfOut').textContent = `clicks: ${d1GfCount}`;
      });
    }

    // ---------- Demo 2: Hitstop ----------
    const d2Std = document.getElementById('d2StdBtn');
    const d2Gf = document.getElementById('d2GfBtn');
    if (d2Std) {
      d2Std.addEventListener('click', () => {
        d2Std.textContent = 'Deployed';
        setTimeout(() => { d2Std.textContent = 'Deploy'; }, 1000);
      });
    }
    if (d2Gf) {
      d2Gf.addEventListener('click', () => {
        if (d2Gf.classList.contains('is-frozen')) return;
        audio.click();
        if (isReducedMotion()) {
          d2Gf.classList.add('is-confirmed');
          d2Gf.textContent = 'Deployed';
          setTimeout(() => {
            d2Gf.classList.remove('is-confirmed');
            d2Gf.textContent = 'Deploy';
          }, 1100);
          return;
        }
        d2Gf.classList.add('is-frozen');
        setTimeout(() => {
          d2Gf.classList.remove('is-frozen');
          d2Gf.classList.add('is-confirmed');
          d2Gf.textContent = 'Deployed';
          audio.chime();
          setTimeout(() => {
            d2Gf.classList.remove('is-confirmed');
            d2Gf.textContent = 'Deploy';
          }, 1200);
        }, 75);
      });
    }

    // ---------- Demo 3: Squash & Stretch Toggle ----------
    const d3Std = document.getElementById('d3StdSwitch');
    const d3Gf = document.getElementById('d3GfSwitch');
    if (d3Std) {
      d3Std.addEventListener('click', () => {
        const on = d3Std.getAttribute('data-on') === 'true';
        d3Std.setAttribute('data-on', String(!on));
      });
    }
    if (d3Gf) {
      d3Gf.addEventListener('click', () => {
        const on = d3Gf.getAttribute('data-on') === 'true';
        audio.pop(!on);
        if (!isReducedMotion()) {
          d3Gf.classList.add('stretching');
          setTimeout(() => {
            d3Gf.classList.remove('stretching');
            d3Gf.setAttribute('data-on', String(!on));
          }, 70);
        } else {
          d3Gf.setAttribute('data-on', String(!on));
        }
      });
    }

    // ---------- Demo 4: Coyote Time Hover Grace ----------
    const d4StdWrap = document.getElementById('d4StdWrap');
    const d4StdMenu = document.getElementById('d4StdMenu');
    if (d4StdWrap && d4StdMenu) {
      d4StdWrap.addEventListener('pointerenter', () => d4StdMenu.classList.add('open'));
      d4StdWrap.addEventListener('pointerleave', () => d4StdMenu.classList.remove('open'));
    }
    const d4GfWrap = document.getElementById('d4GfWrap');
    const d4GfMenu = document.getElementById('d4GfMenu');
    const d4GfOut = document.getElementById('d4GfOut');
    let coyoteTimer = null;
    if (d4GfWrap && d4GfMenu) {
      d4GfWrap.addEventListener('pointerenter', () => {
        if (coyoteTimer) {
          clearTimeout(coyoteTimer);
          coyoteTimer = null;
        }
        d4GfMenu.classList.add('open');
        if (d4GfOut) d4GfOut.textContent = 'open';
      });
      d4GfWrap.addEventListener('pointerleave', () => {
        if (d4GfOut) d4GfOut.textContent = 'grace: 150ms';
        coyoteTimer = setTimeout(() => {
          d4GfMenu.classList.remove('open');
          if (d4GfOut) d4GfOut.textContent = 'closed';
        }, 150);
      });
    }

    // ---------- Demo 5: Hold-to-Commit ----------
    const d5Std = document.getElementById('d5StdBtn');
    const d5StdOut = document.getElementById('d5StdOut');
    if (d5Std) {
      d5Std.addEventListener('click', () => {
        if (d5StdOut) d5StdOut.textContent = 'blocked by confirm()';
      });
    }
    const d5Gf = document.getElementById('d5GfBtn');
    const d5Fill = document.getElementById('d5Fill');
    const d5GfOut = document.getElementById('d5GfOut');
    let holdRaf = null;
    let holdStart = 0;
    const HOLD_MS = 800;

    function cancelHold() {
      if (holdRaf) cancelAnimationFrame(holdRaf);
      holdRaf = null;
      if (d5Fill) {
        d5Fill.style.transition = 'transform 160ms ease-out';
        d5Fill.style.transform = 'scaleX(0)';
      }
    }

    if (d5Gf && d5Fill) {
      d5Gf.addEventListener('pointerdown', () => {
        holdStart = performance.now();
        d5Fill.style.transition = 'none';
        if (d5GfOut) d5GfOut.textContent = 'charging...';
        const step = (now) => {
          const p = Math.min(1, (now - holdStart) / HOLD_MS);
          d5Fill.style.transform = `scaleX(${p.toFixed(3)})`;
          if (p >= 1) {
            holdRaf = null;
            audio.chime();
            if (d5GfOut) d5GfOut.textContent = 'revoked (no modal)';
            setTimeout(() => {
              cancelHold();
              if (d5GfOut) d5GfOut.textContent = 'hold 800ms';
            }, 900);
            return;
          }
          holdRaf = requestAnimationFrame(step);
        };
        holdRaf = requestAnimationFrame(step);
      });
      ['pointerup', 'pointerleave', 'pointercancel'].forEach((evt) => {
        d5Gf.addEventListener(evt, () => {
          if (holdRaf) {
            cancelHold();
            if (d5GfOut) d5GfOut.textContent = 'cancelled safely';
          }
        });
      });
    }

    // ---------- Demo 6: Pitch Escalation Combo Checklist ----------
    document.querySelectorAll('.check-row').forEach((row) => {
      row.addEventListener('click', () => {
        const done = row.classList.toggle('done');
        const box = row.querySelector('.check-box');
        if (box) box.textContent = done ? '✓' : '';
        if (row.classList.contains('gf-item')) {
          if (done) audio.combo();
          else audio.pop(false);
        }
      });
    });

    // ---------- Demo 7: Trauma Error Shake ----------
    const d7StdBtn = document.getElementById('d7StdBtn');
    const d7StdInput = document.getElementById('d7StdInput');
    if (d7StdBtn && d7StdInput) {
      d7StdBtn.addEventListener('click', () => {
        d7StdInput.classList.add('err');
        setTimeout(() => d7StdInput.classList.remove('err'), 700);
      });
    }
    const d7GfBtn = document.getElementById('d7GfBtn');
    const d7GfInput = document.getElementById('d7GfInput');
    if (d7GfBtn && d7GfInput) {
      d7GfBtn.addEventListener('click', () => {
        audio.error();
        d7GfInput.classList.remove('shaking');
        void d7GfInput.offsetWidth;
        d7GfInput.classList.add('err', 'shaking');
        setTimeout(() => d7GfInput.classList.remove('err', 'shaking'), 700);
      });
    }

    // ---------- Demo 8: Icon Elastic Morph ----------
    const d8Std = document.getElementById('d8StdBtn');
    if (d8Std) {
      d8Std.addEventListener('click', () => {
        d8Std.textContent = 'Copied!';
        setTimeout(() => { d8Std.textContent = 'Copy token'; }, 900);
      });
    }
    const d8Gf = document.getElementById('d8GfBtn');
    const d8Icon = document.getElementById('d8Icon');
    const d8Label = document.getElementById('d8Label');
    if (d8Gf && d8Icon && d8Label) {
      d8Gf.addEventListener('click', () => {
        audio.pop(true);
        d8Icon.classList.add('pop');
        d8Label.textContent = 'Copied';
        d8Gf.style.borderColor = 'var(--ok)';
        d8Gf.style.color = 'var(--ok)';
        setTimeout(() => d8Icon.classList.remove('pop'), 220);
        setTimeout(() => {
          d8Label.textContent = 'Copy token';
          d8Gf.style.borderColor = '';
          d8Gf.style.color = '';
        }, 1000);
      });
    }

    // ---------- Demo 9: Tabular Odometer Roll ----------
    let stdVal = 1280;
    let gfVal = 1280;
    const d9StdBtn = document.getElementById('d9StdBtn');
    const d9StdNum = document.getElementById('d9StdNum');
    if (d9StdBtn && d9StdNum) {
      d9StdBtn.addEventListener('click', () => {
        stdVal += 137;
        d9StdNum.textContent = `$${stdVal.toLocaleString('en-US')}`;
      });
    }
    const d9GfBtn = document.getElementById('d9GfBtn');
    const d9GfNum = document.getElementById('d9GfNum');
    if (d9GfBtn && d9GfNum) {
      d9GfBtn.addEventListener('click', () => {
        audio.click();
        const from = gfVal;
        gfVal += 137;
        if (isReducedMotion()) {
          d9GfNum.textContent = `$${gfVal.toLocaleString('en-US')}`;
          return;
        }
        const t0 = performance.now();
        const dur = 260;
        const step = (now) => {
          const p = Math.min(1, (now - t0) / dur);
          const eased = 1 - Math.pow(1 - p, 3);
          const cur = Math.round(from + (gfVal - from) * eased);
          d9GfNum.textContent = `$${cur.toLocaleString('en-US')}`;
          if (p < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      });
    }

    // ---------- Demo 10: Invisible Hitbox Expansion ----------
    let d10StdHits = 0;
    let d10GfHits = 0;
    const d10Std = document.getElementById('d10StdBtn');
    const d10Gf = document.getElementById('d10GfBtn');
    const d10Xray = document.getElementById('d10XrayBtn');
    if (d10Std) {
      d10Std.addEventListener('click', () => {
        d10StdHits += 1;
        document.getElementById('d10StdOut').textContent = `hits: ${d10StdHits} (20x20px)`;
      });
    }
    if (d10Gf) {
      d10Gf.addEventListener('click', () => {
        audio.click();
        d10GfHits += 1;
        document.getElementById('d10GfOut').textContent = `hits: ${d10GfHits} (44x44px)`;
      });
    }
    if (d10Xray && d10Gf) {
      d10Xray.addEventListener('click', () => {
        const on = d10Gf.classList.toggle('xray');
        d10Xray.textContent = on ? 'Hide Hitbox' : 'Show Hitbox';
      });
    }

    // ---------- Demo 11: Asymmetric Enter / Exit ----------
    const d11StdBtn = document.getElementById('d11StdBtn');
    const d11StdPop = document.getElementById('d11StdPop');
    if (d11StdBtn && d11StdPop) {
      d11StdBtn.addEventListener('click', () => d11StdPop.classList.toggle('open'));
    }
    const d11GfBtn = document.getElementById('d11GfBtn');
    const d11GfPop = document.getElementById('d11GfPop');
    if (d11GfBtn && d11GfPop) {
      d11GfBtn.addEventListener('click', () => {
        const open = d11GfPop.classList.toggle('open');
        audio.pop(open);
      });
    }

    // ---------- Demo 12: Drag Lift & Velocity Tilt ----------
    function wireDragCard(el, withPhysics) {
      if (!el) return;
      let dragging = false;
      let startX = 0;
      let lastX = 0;

      el.addEventListener('pointerdown', (e) => {
        dragging = true;
        startX = e.clientX;
        lastX = e.clientX;
        el.setPointerCapture(e.pointerId);
        if (withPhysics) {
          audio.click();
          el.classList.add('lifting');
          el.style.transition = 'box-shadow 160ms ease, border-color 160ms ease';
          el.style.transform = isReducedMotion() ? '' : 'scale(1.04)';
        }
      });

      el.addEventListener('pointermove', (e) => {
        if (!dragging) return;
        const dx = Math.max(-44, Math.min(44, e.clientX - startX));
        const vx = e.clientX - lastX;
        lastX = e.clientX;
        if (withPhysics && !isReducedMotion()) {
          const tilt = Math.max(-5, Math.min(5, vx * 0.45));
          el.style.transform = `translateX(${dx}px) scale(1.04) rotate(${tilt.toFixed(2)}deg)`;
        } else {
          el.style.transform = `translateX(${dx}px)`;
        }
      });

      const endDrag = () => {
        if (!dragging) return;
        dragging = false;
        if (withPhysics) {
          audio.pop(false);
          el.classList.remove('lifting');
          el.style.transition = 'transform 240ms cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 160ms ease';
        }
        el.style.transform = 'translateX(0px)';
      };

      el.addEventListener('pointerup', endDrag);
      el.addEventListener('pointercancel', endDrag);
    }

    wireDragCard(document.getElementById('d12StdCard'), false);
    wireDragCard(document.getElementById('d12GfCard'), true);
  }

  document.addEventListener('DOMContentLoaded', init);
})();
