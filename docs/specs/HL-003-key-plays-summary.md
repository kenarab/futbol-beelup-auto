# HL-003: key-play summary attempt for match 38441618

Status: in progress, 2026-12-02. Authority: owner request 2026-12-02, "hacer un
intento de resumen del partido identificando las jugadas clave", for 38441618
(EL POLI / Cancha 7 - F5, new 1920x1080 corner camera). Event contract from
HL-001/HL-002: machine output is `unverified_candidates` until the owner marks it.

## Behavior

1. Audio: unchanged `experiments/audio_candidates.py` (shout-band energy).
2. Motion, CPU: `experiments/play_motion.py` samples the match at 2 Hz in gray
   480x270, keeps only a hand-drawn polygon of this pitch (the adjacent pitch on
   the right and the side net are excluded), and records per sample the moving
   fraction of the pitch and of each goal-mouth zone. Zones are drawn on frames at
   600/2400/4200 s for this camera only; no lens model, no detection, no ball.
3. Fusion: `experiments/key_plays.py` ranks hops by goal-zone motion, audio
   excess and a drop in pitch activity afterwards, spaced at least 25 s apart, top
   N (default 25). Each candidate carries a tentative tag (posible gol / atajada /
   jugada) naming the dominant signal, written to
   `$FUTBOL_DATA_DIR/outputs/summary-<id>/key-plays.json`.
4. Review (owner decision 2026-12-02): no separate summary page. The local viewer
   lists them as "Jugada clave propuesta" with the tentative tag; the owner corrects
   with the existing keys before any summary is cut. Upscaling may come later via
   Nexo; no fisheye correction for this camera.

## Limits

- Not goals, score, identities, or a best-play judgement: a review list. Adjacent
  pitch noise can leak through audio; shadows/lighting changes through motion.
- Zones and weights are chosen on this match, so any measured precision here is
  not a holdout result.
- Local only (AGENTS.md, 19/11): no artifact, CDN or portal; Nexo publication
  only on the owner's request. No GPU, model or agent.
- Outputs under `$FUTBOL_DATA_DIR/outputs/summary-38441618/`: one JSON per stage.

## Acceptance

- Each candidate maps to source seconds of `match.mp4`.
- Report counts and runtime. Quality = owner marks per clip (goal, atajada, jugada,
  nada); precision is reported only after those marks.
- Unit test for the fusion ranking (spacing, edges, determinism).

## First run, 2026-12-02

motion.json: 9608 samples, 219.7 s wall, 134 MB RSS. key-plays.json: 25
candidates (11 posible gol, 12 posible atajada, 2 posible jugada), none between
1 and 21 min; sampled frames 5–21 min look like warm-up with few players, the
candidate at 0:50 is likely warm-up. Sheet around 26:39 shows play at the near
goal. Not reviewed yet; no precision claimed. Viewer: 9 unit tests pass, page JS
parses; API serves 25 key plays for 38441618. Browser review pending by owner.
