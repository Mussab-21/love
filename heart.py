#!/usr/bin/env python3
"""
heart.py - Generative ASCII Art Heart Animation
================================================
A 4-scene generative ASCII art animation inspired by viral Python ASCII heart reels:
  1. phrase  : Matrix-style decoding "I love / you" with diagonal shimmer sweep & faint rain
  2. form    : Swirling multi-trail particle morph assembling a 3D-shaded ASCII heart
  3. love    : 72 BPM beating heart with 30 multilingual "I love you" phrases & glowing title
  4. finale  : Full illuminated heart with radial glow waves and seamless loop

Controls (live window):
  Space      : Pause / Resume
  R          : Restart from Scene 1
  C          : Toggle live synced code panel
  S          : Save current frame as PNG
  Q / Esc    : Quit

CLI Options:
  python heart.py                         # Launch live glowing window
  python heart.py --export heart.mp4      # Render HD MP4 video ready for WhatsApp/Reels
  python heart.py --fps 30 --no-code      # Custom FPS or hide bottom code view
  python heart.py --terminal              # Pure 24-bit ANSI true-color terminal animation
  python heart.py --author "@yourhandle"  # Custom signature in the telemetry HUD
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------------------
# Grid & Timing Constants
# ---------------------------------------------------------------------------
ROWS = 44
COLS = 90
BPM = 72.0

# Delicate-to-dense ASCII luminance ramp for rich 3D surface texture
ASCII_RAMP = " .,:;-~=+*!i/\\|()[]{}?1txzcvunxrjfoO0#%@&MW$"
DECODE_POOL = list("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@#$%&*+=-:/~")

# Multilingual "I love you" phrases (30 languages)
LOVE_PHRASES: List[Tuple[str, str]] = [
    ("Ti amo", "Italian"),
    ("T'estimo", "Catalan"),
    ("Ami tomake bhalobashi", "Bengali"),
    ("Wo ai ni", "Mandarin"),
    ("S'agapo", "Greek"),
    ("Te amo", "Spanish"),
    ("Ek is lief vir jou", "Afrikaans"),
    ("Eg elska thig", "Icelandic"),
    ("Mahal kita", "Tagalog"),
    ("Seni seviyorum", "Turkish"),
    ("Te dua", "Albanian"),
    ("Je t'aime", "French"),
    ("Ich liebe dich", "German"),
    ("Aishiteru", "Japanese"),
    ("Saranghae", "Korean"),
    ("Eu te amo", "Portuguese"),
    ("Ik hou van jou", "Dutch"),
    ("Jag alskar dig", "Swedish"),
    ("Kocham cie", "Polish"),
    ("Ya lyublyu tebya", "Russian"),
    ("Te iubesc", "Romanian"),
    ("Miluji te", "Czech"),
    ("Szeretlek", "Hungarian"),
    ("Anh yeu em", "Vietnamese"),
    ("Aku cinta kamu", "Indonesian"),
    ("Nakupenda", "Swahili"),
    ("Jeg elsker deg", "Norwegian"),
    ("Volim te", "Croatian"),
    ("Main tumse pyar", "Urdu"),
    ("Uhibbuka", "Arabic"),
]

# Deep Crimson -> Ruby -> Hot Rose -> Soft Pink -> Luminous Blush White (RGB, 0..1)
PALETTE_STOPS = np.array(
    [
        [0.18, 0.02, 0.07],  # deep wine
        [0.52, 0.06, 0.20],  # rich crimson
        [0.78, 0.13, 0.34],  # vivid ruby rose
        [0.95, 0.30, 0.52],  # hot pink-rose
        [1.00, 0.56, 0.72],  # bright pastel rose
        [1.00, 0.82, 0.89],  # soft blush
        [1.00, 0.97, 0.98],  # glowing warm white
    ],
    dtype=np.float32,
)


def smoothstep(x: np.ndarray | float) -> np.ndarray | float:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def palette_lookup(val: np.ndarray) -> np.ndarray:
    """Vectorized smooth lookup into the crimson-rose-white palette."""
    v = np.clip(val, 0.0, 1.0) * (len(PALETTE_STOPS) - 1)
    idx0 = np.floor(v).astype(np.int32)
    idx1 = np.minimum(idx0 + 1, len(PALETTE_STOPS) - 1)
    frac = (v - idx0)[..., None]
    return PALETTE_STOPS[idx0] * (1.0 - frac) + PALETTE_STOPS[idx1] * frac


def heartbeat(t: float, bpm: float = BPM) -> Tuple[float, int]:
    """Realistic double-peak systolic/diastolic (lub-dub) heartbeat curve."""
    period = 60.0 / bpm
    beat_num = int(t / period)
    phi = (t % period) / period
    lub = math.exp(-((phi - 0.14) / 0.062) ** 2)
    dub = 0.58 * math.exp(-((phi - 0.30) / 0.082) ** 2)
    return min(1.0, lub + dub), beat_num


# ---------------------------------------------------------------------------
# Font & Geometry Precomputation
# ---------------------------------------------------------------------------
def find_font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont:
    font_dirs = [
        Path(r"C:\Windows\Fonts"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/System/Library/Fonts"),
    ]
    for name in candidates:
        for d in font_dirs:
            p = d / name
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size=size)
                except OSError:
                    pass
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def build_phrase_mask(compact: bool = False) -> np.ndarray:
    """
    Rasterize chunky, high-impact centered 'I love' / 'you' onto a (ROWS, COLS) float mask.
    compact=False: full-width hero typography for Scene 1 ('phrase').
    compact=True : neatly framed center title inside the heart for Scenes 3 & 4.
    """
    scale_x, scale_y = 8, 14
    w, h = COLS * scale_x, ROWS * scale_y
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)

    font_size = 132 if compact else 180
    stroke_w = 5 if compact else 6
    line_gap = 34 if compact else 46
    y_shift = -4 if compact else -10

    font = find_font(["arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"], size=font_size)
    lines = ["I love", "you"]
    bboxes = [draw.textbbox((0, 0), ln, font=font, stroke_width=stroke_w) for ln in lines]
    heights = [bb[3] - bb[1] for bb in bboxes]
    total_h = sum(heights) + line_gap
    y_cursor = (h - total_h) // 2 + y_shift

    for ln, bb, lh in zip(lines, bboxes, heights):
        lw = bb[2] - bb[0]
        x = (w - lw) // 2 - bb[0]
        y = y_cursor - bb[1]
        draw.text((x, y), ln, fill=255, font=font, stroke_width=stroke_w, stroke_fill=255)
        y_cursor += lh + line_gap

    arr = np.asarray(img, dtype=np.float32) / 255.0
    grid = arr.reshape(ROWS, scale_y, COLS, scale_x).mean(axis=(1, 3))
    grid = np.clip((grid - 0.14) / 0.56, 0.0, 1.0)
    return grid.astype(np.float32)


def build_heart_field() -> Dict[str, np.ndarray]:
    """Compute crisp, plump 3D-shaded implicit heart geometry on the (ROWS, COLS) grid."""
    yy, xx = np.mgrid[0:ROWS, 0:COLS].astype(np.float32)
    # Proportions matching the full, lush heart silhouette in the reel
    xn = (xx - (COLS - 1) * 0.5) / (COLS * 0.375)
    yn = ((ROWS - 1) * 0.505 - yy) / (ROWS * 0.415)

    # Classic algebraic heart: (x^2 + y^2 - 1)^3 - x^2 y^3 <= 0
    f = (xn * xn + yn * yn - 1.0) ** 3 - (xn * xn) * (yn ** 3)
    inside = f <= 0.0

    # Smooth interior depth [0 at boundary -> 1 at core]
    depth = np.zeros_like(f)
    neg_f = np.maximum(0.0, -f)
    depth[inside] = np.clip(np.power(neg_f[inside], 0.25) * 1.20, 0.0, 1.0)

    # 3D puffed pillow profile z = sqrt(1 - (1 - depth)^2)
    z = np.sqrt(np.clip(1.0 - (1.0 - depth) ** 2, 0.0, 1.0))

    # Surface normals via finite differences
    dz_dy, dz_dx = np.gradient(z)
    nx = -dz_dx * 2.1
    ny = dz_dy * 2.1
    nz = np.ones_like(z)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= norm_len
    ny /= norm_len
    nz /= norm_len

    # Balanced front + dual top-lobe lighting so BOTH top lobes and lower V-tip glow vibrantly
    l_front = np.array([0.0, 0.25, 0.97], dtype=np.float32)
    l_left = np.array([-0.42, 0.52, 0.74], dtype=np.float32)
    l_right = np.array([0.42, 0.52, 0.74], dtype=np.float32)

    d_front = np.clip(nx * l_front[0] + ny * l_front[1] + nz * l_front[2], 0.0, 1.0)
    d_lobes = np.maximum(
        np.clip(nx * l_left[0] + ny * l_left[1] + nz * l_left[2], 0.0, 1.0),
        np.clip(nx * l_right[0] + ny * l_right[1] + nz * l_right[2], 0.0, 1.0),
    )

    # Luminous contour rim around the entire heart outline (extra bright on upper lobes)
    rim = np.exp(-((depth - 0.16) / 0.14) ** 2) * np.clip(0.65 + 0.35 * yn, 0.45, 1.05)

    # Keep the entire heart textured and legible with rich tonal range (0.24 .. 1.0)
    lum = np.where(
        inside,
        np.clip(0.22 + 0.34 * d_front + 0.24 * d_lobes + 0.34 * rim, 0.24, 1.0),
        0.0,
    ).astype(np.float32)

    radial = np.sqrt(xn * xn + (yn - 0.06) ** 2).astype(np.float32)

    return {
        "xn": xn,
        "yn": yn,
        "f": f,
        "inside": inside,
        "depth": depth,
        "lum": lum,
        "radial": radial,
    }


def plan_phrase_placements(
    heart_inside: np.ndarray,
    title_mask: np.ndarray,
) -> List[Dict]:
    """
    Distribute multilingual 'I love you' phrases symmetrically around the compact
    centered 'I love / you' title (left cheek, right cheek, upper lobes, and lower taper)
    without ever colliding with the title or each other.
    """
    ys, xs = np.where(title_mask > 0.14)
    cy_min, cy_max = int(ys.min()) - 2, int(ys.max()) + 2
    cx_min, cx_max = int(xs.min()) - 3, int(xs.max()) + 3

    occupied = np.zeros((ROWS, COLS), dtype=bool)
    occupied[max(0, cy_min) : min(ROWS, cy_max + 1), max(0, cx_min) : min(COLS, cx_max + 1)] = True
    rng = np.random.default_rng(2026)

    # Balanced zone targets: cycle through left cheek, right cheek, bottom, top lobes
    zone_rows = [
        list(range(11, 29)),  # left cheek
        list(range(11, 29)),  # right cheek
        list(range(30, 40)),  # lower taper
        list(range(4, 12)),   # upper lobes
    ]

    placements: List[Dict] = []

    for idx, (text, lang) in enumerate(LOVE_PHRASES):
        plen = len(text)
        zone = idx % 4
        # Try preferred zone first, then fall back to whole heart
        row_passes = [zone_rows[zone], list(range(4, ROWS - 3))]
        placed = False

        for pass_i, row_list in enumerate(row_passes):
            candidates: List[Tuple[float, int, int]] = []
            for r in row_list:
                for c in range(3, COLS - plen - 3):
                    # Entire phrase + 1-cell margin must sit cleanly inside the heart
                    if heart_inside[r, c : c + plen].mean() < 0.92:
                        continue
                    # Strict non-overlap with generous horizontal breathing room (2 cells)
                    if occupied[r, max(0, c - 2) : min(COLS, c + plen + 2)].any():
                        continue
                    # Enforce left/right cheek preference on first pass
                    center_c = c + plen * 0.5
                    zone_bonus = 0.0
                    if pass_i == 0:
                        if zone == 0 and center_c > 34:
                            continue
                        if zone == 1 and center_c < 56:
                            continue
                        zone_bonus = 1.0

                    # Prefer leaving an open row above/below so stacked lines read effortlessly
                    above_used = occupied[max(0, r - 1), c : c + plen].any()
                    below_used = occupied[min(ROWS - 1, r + 1), c : c + plen].any()
                    spacing_score = 0.0
                    if not above_used:
                        spacing_score += 0.7
                    if not below_used:
                        spacing_score += 0.7

                    score = zone_bonus + spacing_score + float(rng.uniform(-0.25, 0.25))
                    candidates.append((score, r, c))

            if candidates:
                candidates.sort(key=lambda item: item[0], reverse=True)
                _, best_r, best_c = candidates[0]
                occupied[best_r, max(0, best_c - 2) : min(COLS, best_c + plen + 2)] = True
                placements.append(
                    {
                        "text": text,
                        "lang": lang,
                        "row": best_r,
                        "col": best_c,
                        "words": len(text.split()),
                        "appear_u": 0.02 + (idx / max(1, len(LOVE_PHRASES))) * 0.84,
                    }
                )
                placed = True
                break

        if not placed:
            continue

    return placements


# ---------------------------------------------------------------------------
# Core Scene Engine (44x90 ASCII Luminance, Color, Glyph Grid)
# ---------------------------------------------------------------------------
class HeartEngine:
    def __init__(self, author: str = "heart.py · 2026") -> None:
        self.author = author
        self.rng = np.random.default_rng(42)
        self.rnd = self.rng.random((ROWS, COLS)).astype(np.float32)
        self.col_norm = np.broadcast_to(np.linspace(0.0, 1.0, COLS, dtype=np.float32), (ROWS, COLS))
        self.row_norm = np.broadcast_to(np.linspace(0.0, 1.0, ROWS, dtype=np.float32)[:, None], (ROWS, COLS))

        self.phrase_mask = build_phrase_mask(compact=False)
        self.title_mask = build_phrase_mask(compact=True)
        self.heart = build_heart_field()
        self.placements = plan_phrase_placements(self.heart["inside"], self.title_mask)

        # Clean carved dark border + soft halo behind centered "I love / you" so title pops!
        title_bin = (self.title_mask > 0.14).astype(np.uint8)
        self.title_cutout = cv2.dilate(title_bin, np.ones((3, 3), dtype=np.uint8), iterations=1) > 0
        k = cv2.GaussianBlur(self.title_mask, (11, 11), 2.4)
        self.title_halo = np.clip(k * 2.4, 0.0, 1.0)

        # Precompute ASCII lookup arrays
        self.ramp_arr = np.frombuffer(ASCII_RAMP.encode("ascii"), dtype=np.uint8)
        self.pool_arr = np.frombuffer("".join(DECODE_POOL).encode("ascii"), dtype=np.uint8)

        # Precompute particle morph mapping: phrase cells -> heart cells
        self._init_particles()

        # Background faint vertical rain columns for Scene 1
        self.rain_speed = self.rng.uniform(0.32, 0.85, size=COLS).astype(np.float32)
        self.rain_phase = self.rng.uniform(0.0, 1.0, size=COLS).astype(np.float32)
        self.rain_active = self.rng.random(COLS) < 0.48

        # Scene schedule: (name, duration_seconds, method, code_anchor_prefix)
        self.scenes = [
            ("phrase", 3.4, self.phrase, "def phrase("),
            ("form", 3.8, self.form, "def form("),
            ("love", 11.2, self.love, "def love("),
            ("finale", 7.0, self.finale, "def finale("),
        ]
        self.total_duration = sum(s[1] for s in self.scenes)

    def _init_particles(self) -> None:
        src_r, src_c = np.where(self.phrase_mask > 0.18)
        dst_r, dst_c = np.where(self.heart["inside"])

        n = min(len(dst_r), max(len(src_r), 1050))
        src_idx = np.resize(np.arange(len(src_r)), n)
        self.rng.shuffle(src_idx)
        dst_idx = self.rng.choice(len(dst_r), size=n, replace=False)

        self.p_start = np.stack([src_r[src_idx], src_c[src_idx]], axis=1).astype(np.float32)
        self.p_end = np.stack([dst_r[dst_idx], dst_c[dst_idx]], axis=1).astype(np.float32)
        self.p_count = n
        self.phrase_letter_count = int((self.phrase_mask > 0.18).sum())

        self.p_delay = self.rng.uniform(0.0, 0.22, size=n).astype(np.float32)
        self.p_swirl = self.rng.choice([-1.0, 1.0], size=n).astype(np.float32) * self.rng.uniform(
            2.8, 9.2, size=n
        ).astype(np.float32)
        self.p_color_bias = self.rng.uniform(0.25, 0.95, size=n).astype(np.float32)

    def _base_char_grid(self, lum: np.ndarray, t: float, flicker_rate: float = 4.0) -> np.ndarray:
        """Map luminance array (ROWS, COLS) to ASCII character codes."""
        n_ramp = len(self.ramp_arr) - 1
        shimmer = np.sin(t * flicker_rate + self.rnd * 55.0) * 0.055
        idx = np.clip(((lum + shimmer) * n_ramp).astype(np.int32), 0, n_ramp)
        return self.ramp_arr[idx]

    # -----------------------------------------------------------------------
    # Scene 1: phrase (Matrix-decode "I love / you" + diagonal light sweep)
    # -----------------------------------------------------------------------
    def phrase(self, t: float, u: float) -> Dict:
        lum = self.phrase_mask.copy()
        p = smoothstep(u * 2.9 - (self.col_norm * 0.72 + self.rnd * 0.38))
        flick = 0.85 + 0.15 * np.sin(t * 9.0 + self.rnd * 40.0)
        sweep_x = 1.35 * u - 0.15
        sweep = np.exp(-((self.col_norm - sweep_x) ** 2) / 0.035)

        glow = np.clip(lum * (p * flick * 0.95 + 0.55 * sweep * p), 0.0, 1.0)
        color_val = np.clip(0.45 + 0.48 * glow + 0.25 * sweep * lum, 0.0, 1.0)
        rgb = palette_lookup(color_val) * np.clip(glow * 1.15, 0.0, 1.0)[..., None]

        # Subtle vertical pink ASCII rain behind the decoding title
        rain_fade = float(smoothstep(1.0 - u * 0.92)) * 0.42
        if rain_fade > 0.01:
            head = (self.rain_phase + t * self.rain_speed) % 1.0
            dist = (head[None, :] - self.row_norm) % 1.0
            trail = np.exp(-dist * 6.5) * self.rain_active[None, :] * rain_fade
            trail *= (1.0 - np.clip(lum * 2.5, 0.0, 1.0))
            rain_rgb = palette_lookup(np.clip(0.32 + trail * 1.2, 0.0, 1.0)) * trail[..., None]
            rgb = np.clip(rgb + rain_rgb, 0.0, 1.0)
            glow = np.maximum(glow, trail)

        chars = self._base_char_grid(glow, t, flicker_rate=6.0)

        # Scramble decoding cells inside "I love you"
        decoding = (lum > 0.18) & (p < 0.94) & (p > 0.03)
        if decoding.any():
            noise_idx = ((self.rnd * 997 + int(t * 24)) % len(self.pool_arr)).astype(np.int32)
            chars[decoding] = self.pool_arr[noise_idx[decoding]]

        decoded_frac = float(p[lum > 0.18].mean()) if (lum > 0.18).any() else 1.0
        active_glyphs = int((glow > 0.10).sum())

        return {
            "lum": glow,
            "rgb": rgb,
            "chars": chars,
            "scene": "phrase",
            "hud_line1": f"letters {self.phrase_letter_count}   decoded {decoded_frac:.2f}",
            "hud_line2": f"glyphs {active_glyphs:,}   scene phrase",
        }

    # -----------------------------------------------------------------------
    # Scene 2: form (Swirling particle trails morphing into the 3D heart)
    # -----------------------------------------------------------------------
    def form(self, t: float, u: float) -> Dict:
        lum = np.zeros((ROWS, COLS), dtype=np.float32)
        rgb = np.zeros((ROWS, COLS, 3), dtype=np.float32)

        dp = self.p_end - self.p_start
        dist = np.hypot(dp[:, 0], dp[:, 1]) + 1e-6
        perp_r = -dp[:, 1] / dist
        perp_c = dp[:, 0] / dist

        lags = [(0.15, 0.22), (0.10, 0.42), (0.05, 0.72), (0.0, 1.00)]
        flying_count = 0

        for lag, weight in lags:
            e = smoothstep((u - lag - self.p_delay) / 0.66)
            if lag == 0.0:
                flying_count = int(((e > 0.02) & (e < 0.98)).sum())

            side = self.p_swirl * np.sin(math.pi * e)
            pr = self.p_start[:, 0] + dp[:, 0] * e + perp_r * side * 0.55
            pc = self.p_start[:, 1] + dp[:, 1] * e + perp_c * side

            ri = np.rint(pr).astype(np.int32)
            ci = np.rint(pc).astype(np.int32)
            valid = (ri >= 0) & (ri < ROWS) & (ci >= 0) & (ci < COLS)
            ri, ci = ri[valid], ci[valid]

            brightness = np.clip((0.62 + 0.38 * np.sin(math.pi * e[valid])) * weight, 0.0, 1.0)
            cval = np.clip(self.p_color_bias[valid] * 0.60 + 0.40 * weight, 0.0, 1.0)
            col_rgb = palette_lookup(cval) * brightness[:, None]

            np.maximum.at(lum, (ri, ci), brightness)
            for ch in range(3):
                np.maximum.at(rgb[:, :, ch], (ri, ci), col_rgb[:, ch])

        # Smoothly materialize the full 3D-shaded ASCII heart as particles arrive
        heart_reveal = float(smoothstep((u - 0.52) / 0.40))
        beat_val, beat_num = heartbeat(t, BPM)
        beat_effect = beat_val * heart_reveal

        if heart_reveal > 0.0:
            h_lum, h_rgb = self._render_heart_layer(t, beat_effect, glow_wave=0.0)
            lum = np.maximum(lum, h_lum * heart_reveal)
            rgb = np.maximum(rgb, h_rgb * heart_reveal)

        chars = self._base_char_grid(lum, t, flicker_rate=8.0)
        active_glyphs = int((lum > 0.10).sum())

        return {
            "lum": lum,
            "rgb": rgb,
            "chars": chars,
            "scene": "form",
            "hud_line1": f"flying {flying_count}   letters {self.phrase_letter_count}   beat {beat_num if heart_reveal > 0.5 else 0}",
            "hud_line2": f"glyphs {active_glyphs:,}   scene form",
        }

    # -----------------------------------------------------------------------
    # Shared Heart + Multilingual Phrases + Centered Title Compositor
    # -----------------------------------------------------------------------
    def _render_heart_layer(
        self, t: float, beat_val: float, glow_wave: float = 0.0
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Compute crisp pulsing 3D-shaded ASCII heart luminance and RGB colors."""
        base_lum = self.heart["lum"]
        radial = self.heart["radial"]
        inside = self.heart["inside"]

        # Outward heartbeat pulse wave
        pulse_ring = np.exp(-((radial - (0.30 + 0.85 * beat_val)) / 0.34) ** 2) * beat_val * 0.22
        # Radial luminous glow wave during finale
        wave_boost = 0.0
        if glow_wave > 0.0:
            wave_r = (t * 0.62) % 1.85
            wave_boost = np.exp(-((radial - wave_r) / 0.22) ** 2) * glow_wave * 0.45

        shimmer = 0.94 + 0.06 * np.sin(t * 5.0 + self.rnd * 35.0)
        lum = np.where(
            inside,
            np.clip(base_lum * shimmer + pulse_ring + wave_boost, 0.22, 1.0),
            0.0,
        ).astype(np.float32)

        # Keep base heart rich ruby-crimson (palette 0.12..0.72) so white phrases & title pop!
        color_pos = np.clip(0.10 + 0.62 * lum + 0.12 * beat_val + 0.26 * wave_boost, 0.0, 1.0)
        rgb = palette_lookup(color_pos) * np.clip(0.28 + lum * 0.78, 0.0, 1.0)[..., None] * inside[..., None]
        return lum, rgb

    def _compose_love(
        self,
        t: float,
        u: float,
        title_alpha: float,
        phrase_progress: float,
        glow_wave: float,
        scene_name: str,
    ) -> Dict:
        beat_val, _ = heartbeat(t, BPM)
        lum, rgb = self._render_heart_layer(t, beat_val, glow_wave=glow_wave)
        chars = self._base_char_grid(lum, t, flicker_rate=4.5)

        # Smoothly carve dark halo around centered "I love / you" so the glowing title pops!
        if title_alpha > 0.01:
            dim = 1.0 - 0.88 * self.title_halo * title_alpha
            lum *= dim
            rgb *= dim[..., None]
            # Clear immediate 1-cell border around letters once title is visible
            if title_alpha > 0.35:
                border_only = self.title_cutout & (self.title_mask <= 0.14)
                chars = np.where(border_only, ord(" "), chars)
                rgb = np.where(border_only[..., None], rgb * (1.0 - 0.85 * title_alpha), rgb)

        # Overlay multilingual "I love you" phrases with clean dark side margins & typewriter reveal
        shown_words = 0
        shown_langs = 0
        for item in self.placements:
            if phrase_progress < item["appear_u"]:
                continue
            local_p = min(1.0, (phrase_progress - item["appear_u"]) / 0.045)
            text = item["text"]
            n_chars = max(1, int(math.ceil(local_p * len(text))))
            shown_langs += 1
            shown_words += item["words"]

            r = item["row"]
            c0 = item["col"]
            # Clear 1-cell margin on left & right of phrase so words never merge into heart ASCII
            if c0 - 1 >= 0:
                chars[r, c0 - 1] = ord(" ")
                rgb[r, c0 - 1] *= 0.0
            if c0 + len(text) < COLS:
                chars[r, c0 + len(text)] = ord(" ")
                rgb[r, c0 + len(text)] *= 0.0

            for k in range(n_chars):
                ch = text[k]
                cc = c0 + k
                if ch == " ":
                    chars[r, cc] = ord(" ")
                    lum[r, cc] = 0.0
                    rgb[r, cc] = 0.0
                    continue
                chars[r, cc] = ord(ch)
                is_tip = (k == n_chars - 1) and (local_p < 1.0)
                bright = 1.0 if is_tip else min(1.0, 0.90 + 0.10 * beat_val + 0.08 * glow_wave)
                lum[r, cc] = bright
                # Crisp luminous blush-white phrase text
                rgb[r, cc] = np.array([1.0, 0.91 if not is_tip else 1.0, 0.95 if not is_tip else 1.0], dtype=np.float32) * bright

        # Overlay ultra-crisp glowing centered "I love / you" block ASCII title
        if title_alpha > 0.01:
            tm = self.title_mask * title_alpha
            active_t = tm > 0.14
            pulse_t = 0.94 + 0.06 * beat_val
            t_lum = np.clip(tm * pulse_t, 0.0, 1.0)
            # Brilliant blush-white core for instant readability against crimson heart
            t_col = np.stack(
                [
                    np.full_like(t_lum, 1.00),
                    0.82 + 0.17 * t_lum,
                    0.88 + 0.11 * t_lum,
                ],
                axis=-1,
            ) * np.clip(0.35 + 0.65 * t_lum, 0.0, 1.0)[..., None] * title_alpha

            lum = np.where(active_t, np.maximum(lum, t_lum), lum)
            rgb = np.where(active_t[..., None], np.clip(t_col, 0.0, 1.0), rgb)
            # Bold solid-weight ASCII symbols inside "I love / you"
            title_chars = self._base_char_grid(np.clip(0.84 + 0.16 * t_lum, 0.0, 1.0), t, flicker_rate=3.0)
            chars = np.where(active_t, title_chars, chars)

        active_glyphs = int((lum > 0.10).sum())
        return {
            "lum": lum,
            "rgb": rgb,
            "chars": chars,
            "scene": scene_name,
            "hud_line1": f"words {shown_words}   languages {shown_langs}   bpm {int(BPM)}",
            "hud_line2": f"glyphs {active_glyphs:,}   scene {scene_name}",
        }

    # -----------------------------------------------------------------------
    # Scene 3: love (Multilingual phrases + emerging "I love you" inside heart)
    # -----------------------------------------------------------------------
    def love(self, t: float, u: float) -> Dict:
        title_alpha = float(smoothstep((u - 0.18) / 0.16))
        return self._compose_love(
            t=t,
            u=u,
            title_alpha=title_alpha,
            phrase_progress=u,
            glow_wave=0.0,
            scene_name="love",
        )

    # -----------------------------------------------------------------------
    # Scene 4: finale (Full illumination + radial glow waves + loop crossfade)
    # -----------------------------------------------------------------------
    def finale(self, t: float, u: float) -> Dict:
        glow_wave = float(smoothstep(u * 2.4)) * float(smoothstep((1.0 - u) * 5.0))
        frame = self._compose_love(
            t=t,
            u=u,
            title_alpha=1.0,
            phrase_progress=1.0,
            glow_wave=glow_wave,
            scene_name="finale",
        )
        # Smooth dissolve in final 10% for seamless looping back to 'phrase'
        if u > 0.90:
            fade = float(smoothstep((1.0 - u) / 0.10))
            frame["rgb"] = frame["rgb"] * fade
            frame["lum"] = frame["lum"] * fade
        return frame

    def evaluate(self, t: float) -> Tuple[Dict, str]:
        """Return rendered ASCII grid dict and active code anchor for time t."""
        t_loop = t % self.total_duration
        acc = 0.0
        for name, dur, fn, anchor in self.scenes:
            if t_loop < acc + dur:
                u = (t_loop - acc) / dur
                return fn(t, u), anchor
            acc += dur
        name, dur, fn, anchor = self.scenes[-1]
        return fn(t, 1.0), anchor


