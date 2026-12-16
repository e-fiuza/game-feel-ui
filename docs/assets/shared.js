/* ==========================================================================
   game-feel-ui — Shared Theme, i18n, Clipboard & Procedural Web Audio Engine
   Zero external dependencies. Works on GitHub Pages and local file://.
   ========================================================================== */

(function () {
  'use strict';

  const reducedMotionQuery = window.matchMedia
    ? window.matchMedia('(prefers-reduced-motion: reduce)')
    : { matches: false };

  // ---------- 1. Procedural Web Audio Engine (0 KB assets) ----------
  class GameFeelAudio {
    constructor() {
      this.ctx = null;
      this.enabled = true;
      this.comboStep = 0;
      this.lastComboAt = 0;
    }

    getContext() {
      if (!this.enabled || typeof window === 'undefined') return null;
      if (!this.ctx) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return null;
        this.ctx = new AudioCtx();
      }
      if (this.ctx.state === 'suspended') {
        this.ctx.resume().catch(() => {});
      }
      return this.ctx;
    }

    setEnabled(val) {
      this.enabled = Boolean(val);
    }

    haptic(pattern) {
      if (!this.enabled || reducedMotionQuery.matches) return;
      if (navigator.vibrate) navigator.vibrate(pattern || 5);
    }

    click() {
      this.haptic(4);
      const ctx = this.getContext();
      if (!ctx) return;
      const t = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(1150, t);
      osc.frequency.exponentialRampToValueAtTime(190, t + 0.009);
      gain.gain.setValueAtTime(0.035, t);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.011);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.012);
    }

    pop(active) {
      this.haptic(6);
      const ctx = this.getContext();
      if (!ctx) return;
      const t = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(active ? 340 : 560, t);
      osc.frequency.exponentialRampToValueAtTime(active ? 680 : 300, t + 0.025);
      gain.gain.setValueAtTime(0.045, t);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.028);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.03);
    }

    combo() {
      this.haptic(5);
      const ctx = this.getContext();
      if (!ctx) return;
      const now = performance.now();
      this.comboStep = now - this.lastComboAt < 2200 ? Math.min(this.comboStep + 1, 10) : 0;
      this.lastComboAt = now;
      const freq = 330 * Math.pow(2, (this.comboStep * 2) / 12);
      const t = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, t);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.3, t + 0.025);
      gain.gain.setValueAtTime(0.05, t);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.03);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.032);
    }

    error() {
      this.haptic([20, 35, 20]);
      const ctx = this.getContext();
      if (!ctx) return;
      [0, 0.065].forEach((offset) => {
        const t = ctx.currentTime + offset;
        const osc = ctx.createOscillator();
        const filter = ctx.createBiquadFilter();
        const gain = ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(145, t);
        osc.frequency.linearRampToValueAtTime(62, t + 0.05);
        filter.type = 'lowpass';
        filter.frequency.setValueAtTime(380, t);
        gain.gain.setValueAtTime(0.045, t);
        gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.055);
        osc.connect(filter).connect(gain).connect(ctx.destination);
        osc.start(t);
        osc.stop(t + 0.06);
      });
    }

    chime() {
      this.haptic([8, 40, 14]);
      const ctx = this.getContext();
      if (!ctx) return;
      [523.25, 659.25, 783.99].forEach((freq, i) => {
        const t = ctx.currentTime + i * 0.055;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, t);
        gain.gain.setValueAtTime(0.04, t);
        gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.28);
        osc.connect(gain).connect(ctx.destination);
        osc.start(t);
        osc.stop(t + 0.3);
      });
    }
  }

  const audio = new GameFeelAudio();

  // ---------- 2. Theme Management (Light-First Default) ----------
  function getSavedTheme() {
    try {
      const saved = localStorage.getItem('gf:theme');
      if (saved === 'light' || saved === 'dark') return saved;
    } catch (e) {}
    return 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('gf:theme', theme);
    } catch (e) {}
    const btn = document.getElementById('themeToggle');
    if (btn) {
      btn.textContent = theme === 'light' ? 'Dark' : 'Light';
      btn.setAttribute('aria-pressed', String(theme === 'dark'));
    }
    window.dispatchEvent(new CustomEvent('gf:themechange', { detail: { theme } }));
  }

  // ---------- 3. Language (EN / PT-BR) using textContent ----------
  function getSavedLang() {
    try {
      const saved = localStorage.getItem('gf:lang');
      if (saved === 'en' || saved === 'pt') return saved;
    } catch (e) {}
    return 'en';
  }

  function applyLang(lang, dict) {
    if (!dict || !dict[lang]) return;
    document.documentElement.lang = lang === 'pt' ? 'pt-BR' : 'en';
    try {
      localStorage.setItem('gf:lang', lang);
    } catch (e) {}
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (dict[lang][key] !== undefined) {
        el.textContent = dict[lang][key];
      }
    });
    const btn = document.getElementById('langToggle');
    if (btn) {
      btn.textContent = lang === 'en' ? 'PT-BR' : 'EN';
    }
  }

  // ---------- 4. Copy Helper ----------
  function copyText(text, triggerBtn) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      audio.click();
      if (!triggerBtn) return;
      const prev = triggerBtn.textContent;
      triggerBtn.textContent = 'Copied';
      window.setTimeout(() => {
        triggerBtn.textContent = prev;
      }, 1200);
    }).catch(() => {});
  }

  // ---------- 5. Init Shared Controls ----------
  function initShared(i18nDict) {
    applyTheme(getSavedTheme());

    const themeBtn = document.getElementById('themeToggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', () => {
        audio.click();
        const cur = document.documentElement.getAttribute('data-theme') || 'light';
        applyTheme(cur === 'light' ? 'dark' : 'light');
      });
    }

    const soundBtn = document.getElementById('soundToggle');
    if (soundBtn) {
      soundBtn.addEventListener('click', () => {
        audio.setEnabled(!audio.enabled);
        soundBtn.textContent = audio.enabled ? 'SFX: On' : 'SFX: Off';
        soundBtn.setAttribute('aria-pressed', String(audio.enabled));
        if (audio.enabled) audio.click();
      });
    }

    if (i18nDict) {
      applyLang(getSavedLang(), i18nDict);
      const langBtn = document.getElementById('langToggle');
      if (langBtn) {
        langBtn.addEventListener('click', () => {
          audio.click();
          const cur = document.documentElement.lang === 'pt-BR' ? 'pt' : 'en';
          applyLang(cur === 'en' ? 'pt' : 'en', i18nDict);
        });
      }
    }

    document.querySelectorAll('[data-copy]').forEach((btn) => {
      btn.addEventListener('click', () => {
        copyText(btn.getAttribute('data-copy'), btn);
      });
    });
  }

  window.GameFeelShared = {
    audio,
    copyText,
    initShared,
    isReducedMotion: () => reducedMotionQuery.matches,
  };
})();
