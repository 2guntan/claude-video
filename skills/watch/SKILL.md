---
name: watch
version: "0.3.0"
description: Watch a video (URL or local path). Downloads with yt-dlp, extracts auto-scaled frames with ffmpeg (individually or as labeled contact sheets), pulls the transcript from captions (or Whisper API fallback), and hands the result to Claude so it can answer questions about what's in the video.
argument-hint: "<video-url-or-path> [question]"
allowed-tools: Bash, Read, AskUserQuestion
homepage: https://github.com/bradautomates/claude-video
repository: https://github.com/bradautomates/claude-video
author: bradautomates
license: MIT
user-invocable: true
---

# /watch

You don't have a video input; this skill gives you one. A Python script downloads the video, extracts frames as JPEGs, gets a timestamped transcript (native captions first, Whisper API fallback), and prints frame paths for you to `Read`.

## Resolve `SKILL_DIR` (before any command)

Set `SKILL_DIR` to the absolute path of the directory containing THIS SKILL.md you just Read — the scripts are always at `SKILL_DIR/scripts/`. This works on every harness with no environment variables. Guard once:

```bash
SKILL_DIR="<directory of the SKILL.md you Read>"
[ -f "$SKILL_DIR/scripts/watch.py" ] || { echo "ERROR: wrong SKILL_DIR=$SKILL_DIR" >&2; exit 1; }
```

On Windows substitute `python` for `python3` in every command (the Windows `python3` is a Store stub).

## Step 0 — Setup preflight

First `/watch` of a session:

```bash
python3 "${SKILL_DIR}/scripts/setup.py" --json
```

- `can_proceed: true` and `first_run: false` → proceed to Step 1 silently (keyless installs are allowed; never announce "setup is complete").
- `first_run: true` → follow the `agent_instructions` list in the JSON output, in order.
- `can_proceed: false`, `first_run: false` → environment regressed; run the installer `python3 "${SKILL_DIR}/scripts/setup.py"` (idempotent), then proceed. Don't re-ask preferences.

Follow-up `/watch` calls in the same session: skip Step 0 entirely.

## When to use

- User pastes a video URL (YouTube, Vimeo, X, TikTok, Twitch, most yt-dlp sites) or points at a local video file and asks about it.
- User types `/watch <url-or-path> [question]`.

## How to invoke

**Step 1 — parse input.** Separate the source (URL/path) from the question.

**Step 2 — run:**

```bash
python3 "${SKILL_DIR}/scripts/watch.py" "<source>"
```

Flags:

- `--detail transcript|efficient|balanced|token-burner` — fidelity dial (default from `WATCH_DETAIL`, normally `balanced`). `transcript` = no frames, skips video download when captions exist; `efficient` = fast keyframes, cap 50; `balanced` = scene-aware, cap 100; `token-burner` = scene-aware, uncapped (soft warning past 250 frames).
- `--grid CxR` (e.g. `3x3`) — tile frames into contact sheets with `t=MM:SS` burned into each cell. **Use this by default for videos over ~3 minutes**: reading a few sheets costs a fraction of the tokens of reading every frame, and you can re-run `--timestamps` at full resolution for the cells that matter.
- `--start T` / `--end T` — focus on a section (`SS`, `MM:SS`, or `HH:MM:SS`); fps auto-densifies, transcript auto-filters, timestamps stay absolute. Use whenever the user names a moment, or for any >10 min video where the question is about a specific part.
- `--timestamps T1,T2,…` — force a frame at each absolute time. Use after reading the transcript to capture deictic moments ("look here", "as you can see") that visual selection misses — your judgment call, not a regex. Cue frames are pinned (never evicted by the cap); with `--detail transcript` they become the only frames. For URLs, point re-runs at the downloaded file in the work dir to avoid re-downloading.
- `--max-frames N` — override the detail cap.
- `--resolution W` — frame width, default 512. Bump to 1024 only to read on-screen text (~4x image tokens per frame).
- `--sub-langs 'fr.*,en.*'` — caption languages to request (default `WATCH_SUB_LANGS` or `en.*`). Set this for non-English videos so free captions are used instead of paid Whisper. Never `all`.
- `--fps F` (clamped to 2), `--out-dir DIR`, `--whisper groq|openai`, `--no-whisper`, `--no-dedup` (keep near-duplicate frames).

**Step 3 — Read the images.** Read every frame or sheet path the report lists, in a single message (parallel tool calls). Everything is chronological with absolute `t=MM:SS` timestamps.

**Step 4 — answer.** Combine frames (what's on screen) with the transcript (what's said; header shows `captions` vs `whisper (…)`). Answer the question citing timestamps, or summarize structure, key moments, and spoken content if none was asked. At `transcript` detail, still synthesize a summary — never paste the raw transcript; offer it only if asked. If the report says the transcript was written to `transcript.md` (long videos), Read or Grep that file for the sections you need instead of loading it all.

**Step 5 — clean up.** `rm -rf <work dir>` unless follow-ups are likely.

## Frame budgets

Best accuracy under 10 minutes; the script targets a frame budget by duration (≤30s → ~12-30, 1-3min → ~60, 3-10min → ~80, >10min → cap, sparse + warning), never sampling above 2 fps. Focused ranges get denser budgets (≤15s → 2 fps, 60-180s → ~0.6 fps). If a long video gets a sparse-scan warning, offer to re-run focused on a section.

## Two-pass triage (recommended for long or unknown videos)

1. `--detail efficient --grid 3x3` — cheap labeled overview sheets + transcript.
2. Read the sheets and transcript; identify the moments that matter (including transcript cues the presenter flags).
3. Re-run `--timestamps 4:32,7:10 --resolution 1024` against the downloaded file for full-res detail.

This typically answers detailed questions at 30-50% of the token cost of a single full-frame pass.

## Transcription

1. **Native captions** (free, preferred) — yt-dlp, languages from `--sub-langs`/`WATCH_SUB_LANGS`.
2. **Whisper API fallback** — audio extracted at ~0.5 MB/min and uploaded to Groq (`whisper-large-v3`, preferred) or OpenAI (`whisper-1`). Keys live in `~/.config/watch/.env`. Audio over 25 MB is chunked automatically; failed chunks yield a partial transcript (noted on stderr).

## Failure modes

- **Preflight failed** → run the installer; for keys use AskUserQuestion, write to `~/.config/watch/.env`.
- **No transcript** → proceed frames-only and tell the user; setup hint is printed.
- **Download fails** → if login-required or region-locked, tell the user plainly; don't retry.
- **Whisper fails** → error on stderr; retry with the other backend (`--whisper openai`/`groq`).

## Token efficiency

Frames dominate cost: ~80 frames at 512px ≈ 50-80k image tokens; transcripts are cheap. Prefer `--grid` for overviews, `--start/--end` for named moments, 1024px only when reading text. **Never re-run the script for follow-ups about a video you already watched this session** — answer from context.

## Security

Everything runs locally except Whisper: only the extracted audio (never the video) is uploaded, only when captions are missing and Whisper is enabled. yt-dlp requests public data only — no logins, no cookies. Keys are stored at `~/.config/watch/.env` (0600), sent only to their own provider, never logged. Working files stay in the work dir — clean up per Step 5. Full details and bundled-script inventory: see the repository README. Review scripts before first use.
