/*
 * app.js - Generative 4-Scene ASCII Heart Animation + Synced Music & Code Panel
 * Faithfully mirrors heart.py at 60 FPS on HTML5 Canvas for Netlify hosting.
 */

(() => {
  "use strict";

  // -------------------------------------------------------------------------
  // Grid, Timing & Palette Constants
  // -------------------------------------------------------------------------
  const ROWS = 44;
  const COLS = 90;
  const CELLS = ROWS * COLS;
  const BPM = 72.0;

  const ASCII_RAMP = " .,:;-~=+*!i/\\|()[]{}?1txzcvunxrjfoO0#%@&MW$";
  const DECODE_POOL = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@#$%&*+=-:/~";

  const LOVE_PHRASES = [
    ["Ti amo", "Italian"],
    ["T'estimo", "Catalan"],
    ["Ami tomake bhalobashi", "Bengali"],
    ["Wo ai ni", "Mandarin"],
    ["S'agapo", "Greek"],
    ["Te amo", "Spanish"],
    ["Ek is lief vir jou", "Afrikaans"],
    ["Eg elska thig", "Icelandic"],
    ["Mahal kita", "Tagalog"],
    ["Seni seviyorum", "Turkish"],
    ["Te dua", "Albanian"],
    ["Je t'aime", "French"],
    ["Ich liebe dich", "German"],
    ["Aishiteru", "Japanese"],
    ["Saranghae", "Korean"],
    ["Eu te amo", "Portuguese"],
    ["Ik hou van jou", "Dutch"],
    ["Jag alskar dig", "Swedish"],
    ["Kocham cie", "Polish"],
    ["Ya lyublyu tebya", "Russian"],
    ["Te iubesc", "Romanian"],
    ["Miluji te", "Czech"],
    ["Szeretlek", "Hungarian"],
    ["Anh yeu em", "Vietnamese"],
    ["Aku cinta kamu", "Indonesian"],
    ["Nakupenda", "Swahili"],
    ["Jeg elsker deg", "Norwegian"],
    ["Volim te", "Croatian"],
    ["Main tumse pyar", "Urdu"],
    ["Uhibbuka", "Arabic"],
  ];

  // Deep Wine -> Crimson -> Ruby Rose -> Hot Pink -> Pastel Rose -> Blush White
  const PALETTE_STOPS = [
    [0.18, 0.02, 0.07],
    [0.52, 0.06, 0.20],
    [0.78, 0.13, 0.34],
    [0.95, 0.30, 0.52],
    [1.00, 0.56, 0.72],
    [1.00, 0.82, 0.89],
    [1.00, 0.97, 0.98],
  ];

  // Excerpt of heart.py for the live synced bottom code strip
  const CODE_SNIPPET = [
    [181, "# Scene 1: phrase (Matrix-decode 'I love / you' + shimmer sweep)"],
    [182, "def phrase(self, t: float, u: float) -> Dict:"],
    [183, "    lum = self.phrase_mask.copy()"],
    [184, "    p = smoothstep(u * 2.9 - (self.col_norm * 0.72 + self.rnd * 0.38))"],
    [185, "    flick = 0.85 + 0.15 * np.sin(t * 9.0 + self.rnd * 40.0)"],
    [186, "    sweep = np.exp(-((self.col_norm - (1.35 * u - 0.15)) ** 2) / 0.035)"],
    [187, "    glow = np.clip(lum * (p * flick * 0.95 + 0.55 * sweep * p), 0.0, 1.0)"],
    [188, "    rgb = palette_lookup(0.45 + 0.48 * glow + 0.25 * sweep * lum)"],
    [189, "    return Field(glow, rgb, decoded=float(p[lum > 0.18].mean()))"],
    [190, ""],
    [191, "# Scene 2: form (Swirling particle trails morphing into 3D heart)"],
    [192, "def form(self, t: float, u: float) -> Dict:"],
    [193, "    lum, rgb = np.zeros((44, 90)), np.zeros((44, 90, 3))"],
    [194, "    for lag, w in ((0.15, 0.22), (0.10, 0.42), (0.05, 0.72), (0.0, 1.0)):"],
    [195, "        e = smoothstep((u - lag - self.p_delay) / 0.66)"],
    [196, "        side = self.p_swirl * np.sin(math.pi * e)"],
    [197, "        pos = self.p_start + dp * e + perp * side"],
    [198, "        splat_particles(lum, rgb, pos, weight=w)"],
    [199, "    return blend_heart(lum, rgb, reveal=smoothstep((u - 0.52) / 0.40))"],
    [200, ""],
    [201, "# Scene 3: love (72 BPM heartbeat + 30 languages + glowing title)"],
    [202, "def love(self, t: float, u: float) -> Dict:"],
    [203, "    beat_val, _ = heartbeat(t, bpm=72)"],
    [204, "    title_alpha = smoothstep((u - 0.18) / 0.16)"],
    [205, "    lum, rgb = self._render_heart_layer(t, beat_val, glow_wave=0.0)"],
    [206, "    overlay_phrases(lum, rgb, self.placements, progress=u)"],
    [207, "    overlay_title(lum, rgb, self.title_mask, alpha=title_alpha)"],
    [208, "    return Field(lum, rgb, words=shown_words, languages=shown_langs)"],
    [209, ""],
    [210, "# Scene 4: finale (Full illumination + radial glow waves)"],
    [211, "def finale(self, t: float, u: float) -> Dict:"],
    [212, "    glow_wave = smoothstep(u * 2.4) * smoothstep((1.0 - u) * 5.0)"],
    [213, "    frame = self._compose_love(t, u, title_alpha=1.0, glow_wave=glow_wave)"],
    [214, "    if u > 0.90: frame.fade(smoothstep((1.0 - u) / 0.10))"],
    [215, "    return frame"],
    [216, ""],
    [217, "SCENES = ((phrase, 3.4), (form, 3.8), (love, 11.2), (finale, 7.0))"],
    [218, 'if __name__ == "__main__": run_live_window(SCENES)'],
  ];

  // -------------------------------------------------------------------------
  // Seeded PRNG & Math Helpers
  // -------------------------------------------------------------------------
  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function clamp(v, lo, hi) {
    return v < lo ? lo : v > hi ? hi : v;
  }

  function smoothstep(x) {
    const c = clamp(x, 0, 1);
    return c * c * (3 - 2 * c);
  }

  // Precomputed 256-entry RGB palette LUT for fast lookups
  const PAL_R = new Float32Array(256);
  const PAL_G = new Float32Array(256);
  const PAL_B = new Float32Array(256);
  for (let i = 0; i < 256; i++) {
    const v = (i / 255) * (PALETTE_STOPS.length - 1);
    const i0 = Math.floor(v);
    const i1 = Math.min(i0 + 1, PALETTE_STOPS.length - 1);
    const f = v - i0;
    PAL_R[i] = PALETTE_STOPS[i0][0] * (1 - f) + PALETTE_STOPS[i1][0] * f;
    PAL_G[i] = PALETTE_STOPS[i0][1] * (1 - f) + PALETTE_STOPS[i1][1] * f;
    PAL_B[i] = PALETTE_STOPS[i0][2] * (1 - f) + PALETTE_STOPS[i1][2] * f;
  }

  function heartbeat(t) {
    const period = 60.0 / BPM;
    const beatNum = Math.floor(t / period);
    const phi = (t % period) / period;
    const lub = Math.exp(-Math.pow((phi - 0.14) / 0.062, 2));
    const dub = 0.58 * Math.exp(-Math.pow((phi - 0.30) / 0.082, 2));
    return [Math.min(1.0, lub + dub), beatNum];
  }

  // -------------------------------------------------------------------------
  // Geometry Builders (Phrase Masks, Heart Field, Multilingual Placements)
  // -------------------------------------------------------------------------
  function buildPhraseMask(compact) {
    const sx = 8;
    const sy = 14;
    const w = COLS * sx;
    const h = ROWS * sy;
    const off = document.createElement("canvas");
    off.width = w;
    off.height = h;
    const g = off.getContext("2d");

    const fontSize = compact ? 130 : 178;
    const lineGap = compact ? 148 : 204;
    const yMid = h * 0.5 + (compact ? 6 : 8);

    g.fillStyle = "#000";
    g.fillRect(0, 0, w, h);
    g.font = `900 ${fontSize}px "Arial Black", "Segoe UI", Arial, sans-serif`;
    g.textAlign = "center";
    g.textBaseline = "middle";
    g.fillStyle = "#fff";
    g.strokeStyle = "#fff";
    g.lineWidth = compact ? 10 : 12;
    g.lineJoin = "round";

    g.strokeText("I love", w * 0.5, yMid - lineGap * 0.48);
    g.fillText("I love", w * 0.5, yMid - lineGap * 0.48);
    g.strokeText("you", w * 0.5, yMid + lineGap * 0.52);
    g.fillText("you", w * 0.5, yMid + lineGap * 0.52);

    const img = g.getImageData(0, 0, w, h).data;
    const mask = new Float32Array(CELLS);

    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        let sum = 0;
        const y0 = r * sy;
        const x0 = c * sx;
        for (let dy = 0; dy < sy; dy++) {
          let rowOff = ((y0 + dy) * w + x0) * 4;
          for (let dx = 0; dx < sx; dx++) {
            sum += img[rowOff];
            rowOff += 4;
          }
        }
        const avg = sum / (sx * sy * 255);
        mask[r * COLS + c] = clamp((avg - 0.14) / 0.56, 0, 1);
      }
    }
    return mask;
  }

  function boxBlur2D(src, radius) {
    const tmp = new Float32Array(CELLS);
    const dst = new Float32Array(CELLS);
    // Horizontal pass
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        let s = 0;
        let cnt = 0;
        for (let k = -radius; k <= radius; k++) {
          const cc = c + k;
          if (cc >= 0 && cc < COLS) {
            s += src[r * COLS + cc];
            cnt++;
          }
        }
        tmp[r * COLS + c] = s / cnt;
      }
    }
    // Vertical pass
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        let s = 0;
        let cnt = 0;
        for (let k = -radius; k <= radius; k++) {
          const rr = r + k;
          if (rr >= 0 && rr < ROWS) {
            s += tmp[rr * COLS + c];
            cnt++;
          }
        }
        dst[r * COLS + c] = s / cnt;
      }
    }
    return dst;
  }

  function buildHeartField() {
    const inside = new Uint8Array(CELLS);
    const depth = new Float32Array(CELLS);
    const z = new Float32Array(CELLS);
    const lum = new Float32Array(CELLS);
    const radial = new Float32Array(CELLS);
    const ynArr = new Float32Array(CELLS);

    for (let r = 0; r < ROWS; r++) {
      const yn = ((ROWS - 1) * 0.505 - r) / (ROWS * 0.415);
      for (let c = 0; c < COLS; c++) {
        const xn = (c - (COLS - 1) * 0.5) / (COLS * 0.375);
        const idx = r * COLS + c;
        ynArr[idx] = yn;
        radial[idx] = Math.hypot(xn, yn - 0.06);
        const a = xn * xn + yn * yn - 1.0;
        const f = a * a * a - xn * xn * yn * yn * yn;
        if (f <= 0.0) {
          inside[idx] = 1;
          const d = clamp(Math.pow(-f, 0.25) * 1.20, 0, 1);
          depth[idx] = d;
          z[idx] = Math.sqrt(Math.max(0, 1 - (1 - d) * (1 - d)));
        }
      }
    }

    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const idx = r * COLS + c;
        if (!inside[idx]) continue;
        const zl = c > 0 ? z[idx - 1] : 0;
        const zr = c < COLS - 1 ? z[idx + 1] : 0;
        const zu = r > 0 ? z[idx - COLS] : 0;
        const zd = r < ROWS - 1 ? z[idx + COLS] : 0;

        let nx = -(zr - zl) * 1.05;
        let ny = (zd - zu) * 1.05;
        let nz = 1.0;
        const nLen = Math.hypot(nx, ny, nz) + 1e-6;
        nx /= nLen;
        ny /= nLen;
        nz /= nLen;

        const dFront = Math.max(0, ny * 0.25 + nz * 0.97);
        const dLeft = Math.max(0, nx * -0.42 + ny * 0.52 + nz * 0.74);
        const dRight = Math.max(0, nx * 0.42 + ny * 0.52 + nz * 0.74);
        const dLobes = Math.max(dLeft, dRight);

        const rim =
          Math.exp(-Math.pow((depth[idx] - 0.16) / 0.14, 2)) *
          clamp(0.65 + 0.35 * ynArr[idx], 0.45, 1.05);

        lum[idx] = clamp(0.22 + 0.34 * dFront + 0.24 * dLobes + 0.34 * rim, 0.24, 1.0);
      }
    }

    return { inside, depth, lum, radial };
  }

  function planPlacements(heartInside, titleMask) {
    let minR = ROWS, maxR = 0, minC = COLS, maxC = 0;
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        if (titleMask[r * COLS + c] > 0.14) {
          if (r < minR) minR = r;
          if (r > maxR) maxR = r;
          if (c < minC) minC = c;
          if (c > maxC) maxC = c;
        }
      }
    }

    const occ = new Uint8Array(CELLS);
    for (let r = Math.max(0, minR - 2); r <= Math.min(ROWS - 1, maxR + 2); r++) {
      for (let c = Math.max(0, minC - 3); c <= Math.min(COLS - 1, maxC + 3); c++) {
        occ[r * COLS + c] = 1;
      }
    }

    const rand = mulberry32(2026);
    const zoneRows = [
      Array.from({ length: 18 }, (_, i) => 11 + i), // left cheek
      Array.from({ length: 18 }, (_, i) => 11 + i), // right cheek
      Array.from({ length: 10 }, (_, i) => 30 + i), // lower taper
      Array.from({ length: 8 }, (_, i) => 4 + i),   // upper lobes
    ];
    const allRows = Array.from({ length: ROWS - 7 }, (_, i) => 4 + i);
    const placements = [];

    LOVE_PHRASES.forEach(([text, lang], idx) => {
      const plen = text.length;
      const zone = idx % 4;
      const passes = [zoneRows[zone], allRows];

      for (let pIdx = 0; pIdx < passes.length; pIdx++) {
        const candidates = [];
        for (const r of passes[pIdx]) {
          for (let c = 3; c <= COLS - plen - 3; c++) {
            let inCnt = 0;
            for (let k = 0; k < plen; k++) {
              if (heartInside[r * COLS + c + k]) inCnt++;
            }
            if (inCnt / plen < 0.92) continue;

            let blocked = false;
            for (let cc = Math.max(0, c - 2); cc < Math.min(COLS, c + plen + 2); cc++) {
              if (occ[r * COLS + cc]) {
                blocked = true;
                break;
              }
            }
            if (blocked) continue;

            const centerC = c + plen * 0.5;
            let zoneBonus = 0;
            if (pIdx === 0) {
              if (zone === 0 && centerC > 34) continue;
              if (zone === 1 && centerC < 56) continue;
              zoneBonus = 1.0;
            }

            let aboveUsed = false;
            let belowUsed = false;
            for (let k = 0; k < plen; k++) {
              if (r > 0 && occ[(r - 1) * COLS + c + k]) aboveUsed = true;
              if (r < ROWS - 1 && occ[(r + 1) * COLS + c + k]) belowUsed = true;
            }
            const spacingScore = (aboveUsed ? 0 : 0.7) + (belowUsed ? 0 : 0.7);
            const score = zoneBonus + spacingScore + (rand() * 0.5 - 0.25);
            candidates.push([score, r, c]);
          }
        }

        if (candidates.length > 0) {
          candidates.sort((a, b) => b[0] - a[0]);
          const [, br, bc] = candidates[0];
          for (let cc = Math.max(0, bc - 2); cc < Math.min(COLS, bc + plen + 2); cc++) {
            occ[br * COLS + cc] = 1;
          }
          placements.push({
            text,
            lang,
            row: br,
            col: bc,
            words: text.split(" ").length,
            appearU: 0.02 + (idx / LOVE_PHRASES.length) * 0.84,
          });
          break;
        }
      }
    });

    return placements;
  }

  // -------------------------------------------------------------------------
  // Heart Engine (4 Scenes)
  // -------------------------------------------------------------------------
  class HeartEngine {
    constructor() {
      const rand = mulberry32(42);
      this.rnd = new Float32Array(CELLS);
      for (let i = 0; i < CELLS; i++) this.rnd[i] = rand();

      this.phraseMask = buildPhraseMask(false);
      this.titleMask = buildPhraseMask(true);
      this.heart = buildHeartField();
      this.placements = planPlacements(this.heart.inside, this.titleMask);

      // Clean carved border + soft halo behind centered "I love / you"
      this.titleCutout = new Uint8Array(CELLS);
      for (let r = 0; r < ROWS; r++) {
        for (let c = 0; c < COLS; c++) {
          if (this.titleMask[r * COLS + c] > 0.14) {
            for (let dr = -1; dr <= 1; dr++) {
              for (let dc = -1; dc <= 1; dc++) {
                const rr = r + dr;
                const cc = c + dc;
                if (rr >= 0 && rr < ROWS && cc >= 0 && cc < COLS) {
                  this.titleCutout[rr * COLS + cc] = 1;
                }
              }
            }
          }
        }
      }
      const blurred = boxBlur2D(boxBlur2D(this.titleMask, 2), 2);
      this.titleHalo = new Float32Array(CELLS);
      for (let i = 0; i < CELLS; i++) this.titleHalo[i] = clamp(blurred[i] * 2.4, 0, 1);

      // Rain columns for Scene 1
      this.rainSpeed = new Float32Array(COLS);
      this.rainPhase = new Float32Array(COLS);
      this.rainActive = new Uint8Array(COLS);
      for (let c = 0; c < COLS; c++) {
        this.rainSpeed[c] = 0.32 + rand() * 0.53;
        this.rainPhase[c] = rand();
        this.rainActive[c] = rand() < 0.48 ? 1 : 0;
      }

      // Particles for Scene 2 ('form')
      const srcPts = [];
      const dstPts = [];
      for (let r = 0; r < ROWS; r++) {
        for (let c = 0; c < COLS; c++) {
          if (this.phraseMask[r * COLS + c] > 0.18) srcPts.push([r, c]);
          if (this.heart.inside[r * COLS + c]) dstPts.push([r, c]);
        }
      }
      this.phraseLetterCount = srcPts.length;
      const n = Math.min(dstPts.length, Math.max(srcPts.length, 1050));
      this.pCount = n;

      // Fisher-Yates shuffle destination pool
      for (let i = dstPts.length - 1; i > 0; i--) {
        const j = Math.floor(rand() * (i + 1));
        const tmp = dstPts[i];
        dstPts[i] = dstPts[j];
        dstPts[j] = tmp;
      }

      this.pStartR = new Float32Array(n);
      this.pStartC = new Float32Array(n);
      this.pEndR = new Float32Array(n);
      this.pEndC = new Float32Array(n);
      this.pDelay = new Float32Array(n);
      this.pSwirl = new Float32Array(n);
      this.pColorBias = new Float32Array(n);

      for (let i = 0; i < n; i++) {
        const sp = srcPts[Math.floor(rand() * srcPts.length)];
        const dp = dstPts[i];
        this.pStartR[i] = sp[0];
        this.pStartC[i] = sp[1];
        this.pEndR[i] = dp[0];
        this.pEndC[i] = dp[1];
        this.pDelay[i] = rand() * 0.22;
        this.pSwirl[i] = (rand() < 0.5 ? -1 : 1) * (2.8 + rand() * 6.4);
        this.pColorBias[i] = 0.25 + rand() * 0.70;
      }

      // Reusable frame buffers
      this.lum = new Float32Array(CELLS);
      this.rBuf = new Float32Array(CELLS);
      this.gBuf = new Float32Array(CELLS);
      this.bBuf = new Float32Array(CELLS);
      this.chars = new Uint8Array(CELLS);

      this.scenes = [
        { name: "phrase", dur: 3.4, anchor: "def phrase(", fn: (t, u) => this.scenePhrase(t, u) },
        { name: "form", dur: 3.8, anchor: "def form(", fn: (t, u) => this.sceneForm(t, u) },
        { name: "love", dur: 11.2, anchor: "def love(", fn: (t, u) => this.sceneLove(t, u) },
        { name: "finale", dur: 7.0, anchor: "def finale(", fn: (t, u) => this.sceneFinale(t, u) },
      ];
      this.totalDuration = this.scenes.reduce((acc, s) => acc + s.dur, 0);
    }

    clearBuffers() {
      this.lum.fill(0);
      this.rBuf.fill(0);
      this.gBuf.fill(0);
      this.bBuf.fill(0);
      this.chars.fill(32);
    }

    charFromLum(l, rndVal, t, rate) {
      const shimmer = Math.sin(t * rate + rndVal * 55.0) * 0.055;
      const idx = clamp(Math.floor((l + shimmer) * (ASCII_RAMP.length - 1)), 0, ASCII_RAMP.length - 1);
      return ASCII_RAMP.charCodeAt(idx);
    }

    scenePhrase(t, u) {
      this.clearBuffers();
      const sweepX = 1.35 * u - 0.15;
      const rainFade = smoothstep(1.0 - u * 0.92) * 0.42;
      let decodedSum = 0;
      let decodedCnt = 0;
      let activeGlyphs = 0;
      const tStep = Math.floor(t * 24);

      for (let r = 0; r < ROWS; r++) {
        const rowNorm = r / (ROWS - 1);
        for (let c = 0; c < COLS; c++) {
          const idx = r * COLS + c;
          const colNorm = c / (COLS - 1);
          const m = this.phraseMask[idx];
          const rv = this.rnd[idx];

          const p = smoothstep(u * 2.9 - (colNorm * 0.72 + rv * 0.38));
          if (m > 0.18) {
            decodedSum += p;
            decodedCnt++;
          }

          const flick = 0.85 + 0.15 * Math.sin(t * 9.0 + rv * 40.0);
          const sweep = Math.exp(-Math.pow(colNorm - sweepX, 2) / 0.035);
          let glow = clamp(m * (p * flick * 0.95 + 0.55 * sweep * p), 0, 1);

          let rr = 0, gg = 0, bb = 0;
          if (glow > 0.01) {
            const ci = clamp(Math.floor((0.45 + 0.48 * glow + 0.25 * sweep * m) * 255), 0, 255);
            const gAmp = clamp(glow * 1.15, 0, 1);
            rr = PAL_R[ci] * gAmp;
            gg = PAL_G[ci] * gAmp;
            bb = PAL_B[ci] * gAmp;
          }

          // Subtle vertical pink ASCII rain behind letters
          if (rainFade > 0.01 && this.rainActive[c] && m < 0.4) {
            const head = (this.rainPhase[c] + t * this.rainSpeed[c]) % 1.0;
            const dist = (head - rowNorm + 1.0) % 1.0;
            const trail = Math.exp(-dist * 6.5) * rainFade * (1 - clamp(m * 2.5, 0, 1));
            if (trail > 0.02) {
              const rci = clamp(Math.floor((0.32 + trail * 1.2) * 255), 0, 255);
              rr = Math.min(1, rr + PAL_R[rci] * trail);
              gg = Math.min(1, gg + PAL_G[rci] * trail);
              bb = Math.min(1, bb + PAL_B[rci] * trail);
              if (trail > glow) glow = trail;
            }
          }

          if (glow > 0.05) {
            this.lum[idx] = glow;
            this.rBuf[idx] = rr;
            this.gBuf[idx] = gg;
            this.bBuf[idx] = bb;
            if (m > 0.18 && p < 0.94 && p > 0.03) {
              const pi = (Math.floor(rv * 997) + tStep) % DECODE_POOL.length;
              this.chars[idx] = DECODE_POOL.charCodeAt(pi);
            } else {
              this.chars[idx] = this.charFromLum(glow, rv, t, 6.0);
            }
            if (glow > 0.10) activeGlyphs++;
          }
        }
      }

      const decFrac = decodedCnt ? decodedSum / decodedCnt : 1.0;
      return {
        scene: "phrase",
        hud1: `letters ${this.phraseLetterCount}   decoded ${decFrac.toFixed(2)}`,
        hud2: `glyphs ${activeGlyphs.toLocaleString()}   scene phrase`,
      };
    }

    renderHeartLayer(t, beatVal, glowWave, scaleAlpha) {
      const waveR = (t * 0.62) % 1.85;
      for (let i = 0; i < CELLS; i++) {
        if (!this.heart.inside[i]) continue;
        const rad = this.heart.radial[i];
        const pulseRing =
          Math.exp(-Math.pow((rad - (0.30 + 0.85 * beatVal)) / 0.34, 2)) * beatVal * 0.22;
        const waveBoost =
          glowWave > 0
            ? Math.exp(-Math.pow((rad - waveR) / 0.22, 2)) * glowWave * 0.45
            : 0;
        const shimmer = 0.94 + 0.06 * Math.sin(t * 5.0 + this.rnd[i] * 35.0);
        const l = clamp(this.heart.lum[i] * shimmer + pulseRing + waveBoost, 0.22, 1.0);
        const ci = clamp(Math.floor((0.10 + 0.62 * l + 0.12 * beatVal + 0.26 * waveBoost) * 255), 0, 255);
        const amp = clamp(0.28 + l * 0.78, 0, 1) * scaleAlpha;

        const hl = l * scaleAlpha;
        if (hl > this.lum[i]) this.lum[i] = hl;
        const nr = PAL_R[ci] * amp;
        const ng = PAL_G[ci] * amp;
        const nb = PAL_B[ci] * amp;
        if (nr > this.rBuf[i]) this.rBuf[i] = nr;
        if (ng > this.gBuf[i]) this.gBuf[i] = ng;
        if (nb > this.bBuf[i]) this.bBuf[i] = nb;
      }
    }

    sceneForm(t, u) {
      this.clearBuffers();
      const lags = [
        [0.15, 0.22],
        [0.10, 0.42],
        [0.05, 0.72],
        [0.0, 1.0],
      ];
      let flyingCount = 0;

      for (const [lag, weight] of lags) {
        for (let i = 0; i < this.pCount; i++) {
          const e = smoothstep((u - lag - this.pDelay[i]) / 0.66);
          if (lag === 0.0 && e > 0.02 && e < 0.98) flyingCount++;

          const dr = this.pEndR[i] - this.pStartR[i];
          const dc = this.pEndC[i] - this.pStartC[i];
          const dist = Math.hypot(dr, dc) + 1e-6;
          const side = this.pSwirl[i] * Math.sin(Math.PI * e);

          const pr = Math.round(this.pStartR[i] + dr * e + (-dc / dist) * side * 0.55);
          const pc = Math.round(this.pStartC[i] + dc * e + (dr / dist) * side);
          if (pr < 0 || pr >= ROWS || pc < 0 || pc >= COLS) continue;

          const idx = pr * COLS + pc;
          const bright = clamp((0.62 + 0.38 * Math.sin(Math.PI * e)) * weight, 0, 1);
          const ci = clamp(Math.floor((this.pColorBias[i] * 0.6 + 0.4 * weight) * 255), 0, 255);

          if (bright > this.lum[idx]) this.lum[idx] = bright;
          const rr = PAL_R[ci] * bright;
          const gg = PAL_G[ci] * bright;
          const bb = PAL_B[ci] * bright;
          if (rr > this.rBuf[idx]) this.rBuf[idx] = rr;
          if (gg > this.gBuf[idx]) this.gBuf[idx] = gg;
          if (bb > this.bBuf[idx]) this.bBuf[idx] = bb;
        }
      }

      const heartReveal = smoothstep((u - 0.52) / 0.40);
      const [beatVal, beatNum] = heartbeat(t);
      if (heartReveal > 0) {
        this.renderHeartLayer(t, beatVal * heartReveal, 0, heartReveal);
      }

      let activeGlyphs = 0;
      for (let i = 0; i < CELLS; i++) {
        if (this.lum[i] > 0.05) {
          this.chars[i] = this.charFromLum(this.lum[i], this.rnd[i], t, 8.0);
          if (this.lum[i] > 0.10) activeGlyphs++;
        }
      }

      return {
        scene: "form",
        hud1: `flying ${flyingCount}   letters ${this.phraseLetterCount}   beat ${heartReveal > 0.5 ? beatNum : 0}`,
        hud2: `glyphs ${activeGlyphs.toLocaleString()}   scene form`,
      };
    }

    composeLove(t, titleAlpha, phraseProgress, glowWave, sceneName) {
      this.clearBuffers();
      const [beatVal] = heartbeat(t);
      this.renderHeartLayer(t, beatVal, glowWave, 1.0);

      for (let i = 0; i < CELLS; i++) {
        if (this.lum[i] > 0.05) {
          this.chars[i] = this.charFromLum(this.lum[i], this.rnd[i], t, 4.5);
        }
      }

      // Carve clean dark halo behind centered "I love / you"
      if (titleAlpha > 0.01) {
        for (let i = 0; i < CELLS; i++) {
          const dim = 1.0 - 0.88 * this.titleHalo[i] * titleAlpha;
          this.lum[i] *= dim;
          this.rBuf[i] *= dim;
          this.gBuf[i] *= dim;
          this.bBuf[i] *= dim;

          if (titleAlpha > 0.35 && this.titleCutout[i] && this.titleMask[i] <= 0.14) {
            this.chars[i] = 32;
            const cut = 1.0 - 0.85 * titleAlpha;
            this.rBuf[i] *= cut;
            this.gBuf[i] *= cut;
            this.bBuf[i] *= cut;
          }
        }
      }

      // Overlay multilingual "I love you" phrases
      let shownWords = 0;
      let shownLangs = 0;
      for (const item of this.placements) {
        if (phraseProgress < item.appearU) continue;
        const localP = Math.min(1.0, (phraseProgress - item.appearU) / 0.045);
        const text = item.text;
        const nChars = Math.max(1, Math.ceil(localP * text.length));
        shownLangs++;
        shownWords += item.words;

        const r = item.row;
        const c0 = item.col;
        if (c0 - 1 >= 0) {
          const li = r * COLS + c0 - 1;
          this.chars[li] = 32;
          this.rBuf[li] = this.gBuf[li] = this.bBuf[li] = 0;
        }
        if (c0 + text.length < COLS) {
          const ri = r * COLS + c0 + text.length;
          this.chars[ri] = 32;
          this.rBuf[ri] = this.gBuf[ri] = this.bBuf[ri] = 0;
        }

        for (let k = 0; k < nChars; k++) {
          const ch = text[k];
          const idx = r * COLS + c0 + k;
          if (ch === " ") {
            this.chars[idx] = 32;
            this.lum[idx] = 0;
            this.rBuf[idx] = this.gBuf[idx] = this.bBuf[idx] = 0;
            continue;
          }
          this.chars[idx] = ch.charCodeAt(0);
          const isTip = k === nChars - 1 && localP < 1.0;
          const bright = isTip ? 1.0 : Math.min(1.0, 0.90 + 0.10 * beatVal + 0.08 * glowWave);
          this.lum[idx] = bright;
          this.rBuf[idx] = bright;
          this.gBuf[idx] = (isTip ? 1.0 : 0.91) * bright;
          this.bBuf[idx] = (isTip ? 1.0 : 0.95) * bright;
        }
      }

      // Overlay brilliant centered "I love / you" title
      if (titleAlpha > 0.01) {
        const pulseT = 0.94 + 0.06 * beatVal;
        for (let i = 0; i < CELLS; i++) {
          const tm = this.titleMask[i] * titleAlpha;
          if (tm <= 0.14) continue;
          const tLum = clamp(tm * pulseT, 0, 1);
          const amp = clamp(0.35 + 0.65 * tLum, 0, 1) * titleAlpha;
          this.lum[i] = Math.max(this.lum[i], tLum);
          this.rBuf[i] = clamp(1.0 * amp, 0, 1);
          this.gBuf[i] = clamp((0.82 + 0.17 * tLum) * amp, 0, 1);
          this.bBuf[i] = clamp((0.88 + 0.11 * tLum) * amp, 0, 1);
          this.chars[i] = this.charFromLum(clamp(0.84 + 0.16 * tLum, 0, 1), this.rnd[i], t, 3.0);
        }
      }

      let activeGlyphs = 0;
      for (let i = 0; i < CELLS; i++) {
        if (this.lum[i] > 0.10) activeGlyphs++;
      }

      return {
        scene: sceneName,
        hud1: `words ${shownWords}   languages ${shownLangs}   bpm ${Math.round(BPM)}`,
        hud2: `glyphs ${activeGlyphs.toLocaleString()}   scene ${sceneName}`,
      };
    }

    sceneLove(t, u) {
      const titleAlpha = smoothstep((u - 0.18) / 0.16);
      return this.composeLove(t, titleAlpha, u, 0.0, "love");
    }

    sceneFinale(t, u) {
      const glowWave = smoothstep(u * 2.4) * smoothstep((1.0 - u) * 5.0);
      const res = this.composeLove(t, 1.0, 1.0, glowWave, "finale");
      if (u > 0.90) {
        const fade = smoothstep((1.0 - u) / 0.10);
        for (let i = 0; i < CELLS; i++) {
          this.lum[i] *= fade;
          this.rBuf[i] *= fade;
          this.gBuf[i] *= fade;
          this.bBuf[i] *= fade;
        }
      }
      return res;
    }

    evaluate(t) {
      const tLoop = t % this.totalDuration;
      let acc = 0;
      for (const s of this.scenes) {
        if (tLoop < acc + s.dur) {
          const u = (tLoop - acc) / s.dur;
          return { info: s.fn(t, u), anchor: s.anchor };
        }
        acc += s.dur;
      }
      const last = this.scenes[this.scenes.length - 1];
      return { info: last.fn(t, 1.0), anchor: last.anchor };
    }
  }

  // -------------------------------------------------------------------------
  // Canvas Renderer with Multi-Layer Neon Bloom + Synced Code Strip
  // -------------------------------------------------------------------------
  const canvas = document.getElementById("heartCanvas");
  const ctx = canvas.getContext("2d");

  const CELL_W = 10;
  const CELL_H = 17;
  const PAD_X = 30;
  const PAD_TOP = 28;
  const GRID_W = COLS * CELL_W; // 900
  const GRID_H = ROWS * CELL_H; // 748
  const CANVAS_W = GRID_W + PAD_X * 2; // 960
  const HUD_H = 90;
  const CODE_H = 290;

  // Offscreen canvases for crisp ASCII + GPU-blurred bloom
  const gridCanvas = document.createElement("canvas");
  gridCanvas.width = GRID_W;
  gridCanvas.height = GRID_H;
  const gridCtx = gridCanvas.getContext("2d");

  const glowCanvas = document.createElement("canvas");
  glowCanvas.width = GRID_W / 2;
  glowCanvas.height = GRID_H / 2;
  const glowCtx = glowCanvas.getContext("2d");

  let showCode = true;
  let scrollLine = 0;

  function syncCanvasSize() {
    canvas.width = CANVAS_W;
    canvas.height = PAD_TOP + GRID_H + HUD_H + (showCode ? CODE_H : 0) + 16;
  }
  syncCanvasSize();

  function drawFrame(engine, info, anchor) {
    // 1. Render 44x90 ASCII grid onto offscreen canvas
    gridCtx.fillStyle = "#000000";
    gridCtx.fillRect(0, 0, GRID_W, GRID_H);
    gridCtx.font = '600 14px "JetBrains Mono", "Cascadia Mono", Consolas, monospace';
    gridCtx.textAlign = "center";
    gridCtx.textBaseline = "middle";

    for (let r = 0; r < ROWS; r++) {
      const y = r * CELL_H + CELL_H * 0.52;
      for (let c = 0; c < COLS; c++) {
        const idx = r * COLS + c;
        const ch = engine.chars[idx];
        if (ch <= 32 || engine.lum[idx] < 0.04) continue;
        const rv = (engine.rBuf[idx] * 255) | 0;
        const gv = (engine.gBuf[idx] * 255) | 0;
        const bv = (engine.bBuf[idx] * 255) | 0;
        gridCtx.fillStyle = `rgb(${rv},${gv},${bv})`;
        gridCtx.fillText(String.fromCharCode(ch), c * CELL_W + CELL_W * 0.5, y);
      }
    }

    // 2. Clear main canvas & composite multi-scale neon bloom
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Downsample grid into glowCanvas for soft fast bloom
    glowCtx.clearRect(0, 0, glowCanvas.width, glowCanvas.height);
    glowCtx.drawImage(gridCanvas, 0, 0, glowCanvas.width, glowCanvas.height);

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    // Wide outer neon aura
    ctx.filter = "blur(14px)";
    ctx.globalAlpha = 0.65;
    ctx.drawImage(glowCanvas, PAD_X, PAD_TOP, GRID_W, GRID_H);
    // Tight inner glow
    ctx.filter = "blur(4px)";
    ctx.globalAlpha = 0.72;
    ctx.drawImage(glowCanvas, PAD_X, PAD_TOP, GRID_W, GRID_H);
    // Crisp foreground ASCII glyphs
    ctx.filter = "none";
    ctx.globalAlpha = 1.0;
    ctx.drawImage(gridCanvas, PAD_X, PAD_TOP);
    ctx.restore();

    // 3. Draw Telemetry HUD
    const hudTop = PAD_TOP + GRID_H + 14;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.font = '400 13px "JetBrains Mono", "Cascadia Mono", Consolas, monospace';
    ctx.fillStyle = "#b68698";
    ctx.fillText("heart.py · 2026", PAD_X + 6, hudTop);

    ctx.font = '400 15px "JetBrains Mono", "Cascadia Mono", Consolas, monospace';
    ctx.fillStyle = "#dacad2";
    ctx.fillText(info.hud1, PAD_X + 6, hudTop + 24);

    ctx.fillStyle = "#aa94a0";
    ctx.fillText(info.hud2, PAD_X + 6, hudTop + 48);

    // 4. Draw Synced Scrolling Code Panel
    if (showCode) {
      drawCodePanel(hudTop + HUD_H - 8, anchor);
    }
  }

  function drawCodePanel(topY, anchor) {
    // Divider & tab bar
    ctx.strokeStyle = "#2e1822";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PAD_X, topY);
    ctx.lineTo(CANVAS_W - PAD_X, topY);
    ctx.stroke();

    ctx.font = '600 13px "JetBrains Mono", "Cascadia Mono", Consolas, monospace';
    ctx.fillStyle = "#f0608a";
    ctx.fillText("py", PAD_X + 6, topY + 10);
    ctx.fillStyle = "#d2c6cc";
    ctx.fillText("heart.py", PAD_X + 32, topY + 10);

    // Find target scroll row for active scene function
    let targetIdx = 0;
    for (let i = 0; i < CODE_SNIPPET.length; i++) {
      if (CODE_SNIPPET[i][1].trim().startsWith(anchor)) {
        targetIdx = Math.max(0, i - 1);
        break;
      }
    }
    scrollLine += (targetIdx - scrollLine) * 0.12;
    const startIdx = Math.min(Math.max(0, Math.round(scrollLine)), Math.max(0, CODE_SNIPPET.length - 12));

    const visible = 12;
    const lineH = 20;
    const codeTop = topY + 36;
    const keywords = ["def ", "return ", "for ", "if "];

    ctx.font = '400 13px "JetBrains Mono", "Cascadia Mono", Consolas, monospace';
    for (let i = 0; i < visible; i++) {
      const item = CODE_SNIPPET[startIdx + i];
      if (!item) break;
      const [lineNum, text] = item;
      const y = codeTop + i * lineH;
      const trimmed = text.trim();
      const isActive = trimmed.startsWith(anchor);

      if (isActive) {
        ctx.fillStyle = "rgba(240, 70, 128, 0.16)";
        ctx.fillRect(PAD_X, y - 2, CANVAS_W - PAD_X * 2, lineH - 1);
      }

      ctx.fillStyle = "#664856";
      ctx.fillText(String(lineNum).padStart(3, " "), PAD_X + 6, y);

      if (trimmed.startsWith("#")) {
        ctx.fillStyle = "#78626e";
      } else if (keywords.some((kw) => trimmed.startsWith(kw))) {
        ctx.fillStyle = isActive ? "#ff8cb2" : "#e17698";
      } else {
        ctx.fillStyle = "#cabec6";
      }
      ctx.fillText(text, PAD_X + 46, y);
    }
  }

  // -------------------------------------------------------------------------
  // Playback, Music & Interactive Controls
  // -------------------------------------------------------------------------
  const engine = new HeartEngine();
  const bgMusic = document.getElementById("bgMusic");
  const startOverlay = document.getElementById("startOverlay");
  const btnPlay = document.getElementById("btnPlay");
  const btnMute = document.getElementById("btnMute");
  const btnRestart = document.getElementById("btnRestart");
  const btnCode = document.getElementById("btnCode");

  let started = false;
  let paused = false;
  let simTime = 0;
  let lastWall = performance.now();

  function updateButtons() {
    btnPlay.textContent = paused ? "▶ Play" : "⏸ Pause";
    btnMute.textContent = bgMusic.muted ? "🔇 Muted" : "🔊 Music";
    btnCode.classList.toggle("active", showCode);
  }

  function startExperience() {
    if (!started) {
      started = true;
      simTime = 0;
      lastWall = performance.now();
      startOverlay.classList.add("hidden");
    }
    paused = false;
    bgMusic.volume = 0.85;
    bgMusic.play().catch(() => {
      // Browser blocked audio until explicit click; button stays available
    });
    updateButtons();
  }

  function togglePlay() {
    if (!started) {
      startExperience();
      return;
    }
    paused = !paused;
    if (paused) {
      bgMusic.pause();
    } else {
      bgMusic.play().catch(() => {});
    }
    updateButtons();
  }

  function toggleMute() {
    bgMusic.muted = !bgMusic.muted;
    if (!bgMusic.muted && !paused && started) {
      bgMusic.play().catch(() => {});
    }
    updateButtons();
  }

  function restartAll() {
    if (!started) {
      startExperience();
      return;
    }
    simTime = 0;
    bgMusic.currentTime = 0;
    paused = false;
    bgMusic.play().catch(() => {});
    updateButtons();
  }

  function toggleCode() {
    showCode = !showCode;
    syncCanvasSize();
    updateButtons();
  }

  startOverlay.addEventListener("click", startExperience);
  startOverlay.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      startExperience();
    }
  });

  btnPlay.addEventListener("click", togglePlay);
  btnMute.addEventListener("click", toggleMute);
  btnRestart.addEventListener("click", restartAll);
  btnCode.addEventListener("click", toggleCode);

  window.addEventListener("keydown", (e) => {
    if (e.key === " ") {
      e.preventDefault();
      togglePlay();
    } else if (e.key === "r" || e.key === "R") {
      restartAll();
    } else if (e.key === "m" || e.key === "M") {
      toggleMute();
    } else if (e.key === "c" || e.key === "C") {
      toggleCode();
    }
  });

  // Render subtle preview frame behind overlay, then animate smoothly at 60 FPS
  function tick(now) {
    const dt = Math.min(0.05, (now - lastWall) / 1000);
    lastWall = now;

    if (started && !paused) {
      simTime += dt;
    } else if (!started) {
      // Gently pulse the finale heart behind the blurred start screen
      simTime = 20.5 + ((now / 1000) % 4.0);
    }

    const { info, anchor } = engine.evaluate(simTime);
    drawFrame(engine, info, anchor);
    requestAnimationFrame(tick);
  }

  updateButtons();
  requestAnimationFrame(tick);
})();
