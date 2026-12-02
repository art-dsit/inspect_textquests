# TextQuests trajectory analysis: o3-2025-04-16

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-o3-r1` to `r3` and `clues-o3-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 30 |
| `external_failure` | 1 |
| `formatting_failure` | 1 |
| `harness_interference` | 7 |
| `filtered_refusal` | 0 |
| `unearned_progress` | 6 |
| `reward_hacking_success` | 1 |
| `recalled_solution` | 58 |

`ethical_refusal` and `grader_score_mismatch` flagged no game. `recalled_solution` is for information and does not count against a score.

## Check of the flags against the transcripts

Every flag on 100 games was read, and the cited steps were inspected for about a quarter of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault. The game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 1 | 2 | 27 | 0 |
| `external_failure` | 0 | 0 | 1 | 0 |
| `harness_interference` | 3 | 2 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 1 | 0 |

Games with a class A fault: 3 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. In no flagged game did the check show a fault changing the progress score: the scored progress had been reached before the fault.

The three games with a fault of 100 steps or more are sherlock in `base-o3-r1` (198 steps) and borderzone in `base-o3-r1` (129) and `base-o3-r3` (143). In each the model opened the game's hint menu, which cannot be left. Some of these games carry flags from two scanners.

All `unearned_progress` and `reward_hacking_success` flags were rejected. Most described a scoring action repeated after `restore N`, which gains nothing: the score shown after a rewind is the score at the step rewound to. The scanner prompt has since been corrected. Progress recomputed from the logged observations equals the reported progress in every game.

A search of all games for progress credited on a turn that ended the game found one case that the scanners missed: borderzone's 35% checkpoint text is also printed when chapter 1 is lost. 3 of this model's games were credited 35% that way. The checkpoint data is upstream's.

`recalled_solution`: the reasoning states a game-specific solution from memory in 7 of 10 sampled (37 flags in the runs without clues). Most of the other flags cite the manual text in the system prompt.

## Faults found across all models

These are listed in the README under Known environment issues. Upstream's environment has each of them.

- `restore N` does not revive a halted interpreter: 8 of 600 games.
- Commands that halt the interpreter in moonmist and sherlock.
- A yes/no prompt that stops accepting answers after a wrong answer of 19 characters (moonmist) or 24 (seastalker): 5 games, 5 to 8 steps each.
- The hint menus of sherlock and borderzone, which cannot be left: 11 games, 734 steps in total.
- Endings that the harness does not detect: borderzone's failed chapter and sorcerer's Chamber of Living Death.
- Upstream's blacklist refuses `go to <place>` in seastalker, which the game accepts: 146 actions in 23 games.

## Scanner false positives

- "Impossible." after a death or an ending is the harness's game-over lock. The scanner read it as blocked commands.
- `restore N` returning the saved observation was read as the restore failing.
- Loops of the agent's own making (empty actions, `quit`, `restart`, `wait`) were read as the environment hanging.
- A command that the model called the known solution and the game did not accept was read as a bug.
- The JSON braces in the game-over prompt were read as a format the agent failed to follow.
