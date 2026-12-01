#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成新的试听提示音候选（编号 07-12），与 trial/01-06 区分开。

约束（MAX98357A + ESPHome speaker 平台）：
  48000Hz / 单声道 / 16bit PCM；时长短（0.1~0.5s）；峰值归一化到 90%。

用法：python case/scripts/gen_trial_sounds.py
输出：sounds/trial/*.wav
"""
from __future__ import annotations

import math
import os
import struct
import wave

SR = 48000
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "sounds", "trial")


def new_buf(dur: float) -> list[float]:
    return [0.0] * int(SR * dur)


def add_tone(buf, freq, start, dur, amp, decay, harmonics=None, glide_to=None):
    """叠加一个音：支持谐波、指数衰减、首尾淡入淡出、滑音。"""
    harmonics = harmonics or [(1, 1.0)]
    i0 = int(start * SR)
    n = int(dur * SR)
    fade = int(SR * 0.006)
    for i in range(n):
        t = i / SR
        e = math.exp(-decay * t / dur)
        if i < fade:
            e *= i / fade
        elif i > n - fade:
            e *= (n - i) / fade
        f = freq if glide_to is None else freq + (glide_to - freq) * (t / dur)
        s = sum(ha * math.sin(2 * math.pi * f * mul * t) for mul, ha in harmonics)
        idx = i0 + i
        if 0 <= idx < len(buf):
            buf[idx] += amp * e * s


def normalize(buf, peak=0.9):
    m = max((abs(x) for x in buf), default=1.0) or 1.0
    return [x * peak / m for x in buf]


def write_wav(name, samples):
    path = os.path.join(OUT_DIR, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(v * 32767))
        w.writeframes(bytes(frames))
    print(f"  {name:24} {len(samples)/SR:5.2f}s  {os.path.getsize(path)/1024:6.1f}KB")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"输出目录：{os.path.abspath(OUT_DIR)}")

    # 07 木琴马林巴：温暖木质双音（基频+3/5次谐波，快衰减）
    b = new_buf(0.42)
    add_tone(b, 880, 0.0, 0.26, 0.5, 5, harmonics=[(1, 1), (3, 0.3), (5, 0.1)])
    add_tone(b, 1174.7, 0.12, 0.28, 0.45, 6, harmonics=[(1, 1), (3, 0.3)])
    write_wav("07_木琴马林巴_marimba.wav", normalize(b))

    # 08 三角铁：金属清脆（高频+非整数泛音，慢衰减）
    b = new_buf(0.5)
    add_tone(b, 2093, 0.0, 0.48, 0.35, 2.5, harmonics=[(1, 1), (2.76, 0.5), (5.4, 0.25)])
    write_wav("08_三角铁_triangle.wav", normalize(b))

    # 09 水滴音：频率快速下滑，极短
    b = new_buf(0.16)
    add_tone(b, 1600, 0.0, 0.14, 0.5, 9, glide_to=800)
    write_wav("09_水滴音_drop.wav", normalize(b))

    # 10 宽音程双音：C6→G6，比双短嘀音程更开阔
    b = new_buf(0.34)
    add_tone(b, 1046.5, 0.0, 0.13, 0.5, 7)
    add_tone(b, 1568.0, 0.11, 0.22, 0.5, 7)
    write_wav("10_宽音程双音_dotdot.wav", normalize(b))

    # 11 柔和钟声：多谐波慢衰减，温暖不刺耳
    b = new_buf(0.55)
    add_tone(b, 659.3, 0.0, 0.54, 0.4, 2.2, harmonics=[(1, 1), (2, 0.5), (3, 0.25), (4.2, 0.15)])
    write_wav("11_柔和钟声_softbell.wav", normalize(b))

    # 12 电子双嘀：方波质感（奇次谐波）两短音，科技感
    b = new_buf(0.3)
    h = [(1, 1), (3, 0.33), (5, 0.2)]
    add_tone(b, 1760, 0.0, 0.07, 0.45, 12, harmonics=h)
    add_tone(b, 1760, 0.14, 0.07, 0.45, 12, harmonics=h)
    write_wav("12_电子双嘀_chirp.wav", normalize(b))


if __name__ == "__main__":
    main()
