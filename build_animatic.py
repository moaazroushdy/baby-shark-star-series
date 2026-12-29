#!/usr/bin/env python3
"""Baby Shark Star series animatic builder (local ffmpeg + PIL).
Honest label: NO video-generation tool was available in this session and no TTS
binary exists on the VM, so this is a Ken-Burns animatic from generated stills
with burned Arabic captions + locally synthesized music/SFX."""
import math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.expanduser("~/workspace/baby-shark-star-series")
SC = os.path.join(ROOT, "scenes")
HERO = os.path.expanduser("~/workspace/imagine_media/media-generation-original-cute-baby-shark-carto-0-a01ed40a-f219-481e-ba84-9216c6953c02.webp")
PANO  = os.path.join(SC, "media-generation-wide-16-9-cinematic-underwater-0-1861ca50-bdf9-489d-af57-1a63402c70d0.webp")
CHAOS = os.path.join(SC, "media-generation-16-9-cinematic-underwater-scen-0-53d3df76-8e46-4845-a4e3-fc9f8bbfd316.webp")
SHARE = os.path.join(SC, "media-generation-16-9-emotional-underwater-scen-0-35aeeb1b-7b2d-445e-bc83-0d46a2a8212f.webp")
HUG   = os.path.join(SC, "media-generation-16-9-heartwarming-underwater-c-0-d26905ab-3ace-47df-ad53-3872c7a36dc5.webp")
FONT = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
W, H, FPS = 1280, 720, 24

def cover(path, w=1920, h=1080, focus_y=0.42):
    im = Image.open(path).convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * focus_y)
    return im.crop((x, y, x + w, y + h))

BASES = {"pano": cover(PANO), "chaos": cover(CHAOS), "share": cover(SHARE),
         "hug": cover(HUG), "hero": cover(HERO, focus_y=0.30)}

def ease(t): return t * t * (3 - 2 * t)