# ---------------------------------------------------------------------------
# Fast High-Res Neon Bloom Renderer + Cached Synced Live Code Panel
# ---------------------------------------------------------------------------
class NeonReelRenderer:
    def __init__(self, show_code: bool = True, author: str = "heart.py · 2026") -> None:
        self.show_code = show_code
        self.author = author

        # High-resolution vertical reel layout (960px wide)
        self.cell_w = 10
        self.cell_h = 17
        self.pad_x = 30
        self.pad_top = 32
        self.grid_w = COLS * self.cell_w  # 900
        self.grid_h = ROWS * self.cell_h  # 748
        self.canvas_w = self.grid_w + self.pad_x * 2  # 960
        self.hud_h = 92
        self.code_h = 336

        # Fonts
        self.glyph_font = find_font(["CascadiaMono.ttf", "consolab.ttf", "consola.ttf"], size=14)
        self.hud_font = find_font(["CascadiaMono.ttf", "consola.ttf"], size=15)
        self.hud_dim_font = find_font(["CascadiaMono.ttf", "consola.ttf"], size=13)
        self.code_font = find_font(["CascadiaMono.ttf", "consola.ttf"], size=13)

        # Pre-render fast ASCII glyph alpha atlas (128, cell_h, cell_w) in float32
        self.atlas = self._build_glyph_atlas()

        # Load source lines for synced scrolling code panel
        self.source_lines = self._load_source_lines()
        self.scroll_y = 0.0
        self._code_cache_key: Optional[Tuple[int, str]] = None
        self._code_cache_img: Optional[np.ndarray] = None

    def _build_glyph_atlas(self) -> np.ndarray:
        atlas = np.zeros((128, self.cell_h, self.cell_w), dtype=np.float32)
        for code in range(32, 127):
            ch = chr(code)
            img = Image.new("L", (self.cell_w, self.cell_h), 0)
            draw = ImageDraw.Draw(img)
            bb = draw.textbbox((0, 0), ch, font=self.glyph_font)
            tw = bb[2] - bb[0]
            x = (self.cell_w - tw) // 2 - bb[0]
            draw.text((x, 1), ch, fill=255, font=self.glyph_font)
            atlas[code] = np.asarray(img, dtype=np.float32) / 255.0
        return atlas

    def _load_source_lines(self) -> List[str]:
        try:
            return Path(__file__).read_text(encoding="utf-8").splitlines()
        except OSError:
            return ["# heart.py - Generative ASCII Heart Animation"]

    def _find_anchor_line(self, anchor: str) -> int:
        """Match actual function definitions (not string literals in self.scenes)."""
        for idx, line in enumerate(self.source_lines):
            if line.lstrip().startswith(anchor):
                return max(0, idx - 2)
        return 0

    def _get_code_panel_img(self, anchor: str) -> np.ndarray:
        target_line = float(self._find_anchor_line(anchor))
        self.scroll_y += (target_line - self.scroll_y) * 0.16
        start_line = int(round(self.scroll_y))

        cache_key = (start_line, anchor)
        if self._code_cache_key == cache_key and self._code_cache_img is not None:
            return self._code_cache_img

        panel = Image.new("RGB", (self.canvas_w, self.code_h), (0, 0, 0))
        draw = ImageDraw.Draw(panel)

        draw.line([(self.pad_x, 0), (self.canvas_w - self.pad_x, 0)], fill=(46, 24, 34), width=1)
        draw.text((self.pad_x + 6, 8), "py", fill=(240, 96, 138), font=self.hud_dim_font)
        draw.text((self.pad_x + 30, 8), "heart.py", fill=(210, 198, 204), font=self.hud_dim_font)

        visible_lines = 15
        line_h = 19
        code_top = 34
        keywords = ("def ", "return ", "for ", "if ", "elif ", "else:", "class ", "import ", "from ")

        for i in range(visible_lines):
            ln_idx = start_line + i
            if ln_idx >= len(self.source_lines):
                break
            y = code_top + i * line_h
            raw = self.source_lines[ln_idx][:92]
            stripped = raw.lstrip()
            is_active = stripped.startswith(anchor)

            if is_active:
                draw.rectangle(
                    [(self.pad_x, y - 1), (self.canvas_w - self.pad_x, y + line_h - 3)],
                    fill=(38, 14, 26),
                )

            draw.text((self.pad_x + 6, y), f"{ln_idx + 1:3d}", fill=(100, 72, 86), font=self.code_font)

            if stripped.startswith("#"):
                color = (120, 98, 110)
            elif any(stripped.startswith(kw) for kw in keywords):
                color = (248, 132, 168) if is_active else (225, 118, 152)
            else:
                color = (202, 190, 198)

            draw.text((self.pad_x + 48, y), raw, fill=color, font=self.code_font)

        arr = np.asarray(panel)
        self._code_cache_key = cache_key
        self._code_cache_img = arr
        return arr

    def render(self, frame: Dict, code_anchor: str) -> np.ndarray:
        """Render an RGB uint8 image (H, W, 3) with fast multi-scale bloom, HUD, and code view."""
        # 1. Vectorized glyph-atlas blitting -> (grid_h, grid_w, 3) uint8
        chars = np.clip(frame["chars"], 32, 126)
        glyph_alpha = self.atlas[chars]  # (ROWS, COLS, cell_h, cell_w)
        rgb_grid = frame["rgb"]          # (ROWS, COLS, 3)

        base_u8 = np.clip(
            (glyph_alpha[:, :, :, :, None] * (rgb_grid * 255.0)[:, :, None, None, :])
            .transpose(0, 2, 1, 3, 4)
            .reshape(self.grid_h, self.grid_w, 3),
            0,
            255,
        ).astype(np.uint8)

        # 2. Ultra-fast multi-scale neon bloom (half-res + quarter-res Gaussian blur)
        half = cv2.resize(base_u8, (self.grid_w // 2, self.grid_h // 2), interpolation=cv2.INTER_AREA)
        tight = cv2.GaussianBlur(half, (0, 0), sigmaX=1.8, sigmaY=1.8)
        tight_up = cv2.resize(tight, (self.grid_w, self.grid_h), interpolation=cv2.INTER_LINEAR)

        quarter = cv2.resize(half, (self.grid_w // 4, self.grid_h // 4), interpolation=cv2.INTER_AREA)
        wide = cv2.GaussianBlur(quarter, (0, 0), sigmaX=3.2, sigmaY=3.2)
        wide_up = cv2.resize(wide, (self.grid_w, self.grid_h), interpolation=cv2.INTER_LINEAR)

        # Additive bloom blend in uint8 (fast OpenCV saturated arithmetic)
        bloom = cv2.addWeighted(base_u8, 1.15, tight_up, 0.58, 0)
        bloom = cv2.addWeighted(bloom, 1.0, wide_up, 0.44, 0)

        # 3. Compose full canvas
        code_space = self.code_h if self.show_code else 0
        canvas_h = self.pad_top + self.grid_h + self.hud_h + code_space + 16
        canvas = np.zeros((canvas_h, self.canvas_w, 3), dtype=np.uint8)
        canvas[
            self.pad_top : self.pad_top + self.grid_h,
            self.pad_x : self.pad_x + self.grid_w,
        ] = bloom

        # 4. Draw crisp HUD strip (tiny image -> fast!)
        hud_strip = Image.new("RGB", (self.canvas_w, self.hud_h), (0, 0, 0))
        draw = ImageDraw.Draw(hud_strip)
        draw.text((self.pad_x + 6, 10), self.author, fill=(182, 134, 152), font=self.hud_dim_font)
        draw.text((self.pad_x + 6, 34), frame["hud_line1"], fill=(218, 202, 210), font=self.hud_font)
        draw.text((self.pad_x + 6, 58), frame["hud_line2"], fill=(170, 148, 160), font=self.hud_font)

        hud_top = self.pad_top + self.grid_h
        canvas[hud_top : hud_top + self.hud_h, :] = np.asarray(hud_strip)

        # 5. Blit cached synced code panel if enabled
        if self.show_code:
            code_top = hud_top + self.hud_h
            canvas[code_top : code_top + self.code_h, :] = self._get_code_panel_img(code_anchor)

        return canvas


# ---------------------------------------------------------------------------
# Execution Modes: Live Window, MP4 Export, Pure 24-Bit Terminal
# ---------------------------------------------------------------------------
def run_live_window(args: argparse.Namespace) -> None:
    engine = HeartEngine(author=args.author)
    renderer = NeonReelRenderer(show_code=not args.no_code, author=args.author)

    win_name = "heart.py - Generative ASCII Heart"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    sample_frame, anchor = engine.evaluate(0.0)
    sample_img = renderer.render(sample_frame, anchor)
    h, w = sample_img.shape[:2]
    max_h = 860
    scale = min(1.0, max_h / h)
    cv2.resizeWindow(win_name, int(w * scale), int(h * scale))

    paused = False
    sim_t = 0.0
    last_wall = time.perf_counter()
    snap_idx = 1

    print("Running heart.py live window.")
    print("Controls: [Space] Pause/Resume | [R] Restart | [C] Toggle Code | [S] Save PNG | [Q/Esc] Quit")

    while True:
        now = time.perf_counter()
        dt = min(0.08, now - last_wall)
        last_wall = now
        if not paused:
            sim_t += dt

        frame, anchor = engine.evaluate(sim_t)
        img_rgb = renderer.render(frame, anchor)
        img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        cv2.imshow(win_name, img_bgr)

        if cv2.getWindowProperty(win_name, cv2.WND_PROP_VISIBLE) < 1:
            break

        wait_ms = max(1, int(1000 / args.fps))
        key = cv2.waitKey(wait_ms) & 0xFF
        if key in (ord("q"), ord("Q"), 27):
            break
        elif key == ord(" "):
            paused = not paused
        elif key in (ord("r"), ord("R")):
            sim_t = 0.0
        elif key in (ord("c"), ord("C")):
            renderer.show_code = not renderer.show_code
            new_img = renderer.render(frame, anchor)
            nh, nw = new_img.shape[:2]
            sc = min(1.0, max_h / nh)
            cv2.resizeWindow(win_name, int(nw * sc), int(nh * sc))
        elif key in (ord("s"), ord("S")):
            out_png = f"heart_snapshot_{snap_idx:02d}.png"
            cv2.imwrite(out_png, img_bgr)
            print(f"Saved snapshot: {out_png}")
            snap_idx += 1

    cv2.destroyAllWindows()


def run_export_video(args: argparse.Namespace) -> None:
    engine = HeartEngine(author=args.author)
    renderer = NeonReelRenderer(show_code=not args.no_code, author=args.author)

    total_frames = int(round(engine.total_duration * args.fps))
    sample_frame, anchor = engine.evaluate(0.0)
    sample_img = renderer.render(sample_frame, anchor)
    h, w = sample_img.shape[:2]

    out_path = Path(args.export)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, float(args.fps), (w, h))
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open video writer for {out_path}")

    print(f"Rendering {total_frames} frames ({engine.total_duration:.1f}s @ {args.fps} FPS) -> {out_path}")
    t0 = time.perf_counter()
    for i in range(total_frames):
        sim_t = i / float(args.fps)
        frame, anchor = engine.evaluate(sim_t)
        img_rgb = renderer.render(frame, anchor)
        writer.write(cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR))
        if (i + 1) % max(1, total_frames // 10) == 0 or i == total_frames - 1:
            pct = (i + 1) * 100.0 / total_frames
            print(f"  [{pct:5.1f}%] frame {i + 1}/{total_frames} ({frame['scene']})")

    writer.release()
    elapsed = time.perf_counter() - t0
    print(f"Rendered video in {elapsed:.1f}s ({total_frames / max(elapsed, 1e-6):.1f} FPS).")

    if args.music:
        mux_audio_into_mp4(out_path, Path(args.music), engine.total_duration)
    else:
        print(f"Done! Exported {out_path}")


def mux_audio_into_mp4(video_path: Path, music_path: Path, duration: float) -> None:
    """Re-encode video to H.264 and mux an audio/video track with a gentle fade-out."""
    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        ffmpeg_exe = "ffmpeg"

    tmp_out = video_path.with_name(video_path.stem + "_muxed.mp4")
    fade_start = max(0.0, duration - 1.6)
    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(video_path),
        "-i", str(music_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        "-af", f"afade=t=out:st={fade_start:.2f}:d=1.6",
        "-shortest", "-movflags", "+faststart",
        str(tmp_out),
    ]
    print(f"Muxing music from {music_path} into {video_path} ...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg muxing failed:\n{res.stderr[-600:]}")
    tmp_out.replace(video_path)
    print(f"Done! Exported {video_path} with H.264 video + AAC music.")


def run_terminal(args: argparse.Namespace) -> None:
    """Pure 24-bit ANSI true-color ASCII animation directly inside the terminal."""
    if os.name == "nt":
        os.system("")

    engine = HeartEngine(author=args.author)
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    t_start = time.perf_counter()
    frame_interval = 1.0 / min(30, args.fps)

    try:
        while True:
            t_now = time.perf_counter() - t_start
            frame, _ = engine.evaluate(t_now)
            chars = frame["chars"]
            rgb = (np.clip(frame["rgb"], 0.0, 1.0) * 255).astype(np.uint8)

            out_lines = ["\x1b[H"]
            for r in range(ROWS):
                row_parts = []
                for c in range(COLS):
                    ch = chr(int(chars[r, c]))
                    if ch == " " or frame["lum"][r, c] < 0.05:
                        row_parts.append(" ")
                    else:
                        rv, gv, bv = int(rgb[r, c, 0]), int(rgb[r, c, 1]), int(rgb[r, c, 2])
                        row_parts.append(f"\x1b[38;2;{rv};{gv};{bv}m{ch}")
                out_lines.append("".join(row_parts) + "\x1b[0m")

            out_lines.append("")
            out_lines.append(f"\x1b[38;2;180;130;145m{args.author}\x1b[0m")
            out_lines.append(f"\x1b[38;2;220;200;210m{frame['hud_line1']}\x1b[0m")
            out_lines.append(f"\x1b[38;2;170;150;160m{frame['hud_line2']}\x1b[0m")
            sys.stdout.write("\n".join(out_lines))
            sys.stdout.flush()
            time.sleep(frame_interval)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generative 4-scene ASCII Heart animation")
    parser.add_argument("--export", type=str, default="", help="Export animation to an MP4 file path")
    parser.add_argument("--music", type=str, default="", help="Audio/video file to mux as background music during --export")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30)")
    parser.add_argument("--no-code", action="store_true", help="Hide the live scrolling code panel")
    parser.add_argument("--terminal", action="store_true", help="Run as 24-bit ANSI terminal art")
    parser.add_argument("--author", type=str, default="heart.py · 2026", help="HUD signature text")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.export:
        run_export_video(args)
    elif args.terminal:
        run_terminal(args)
    else:
        run_live_window(args)


if __name__ == "__main__":
    main()
