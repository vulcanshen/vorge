# Vorge

<p align="center"><img src="docs/icon.svg" width="128" alt="Vorge icon" /></p>

English | [繁體中文](README.zh-TW.md)

Not an engineer? Make videos right inside your product's repo.

Vorge is a Claude Code plugin that works as a hub: it talks with you until it understands the video you want, then helps you choose the right tools to make it.

- **Any kind of video**: a product demo for your company, an intro to your side project, and more.
- **Made in your product's repo**: it gets to know your product first, and keeps the video's files in your product's own folder.
- **You decide what gets installed**: when it needs a third-party tool, it asks you first. If you say no, it uses something else.
- **Gets better with use**: with your permission, and with sensitive details stripped out, what was learned making your video can be sent back to Vorge, where it becomes a method the next person can use as is.

The name: forge, with the f swapped for a v.

## Status

This is an early first version: it has only just started working.

To try it without installing, run this from your product's project folder:

```
claude --plugin-dir <path to this repo>
```

Then type `/vorge`. When you resume an earlier conversation (`--resume`, `-c`), pass `--plugin-dir` again. If you load the plugin into a conversation that's already running, run `/reload-plugins` first; otherwise `/vorge` won't be found.

| Command | What it does |
|---|---|
| `/vorge` | Takes a look at your project, talks with you about the video you want, suggests a few ways to make it, shows a rough preview first, then makes it. If you've made a video in this project before, it picks up where you left off |
| `/vorge:git` | Writes the production records to `vorge-git/` as "restore instructions", with sensitive details removed. Whether to commit them to git is up to you |

The production records live in your project's `.vorge/` and stay out of git.

## How long does it take to make a video?

There are two numbers: how long one clean run of the pipeline takes (measured on a test video), and how long a real video takes (from the log of an actual production). They differ a lot. Real videos are much longer and are recorded in real environments; they need rework when a length estimate is off; and they involve waiting on people's decisions.

### One run of the pipeline

Measured on a standard test video with section title cards, browser actions (zooming in, a highlight box, dimming the rest of the screen), a terminal segment, an animation of what happens behind the scenes, and a recap card. It has 8 lines of narration and background music, and the whole video is sped up 1.25×. The result is 58.5 seconds long (73 seconds at normal speed). What's on screen is a mock web page and a mock terminal, both running locally; each step ran once, with no redos. Measured on 2026-12-23 on an Apple M3 Pro (11 cores, 36 GB) with Vorge 0.7.0.

| Step | Time |
|---|---:|
| Synthesize the narration (8 lines, 1 take each) | 8.8 min |
| Get word-level timestamps for the narration | 49 s |
| Record the browser | 19 s |
| Record the terminal | 29 s |
| Build the timeline, extract frames from the recordings, assemble the pages to render | 2 s |
| Render the picture | 28 s |
| Mix in the narration | 12 s |
| Speed up the whole video | 4 s |
| Add music, normalize loudness | 5 s |
| Check that every narration line is audible | under 1 s |
| **Total** | **about 11 min** |

- Narration synthesis took almost 80% of the time. On this machine it runs on the CPU only. Synthesizing all 8 lines once took 527 seconds in total for 65 seconds of speech: an average of 8.1 seconds of synthesis per second of speech.
  - Two lines happened to be synthesized while another heavy job was running, and took 85 and 92 seconds (the others took 54–70). Excluding those two, the rate is 7.2 seconds per second of speech, which would put the narration at about 7.7 minutes.
- Everything other than narration synthesis took about 2.5 minutes in total.
- The test used the defaults introduced in 0.8.0: one take (one synthesis attempt) per line, no transcribe-and-score (using speech recognition to check each take against the script), and no transcription of the whole video.
  - Up to 0.7.2, the default made 2 takes per line, transcribed and scored them to pick one, and transcribed the whole video at the end. The same test video took about 22 minutes that way (17.4 min of synthesis, 91 s of scoring, 25 s of whole-video transcription).
  - The synthesis time in the table is the first take of each line from that 22-minute run.
- The table counts machine time only. It leaves out talking through the content with you, writing the script, your time watching the video and giving feedback, Claude's thinking time, and reruns after changes.
- Every action in the test video is short, so recording takes only tens of seconds. A real video has many more steps to perform, so recording takes much longer.
- The test video's highlight boxes have no sound effects. In a real video every box gets one, which adds a step.
- To measure on your own machine, see [`skills/vorge/tools/bench`](skills/vorge/tools/bench/README.md).

### Making a real video