def frame(base, t, mode, seed=0):
    """t in 0..1 within the beat."""
    e = ease(t)
    img = base
    if mode == "dance":  # gentle rotation sway
        img = base.rotate(math.sin(t * math.pi * 4) * 1.6, resample=Image.BICUBIC, center=(960, 620))
    cw = 1920
    cx, cy = 960, 540
    if mode in ("zoom", "zoom_slow"):
        cw = int(1920 - (420 if mode == "zoom" else 260) * e)
    elif mode == "zoom_out":
        cw = int(1500 + 420 * e)
    elif mode == "pan_r":
        cw = 1640; cx = int(830 + 260 * e)
    elif mode == "pan_l":
        cw = 1640; cx = int(1090 - 260 * e)
    elif mode in ("bounce", "dance"):
        cw = 1680; cy = 540 + int(math.sin(t * math.pi * 6) * 26)
    elif mode == "shake":
        cw = 1720
        rng = np.random.default_rng(seed)
        amp = 16 * (1 - t * 0.55)
        cx = 960 + int(rng.normal(0, amp)); cy = 540 + int(rng.normal(0, amp * 0.7))
    ch = int(cw * 9 / 16)
    x0 = max(0, min(1920 - cw, cx - cw // 2)); y0 = max(0, min(1080 - ch, cy - ch // 2))
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)

# deterministic bubbles
_rng = np.random.default_rng(7)
BUBBLES = [(float(_rng.uniform(0, W)), float(_rng.uniform(0, H)), float(_rng.uniform(4, 17)),
            float(_rng.uniform(28, 75)), float(_rng.uniform(0, 6.28))) for _ in range(46)]

def draw_bubbles(d, time_s):
    for x, y, r, sp, ph in BUBBLES:
        yy = (y - sp * time_s) % (H + 40) - 20
        xx = x + math.sin(time_s * 1.7 + ph) * 7
        d.ellipse([xx - r, yy - r, xx + r, yy + r], outline=(190, 235, 255, 110), width=2)
        d.ellipse([xx - r * .45, yy - r * .55, xx - r * .1, yy - r * .2], fill=(255, 255, 255, 130))

_cap_font = ImageFont.truetype(FONT, 44)
def draw_caption(img, text, alpha):
    if alpha <= 0: return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    bbox = d.textbbox((0, 0), text, font=_cap_font, direction="rtl", language="ar")
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 34, 20
    x1, y1 = (W - tw) // 2 - pad_x, H - th - 64 - pad_y
    x2, y2 = (W + tw) // 2 + pad_x, H - 64 + pad_y
    d.rounded_rectangle([x1, y1, x2, y2], radius=34, fill=(4, 32, 66, int(205 * alpha)),
                        outline=(255, 205, 70, int(230 * alpha)), width=3)
    d.text(((W - tw) // 2 - bbox[0], H - th - 64 - bbox[1]), text, font=_cap_font,
           fill=(255, 255, 255, int(255 * alpha)), direction="rtl", language="ar")
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

# ---------------- music synth ----------------
SR = 44100
NOTE = {"C":261.63,"D":293.66,"E":329.63,"F":349.23,"G":392.0,"A":440.0,"B":493.88}
def tone(buf, start, dur, freq, vol, decay=3.0):
    n = int(dur * SR); s = int(start * SR)
    if s >= len(buf): return
    n = min(n, len(buf) - s)
    tt = np.arange(n) / SR
    env = np.exp(-decay * tt) * np.minimum(1, tt * 40)
    sig = (np.sin(2*np.pi*freq*tt) + .35*np.sin(4*np.pi*freq*tt) + .12*np.sin(6*np.pi*freq*tt)) * env * vol
    buf[s:s+n, 0] += sig; buf[s:s+n, 1] += sig * 0.92

def music(duration, bpm, prog, vol_env, sfx):
    buf = np.zeros((int(duration * SR), 2))
    beat = 60 / bpm; bar = beat * 4
    roots = {"C":130.81,"G":98.0,"Am":110.0,"F":87.31}
    chords = {"C":["C","E","G"],"G":["G","B","D"],"Am":["A","C","E"],"F":["F","A","C"]}
    t = 0.0; i = 0
    while t < duration:
        ch = prog[i % len(prog)]
        tone(buf, t, bar, roots[ch], .16, decay=.8)                      # bass
        for k, nm in enumerate(chords[ch]):                               # pad
            tone(buf, t, bar, NOTE[nm], .045, decay=.7)
        steps = 8
        for k in range(steps):                                            # arpeggio
            nm = chords[ch][k % 3]; octv = 2 if k % 4 == 3 else 1
            tone(buf, t + k * bar / steps, bar / steps * 1.6, NOTE[nm] * octv, .10, decay=4.5)
        t += bar; i += 1
    # gentle bubble pops
    rng = np.random.default_rng(3)
    for _ in range(int(duration * 1.1)):
        st = float(rng.uniform(0, duration - .3)); f0 = float(rng.uniform(500, 1100))
        n = int(.14 * SR); s = int(st * SR); tt = np.arange(n) / SR
        sig = np.sin(2*np.pi*(f0 + 900*tt)*tt) * np.exp(-26*tt) * .05
        buf[s:s+n, 0] += sig; buf[s:s+n, 1] += sig
    for kind, st in sfx:
        if kind == "crash":
            n = int(.9 * SR); s = int(st * SR)
            noise = np.random.default_rng(1).normal(0, 1, n)
            ker = np.ones(60) / 60; noise = np.convolve(noise, ker, mode="same")
            sig = noise * np.exp(-4.5*np.arange(n)/SR) * .5
            buf[s:s+n, 0] += sig; buf[s:s+n, 1] += sig
            tone(buf, st, .8, 65.4, .3, decay=3)
        elif kind == "sparkle":
            for k, nm in enumerate(["C","E","G","C"]):
                tone(buf, st + k*.13, .7, NOTE[nm]*4, .07, decay=5)
        elif kind == "heart":
            tone(buf, st, 1.4, NOTE["C"]*2, .12, decay=1.6)
            tone(buf, st+.25, 1.4, NOTE["E"]*2, .12, decay=1.6)
            tone(buf, st+.5, 1.8, NOTE["G"]*2, .12, decay=1.4)
    # volume envelope (list of (time, gain)) + fades
    tt = np.arange(len(buf)) / SR
    gains = np.interp(tt, [p[0] for p in vol_env], [p[1] for p in vol_env])
    gains *= np.minimum(1, tt / 1.2) * np.minimum(1, (duration - tt) / 2.0)
    buf *= gains[:, None]
    buf = np.tanh(buf * 1.15) * .88
    return buf

def write_wav(path, buf):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((buf * 32767).astype(np.int16).tobytes())

# ---------------- film render ----------------
def render(name, beats, beat_dur, bpm, prog, vol_env, sfx):
    duration = beat_dur * len(beats)
    wav = os.path.join(ROOT, f"_{name}_music.wav")
    write_wav(wav, music(duration, bpm, prog, vol_env, sfx))
    out = os.path.join(ROOT, f"{name}.mp4")
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    total = int(duration * FPS)
    for fi in range(total):
        time_s = fi / FPS
        bi = min(len(beats) - 1, int(time_s // beat_dur))
        scene, mode, caption = beats[bi]
        bt = (time_s - bi * beat_dur) / beat_dur
        img = frame(BASES[scene], bt, mode, seed=fi)
        # crossfade first 0.45s of each beat (except first)
        if bi > 0 and bt * beat_dur < 0.45:
            ps, pm, _ = beats[bi - 1]
            prev = frame(BASES[ps], 1.0, pm, seed=fi)
            img = Image.blend(prev, img, ease(bt * beat_dur / 0.45))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_bubbles(ImageDraw.Draw(ov), time_s)
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        alpha = min(1.0, bt * beat_dur / 0.35, max(0.0, (1 - bt) * beat_dur / 0.35))
        img = draw_caption(img, caption, alpha)
        proc.stdin.write(img.tobytes())
        if fi % (FPS * 10) == 0: print(name, f"{time_s:.0f}/{duration:.0f}s", flush=True)
    proc.stdin.close(); proc.wait()
    os.remove(wav)
    print("DONE", out, "rc", proc.returncode)

TRAILER = [
    ("pano",  "pan_r",    "في أعماق البحر... عالم مليان نجوم"),
    ("hero",  "bounce",   "قابل نجّوم... أصغر نجم في الشعاب!"),
    ("chaos", "shake",    "طاقة ما بتخلصش... وفوضى ما بتقفش!"),
    ("share", "pan_l",    "وصحاب بيحبوه من قلبهم"),
    ("hug",   "zoom_slow","وجدّو صبّور... دايمًا جنبه"),
    ("hero",  "zoom",     "نجّوم النجم... قريبًا!"),
]
EPISODE = [
    ("pano",  "pan_r",    "النهاردة... حفلة الشعاب الكبيرة!"),
    ("hero",  "bounce",   "نجّوم صحي بدري... وعينه بتلمع"),
    ("hero",  "zoom",     "أنا هكون نجم الحفلة!"),
    ("share", "pan_l",    "الصحاب بيجهّزوا المسرح مع بعض"),
    ("chaos", "dance",    "بس نجّوم عايز المسرح كله لوحده!"),
    ("chaos", "shake",    "لفّة... ولفّة... ووقع الميكروفون!"),
    ("chaos", "zoom_out", "المسرح اتكسّر... والحفلة وقفت"),
    ("share", "zoom_slow","جدّو صبّور اتنهّد بحب... وبدأ يصلّح"),
    ("pano",  "pan_l",    "نجّوم بصّ لصحابه... وحسّ بالذنب"),
    ("hero",  "zoom_slow","أنا آسف... أنا بوّظت الحفلة"),
    ("share", "bounce",   "تعالوا نغنّي كلنا مع بعض!"),
    ("share", "zoom",     "النور بقى أحلى لما اتقسّم"),
    ("pano",  "dance",    "والشعاب كلها رقصت وغنّت"),
    ("hug",   "zoom_slow","وفي الآخر... حضن كبير لجدّو صبّور"),
    ("hero",  "zoom",     "النجم الحقيقي... بيشارك نوره"),
]

if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("trailer", "both"):
        render("trailer", TRAILER, 6.7, 112, ["C", "G", "Am", "F"],
               [(0, .9), (33, .9), (36, 1.15), (40.2, 1.0)],
               [("sparkle", 6.7), ("crash", 15.5), ("heart", 27.5), ("sparkle", 34.5)])
    if which in ("episode01", "both"):
        render("episode01", EPISODE, 8.0, 96, ["C", "Am", "F", "G"],
               [(0, .85), (48, .85), (56, .45), (72, .45), (80, .95), (104, 1.1), (120, 1.0)],
               [("sparkle", 8), ("crash", 42), ("heart", 58), ("sparkle", 82), ("heart", 106), ("sparkle", 114)])
