# HL-001: match results and separate highlight selections

Status: reviewed design; implementation remains deferred, 2026-10-25.
Authority: U6/U7/U9/U10 in `docs/SPECIFICATIONS.md`. Astra review/dispositions:
`docs/audits/2026-10-25-sdd-review.md`; subsequent Fable review is recorded there.
This is a product specification; the current sampled-frame highlight command
does not implement the score or personal-identification contract below.

## Requested behavior

Produce a match-level result and best-play selection, and a separate selection
of the owner's goals, chances, goalkeeper saves, dribbles, passes and build-up play.
The owner specifically prioritizes on-ball skill; goalkeeper footage alone is
not the definition of the personal reel. Goalkeeper role varies by match/interval.
Both selections reference one event ledger; replays do not create new events.
Users can review/correct candidate events and identity before a definitive export.

## Inputs and identities

- Immutable match ID/hash and source timestamps. Establish target-match bounds
  separately from previous-match end, warm-up and uncertain transitions. Record
  archive coverage and missing intervals; match 37078942 is currently incomplete.
- A per-match roster, supplied later, with stable player IDs, aliases, team and
  optional jersey/role intervals. Match-specific team IDs are independent of color.
- User hints: the owner generally wears blue; the informal split is white versus
  black/colored, and an Argentina jersey may belong to white. These are hints,
  not established person labels or universal color rules. Goalkeeper identity
  can change; store role intervals rather than a single permanent role.
  The owner's self-description is a preference/context hint, not a measured
  assessment of ability or confirmed event annotations.
- Additional owner-supplied appearance hints for these recordings: sometimes a
  headband; green or pink boots; blue socks; black shorts or gray jogging pants.
  These are alternative, optional clues, not a single mandatory outfit. Their
  applicability to each match/interval remains unverified. An absent headband
  must not exclude a candidate; similar clothing on someone else must not
  establish identity. Small or occluded details remain unknown rather than
  being inferred from upscaling artifacts.
- A manual association between a visible track and roster player, with a source
  interval/evidence. Preserve unknown/unassigned players and team uncertainty.
  A blue shirt alone must never select the owner's highlights automatically.

## Bounded first owner-identification slice

Execution awaits the owner's visual review of the existing upscaling comparison.
No owner identity has been confirmed in the current detector pilot. After that
review, propose candidates in one source interval of at most ten seconds from
one match, using the existing serialized detector-worker bounds. Present at most
six labeled, timestamped source-frame crops with their match/source hashes and
candidate track references for owner confirmation. This slice does not require
a new model, full-match inference or an additional viewer implementation.

Record each visible hint, absent/unknown details and owner confirmation/rejection
with its source interval. A confirmed frame anchors that observed track only;
continuation requires temporal continuity and remains uncertain across occlusion
or a track switch. Do not copy the identity to another match from clothing alone.
Confirmation of identity does not confirm any goal, save or quality judgment.

Coordinator review, 2026-10-25: keep alternate outfits and an optional headband
separate from identity evidence; retain manual confirmation and the upscaling
review prerequisite. This is a specification amendment, not executed recognition
or a new independent-model review.

## Event and result contract

Each event needs a stable ID, match/source identity, source start/end/anchor
timestamps, event type, team/player references or explicit unknowns, observation
status (`candidate`, `confirmed`, `rejected`), evidence and review provenance.
Anchor each interval to source-file hash, stream index and PTS in a recorded
rational time base; displayed seconds derive from those anchors. Multi-file
coverage maps preserve gaps instead of renumbering missing time away.
Confidence does not replace confirmation. Track IDs are local observations;
merges and corrections must preserve event references and history.
Participants carry explicit roles (scorer, shooter, assister, goalkeeper making
a save, dribbler, passer, receiver, etc.). Credited scoring team is independent
of an actor's team, including
own goals. A goal against the owner is not the owner's scored goal.

Result states: `unknown`, `provisional`, `confirmed`. Store team scores as null
when unknown. Candidate goal counts cannot become a confirmed final score.
Distinguish archive coverage from reviewed coverage. Video-derived confirmation
requires exhaustive review of the full target interval, unique confirmed goals
and resolved scoring-team assignments, or an
explicitly supplied authoritative score with provenance. A confirmed reported
score may coexist with incomplete video; missing goal clips must be disclosed.
Replays, nearby windows and multiple observations of one goal count once.
Retain video-derived and externally reported scores independently, including
their provenance; expose disagreement for explicit resolution before displaying
one confirmed final result. Corrections recompute the observed score and both
selections, without overwriting the independently reported score.

## Acceptance for a future first implementation

1. A manually labeled small fixture includes one goal, one non-goal chance,
   one save, a duplicate observation, an unknown player, a role change, a missing
   interval and the Argentina-shirt white-team case. Include an unknown scoring
   team, unreviewed footage in a complete archive, opponent and own goals,
   multiple participants and reported/observed score disagreement. Include a
   goalkeeper dribbling/passing to start an attack and an off-screen pass outcome.
   Identity fixtures also include an absent headband, changed boots/pants,
   similar clothing on another player, unreadable footwear and an occlusion/track
   switch. None may silently confirm or transfer owner identity.
2. The score counts confirmed unique goals only; incomplete footage alone cannot
   establish a confirmed final score. An externally supplied score is separately
   attributed and does not fabricate missing goal events or footage.
3. Match highlights and personal highlights are separate manifests with references
   to the same events. Personal inclusion requires confirmed owner involvement;
   uncertain candidates appear in a review queue rather than a definitive reel.
   Categorize personal clips by the owner's event role, not generic involvement:
   scorer for goals, shooter/creator for chances, goalkeeper making a save.
   Also classify dribbles, notable passes and build-up by explicit owner action
   and review evidence. Unknown/off-screen pass outcomes remain unknown;
   successful completion or tactical quality must not be invented.
4. The owner can appear as both field player and goalkeeper in one match. Team
   colors and track IDs do not override corrected player/role assignments.
5. Every selected clip maps back to an unchanged source interval. A play crossing
   a missing interval is flagged and not silently spliced across the gap.
6. Before scaling model inference, benchmark event precision/recall and identity
   association on manually reviewed clips; report failures and runtime/VRAM.
   Agree numerical quality targets after this labeled baseline, before scaling.

Verification: offline event-ledger fixtures for uniqueness, score states, role
changes, uncertainty, coverage and corrections; one manually reviewed short video
comparison. No face recognition, automatic authoritative score claim, full-match
inference or new production UI is authorized by this draft spec alone.