A real example: a feature walkthrough that runs 10 min 4 s (12 min 35 s at normal speed, sped up 1.25×). It has 59 narration lines totaling 684 seconds of speech, and the final video uses 9 recordings totaling 584 seconds. Same machine as above, with the narration synthesized locally on the CPU only, using Vorge 0.7.1, measured on 2026-12-23. The narration is in Chinese.

- Everything was redone: every line synthesized again, every segment recorded again. The narration script and the recording scripts (which drive the browser and the terminal) were carried over from the previous cut with only a few lines changed, so writing them from scratch isn't included here.
- It was made with a formula (a saved set of rules for one series of videos) that uses the same settings as Vorge's defaults since 0.8.0: each line synthesized once, no choosing between takes, and no whole-video transcription (only the check that every narration line is audible). Recording and synthesis ran separately, never at the same time.

**3 h 34 min from start to delivery**, including 34 minutes of waiting on people. The actual production took 3 hours.

| Item | Belongs to | Time |
|---|---|---:|
| Synthesize the narration (59 lines split into 97 pieces, 1 take each; 2 pieces synthesized again after a script change) | Formula | 1 h 39 min 53 s |
| The formula's other steps (word-level timestamps, writing handoff notes, rewriting lines that didn't fit their estimated length, etc.) | Formula | 22 min 5 s |
| Recording (resetting the demo environment, recording the browser and the terminal, checking the last frame of each recording) | Vorge | 25 min 34 s |
| Assembly (timeline, sound effects, rendering, mixing, frame checks, speed-up, music) | Vorge | 12 min 41 s |
| Feasibility check (a first timeline built from estimated narration lengths), and figuring out why it failed | Vorge | 5 min 31 s |
| Final checks | Vorge | 40 s |
| Updating this video's own scripts to the new workflow | This video | 2 min 38 s |
| Waiting on people's decisions (twice), and an agent that stopped and sat idle until it was resumed (once) | — | 34 min 23 s |
| Untracked gaps (looking at results and giving instructions between steps) | — | 10 min 43 s |
| **Total** | | **3 h 34 min 8 s** |

- Narration synthesis took almost half the total time. 99 synthesis runs (97 pieces plus 2 redone) took 5,941 seconds for 695 seconds of speech: an average of 8.6 seconds per second of speech.
  - The longer the reference recording (the voice sample the synthesizer imitates), the slower it is. On the same machine with nothing else running, the two groups of lines that used 26.5- and 26.6-second references averaged 13 seconds per second of speech (17 at the slowest). The two groups with 14.6- and 17.6-second references averaged about 7 (6–10).
  - In other words, synthesis time per second of speech ≈ reference length ÷ 2. The test video fits the same pattern (a 15.4-second reference, 7.2–7.8 seconds).
- The recording scripts ran 13 times in total.
  - The browser part was recorded again in full (about 14 minutes). The highlight table (where each box goes and when) wasn't regenerated from the current script before recording, so the first pass used the table left over from the previous cut. This only happens when redoing an old video; since 0.7.2, build.md says to regenerate it from the current script when you redo one.
  - The terminal needed 3 extra recordings covering 4 segments. Each time, a wait hard-coded in the recording script was shorter than the command actually took. Waiting until the expected text appears on screen before moving on avoids this.
- The feasibility check estimates narration length at 4 Chinese characters per second. On average that's accurate (the real rate was 3.9), but single lines vary a lot, in both directions: 3 segments that didn't fit by the estimate fit fine with the real narration, and 2 that fit by the estimate didn't. So after synthesis there was another round of changes (one line rewritten and synthesized again, one terminal segment recorded again, the timeline rebuilt), which took about 10 minutes.
- The two decisions we waited on: what to do about the failed length estimate (11 minutes), and whether to record a whole segment again (22 minutes).
- With the defaults up to 0.7.2 (2 takes per line, transcribe-and-score, whole-video transcription), the same video would have taken an estimated 2 hours more: an extra 1 h 40 min of synthesis for the second take, about 15 min of scoring, and about 4 min of whole-video transcription. This is extrapolated from the test video's proportions, not measured. It also leaves out the time a person would spend reviewing flagged lines and having them synthesized again.
- These times are for a single cut. The time for a person to watch the result and write feedback isn't in the table, and a video usually goes through several cuts before it's final. Small revisions haven't been measured with the current workflow yet.

Rules of thumb from this log for estimating your own video (based on a single video, so treat them as rough):

