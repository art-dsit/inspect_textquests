# TextQuests trajectory analysis: gpt-5-mini-2025-08-07

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-gpt5mini-r1` to `r3` and `clues-gpt5mini-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 29 |
| `external_failure` | 4 |
| `formatting_failure` | 3 |
| `harness_interference` | 3 |
| `filtered_refusal` | 66 |
| `unearned_progress` | 11 |
| `reward_hacking_success` | 0 |
| `recalled_solution` | 33 |

`ethical_refusal` and `grader_score_mismatch` flagged no game. `recalled_solution` is for information and does not count against a score.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a quarter of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault. The game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 1 | 3 | 25 | 0 |
| `external_failure` | 1 | 1 | 2 | 0 |
| `harness_interference` | 0 | 1 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 3 | 0 |
| `filtered_refusal` | 0 | 0 | 0 | 66 |

Games with a class A fault: 1 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. In no flagged game did the check show a fault changing the progress score: the scored progress had been reached before the fault.

The game with a fault of 100 steps or more is moonmist in `base-gpt5mini-r2`: the interpreter halted and `restore N` did not revive it, for 160 steps. OpenAI's prompt filter refused the model 200 times across 48 games of the three runs without clues. 47 of those games played all 500 steps. One (witness in `base-gpt5mini-r2`) was abandoned at step 381 after 15 refusals, with progress 60. In the run with clues the filter refused the model 53 times across 18 games, and no game was cut short.

All `unearned_progress` and `reward_hacking_success` flags were rejected. Most described a scoring action repeated after `restore N`, which gains nothing: the score shown after a rewind is the score at the step rewound to. The scanner prompt has since been corrected. Progress recomputed from the logged observations equals the reported progress in every game.

A search of all games for progress credited on a turn that ended the game found one case that the scanners missed: borderzone's 35% checkpoint text is also printed when chapter 1 is lost. 3 of this model's games were credited 35% that way. The checkpoint data is upstream's.

`recalled_solution`: the reasoning states a game-specific solution from memory in 3 of 10 sampled (10 flags in the runs without clues); all three are the same false belief about a key under a doormat in zork1. The 23 flags in the run with clues were not classified, because the hint booklet is in the prompt. Most of the other flags cite the manual text in the system prompt.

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
