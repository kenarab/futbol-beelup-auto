# Match rosters

Status: implemented, 2026-11-03. Authority: U23 in `docs/SPECIFICATIONS.md`;
contract inherited from HL-001 "Inputs and identities".

## Behavior

Store each owner-supplied team list as `docs/rosters/<beelup-id>.json`, or
`docs/rosters/<date>.json` when no recording exists, tracked in Git because the
owner states these are pseudonyms, not personal data. Keep the
owner's message verbatim next to the parsed fields; the message prevails over
any parsing error.

## Fields and limits

- Player IDs are lowercase aliases. Reuse across matches assumes the same
  pseudonym is the same person; this is not visual identification. Spelling variants
  the owner confirms share one ID and go in `also_written` (clara/Clari).
- Team IDs are match-specific and independent of shirt color. `shirt` is the
  owner's team label, not a per-frame observation; a player's actual shirt may
  differ (for example an Argentina jersey on the white team).
- `list_position` is the order in the message, not a jersey number.
- `owner_player_id`, goalkeeper intervals and reported result remain null/empty
  until the owner supplies them. A reported result is never a video-confirmed
  score. `reported_result.winner` may be known while the score stays null and its
  state `unknown`. A roster links no visible track to any player.
- Displays omit color symbols from player names and head each team `Blanco` or
  `Negro` (U23). The verbatim message keeps the symbols.
- `owner_player_status: owner_implied` marks an owner assignment implied by the
  owner's messages and Git author name, not stated outright. It does not identify
  anyone in video. Inferred team attributions of a result are recorded as such.
- A player's `team` and a team's `shirt` stay null when not supplied;
  `roster_status` marks a list awaiting video review.
- A mention that looks like a real name is replaced in `verbatim` with
  `[mention omitted]` and noted in `redaction`, since rosters are tracked in Git.
- Later owner corrections go in `corrections`, verbatim; earlier text is not edited.
- Team composition changes per match; do not carry a player's team across matches.
- Skill comments stay in the verbatim message as owner opinion; they are not
  parsed into ratings.

## Acceptance and verification

Each file parses as JSON, every player references a declared team, player IDs are
unique, and the parsed players match the verbatim message. Check:

```sh
for f in docs/rosters/*.json; do .venv/bin/python -I -c "import json,sys; r=json.load(open(sys.argv[1])); t={x['id'] for x in r['teams']}; p=r['players']; assert all(x['team'] in t|{None} for x in p) and len({x['id'] for x in p})==len(p) and all(x['alias'] in r['source_message']['verbatim'] for x in p); print(sys.argv[1],len(p),'players ok')" "$f"; done
```

Non-goals: output pages, identity recognition, event detection, schema validation
code.