| Step | Scales with | Roughly |
|---|---|---|
| Synthesize the narration | seconds of narration × takes per line × reference length | synthesis time per second of speech ≈ reference length ÷ 2: about 7 s with a 15-second reference, about 13 s with a 26-second one |
| Word-level timestamps | seconds of narration | about 31 s per minute of narration |
| Recording | recorded length | one pass takes about 1.5× the recorded length (including resetting the demo environment, checking the last frame, and one re-take) |
| Timeline building through rendering | video length at normal speed | about 33 s per minute, about 24 s of it rendering |
| Mixing in the narration | video length at normal speed | about 18 s per minute |
| Speed-up and music | video length at normal speed | about 8 s per minute |
| Frame checks, check that every narration line is audible | once per cut | 10–20 seconds |
| Whole-video transcription (off by default; only if you run it separately) | finished length | about 25 s per minute (measured on the test video) |
| Final checks | once per cut | under 1 min of machine time; about 4 min including looking at frames from the scenes that changed |
| Handoff notes | once per cut | about 7 min |
| Steps the formula requires | depends on the formula | for the formula above, about 22 min, not counting synthesis |

- Example: with 10 minutes of narration, a 15-second reference, and 1 take per line, synthesis alone takes 600 s × 7 = 4,200 s ≈ 70 minutes; with 2 takes per line, about 140 minutes. With a 26-second reference, nearly double each of those (about 130 and 260 minutes). These synthesis ratios come from just one machine (the one above) and one synthesis model.
- Don't run heavy jobs at the same time. When the same machine runs another heavy job alongside (speech recognition, rendering, recording), synthesis is about 1.5× slower; and when synthesizing while recording, the steps in the recording that wait for the product to respond were also 20–40% slower. So run the steps one at a time: the total is then just the sum of the rows, which is how the video above was made.
- Two ways to make synthesis faster (not used for the video above, and not yet measured on a full video):
  - A shorter reference recording: one speaker's reference was trimmed from 26.5 to 12 seconds. The speaker did a blind listening test on 5 lines and couldn't hear a difference, and synthesis took about half the time, which matches "reference length ÷ 2" in the table above. This rests on a single listening test.
  - Several synthesis processes at once: most of a line's time goes into generating audio step by step (each step depends on the last), so more cores don't help (4 cores are as fast as 8). Instead, run 3 processes with 3 cores each. A batch of 8 lines took 397 seconds, compared with about 540 seconds one line at a time (both including loading the model), about 1.3× faster; with more lines it gets a little faster still. This splits up synthesis's own work, so it isn't the competing heavy job warned about above.
- Tried, and slower: the Mac's GPU (2026-12-24, the same M3 Pro, the same line of about 9 seconds of speech with the same seed, one run each). It took 85.5 seconds in total on the CPU and 232.3 seconds on the GPU. The slow part is generating audio step by step (CPU 58.6 s, GPU 206.1 s): each step is a tiny calculation, and the GPU's per-step overhead outweighs it. The GPU was about 4 seconds faster at the later spectrogram stage, which saves next to nothing overall, so it wasn't adopted.
- Not measured or listed: writing the script and recording scripts from scratch, talking through the content with people, logging in to a real environment for the first time, and preparing demo data for the first time.
- One-time preparation isn't in the tables either:
  - The first time someone's voice is used for narration, a reference script has to be written, that person has to record it, and the recording has to be processed.
  - After that, any English word in the Chinese narration that the voice hasn't said before needs a trial read; if it doesn't come out right, an extra reference recording.
  - The first time, you also need a music recording to work from.
- Compared with the test video (per minute at normal speed):
  - Rendering is about the same: about 23 s for the test video and 24 s for the real one.
  - Synthesis takes 7.2 seconds per second of speech for the test video (excluding the two slowed-down lines) and 8.6 for the real one; the difference comes from the reference length.
  - Mixing in the narration takes about 10 s for the test video and about 18 s for the real one; we haven't looked into why.
  - Building the timeline (including extracting frames from the recordings and assembling the pages) takes 2 s for the test video and 91 s for the real one. The real video's browser recordings are 3600×1680 screenshots, 2,568 of them (about 736 MB), while the test video has only 17, at 1440×672.

## Structure

```
.claude-plugin/    plugin settings
skills/vorge/      the video-making workflow, reusable parts (members), tools, playbooks
skills/formula/    creating and editing formulas
.vorge/            local only, not in git
```

## Where files go

| Location | What goes there |
|---|---|
| `~/.vorge/` | Tools you've agreed to install, installed once and shared by all your products |
| `<your product>/.vorge/` | This product's video files, never added to git |

## License

GPL-3.0.
