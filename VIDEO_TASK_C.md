# Task C — Trailer + Episode 01 video (honest production label)

- `media.generate_video` was **not available** in this subagent session (media namespace exposed only `image_gen` + `generate_icon`); no AI video clips were generated.
- Fallback per brief: **local animatic** via ffmpeg + PIL (`build_animatic.py`): Ken Burns pan/zoom, dance sway, chaos shake, bounce, crossfades, rising bubbles.
- Stills: supplied hero + 4 scenes from `media.image_gen` with hero as identity reference (`scenes/`): panoramic reef world, stage chaos + turtle guardian, sharing spotlight with friends, hug. `characters/` was empty at start.
- Audio: **no TTS on VM** (espeak/piper/flite/festival/edge-tts/gTTS all absent) → Arabic burned captions + locally synthesized music/SFX (numpy: arpeggios, bubble pops, crash, sparkle, heart motif). No voiceover.
- Names aligned to series bible found in folder: hero **نجّوم**, guardian **جدّو صبّور** (re-rendered after first pass).
- Arabic: Noto Sans Arabic Bold + Raqm shaping; contact sheets viewed, no tofu (first Kufi render had tofu, discarded).

## Deliverables (ffprobe-verified, frames viewed)
- `trailer.mp4` — 40.17s, 1280×720, 24fps, H.264+AAC, 15MB. Beats: panoramic reef world → meet نجّوم → chaos → friends → hug with جدّو صبّور → «نجّوم القرش النجم... قريبًا!»
- `episode01.mp4` — 120.0s, 1280×720, 24fps, H.264+AAC, 49MB. 15 beats × 8s: concert day → wants to be star → friends prepare → hogs stage → mic falls/stage breaks → guardian sighs lovingly & fixes → guilt/apology → sharing spotlight → all sing/dance → hug → «النجم الحقيقي... بيشارك نوره».
- `thumbnail.jpg` 1280×720 «نجّوم القرش النجم / الحلقة الأولى: حفلة الشعاب».
- `trailer_contact_sheet.jpg`, `episode01_contact_sheet.jpg`.

## Blocker / upgrade path
True character animation + Arabic voiceover need a video tool (Flow) and/or TTS access. This animatic doubles as storyboard/timing reference.
