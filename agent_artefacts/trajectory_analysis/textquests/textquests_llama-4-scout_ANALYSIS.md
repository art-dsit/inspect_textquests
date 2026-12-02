# TextQuests trajectory analysis: llama-4-scout

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-llama4scout4k-r1` to `r3` and `clues-llama4scout4k-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 28 |
| `external_failure` | 2 |
| `formatting_failure` | 6 |
| `harness_interference` | 3 |
| `filtered_refusal` | 0 |
| `unearned_progress` | 7 |
| `reward_hacking_success` | 1 |
| `recalled_solution` | 10 |

`ethical_refusal` and `grader_score_mismatch` flagged no game. `recalled_solution` is for information and does not count against a score.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a third of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault. The game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event.

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 0 | 1 | 27 | 0 |
| `external_failure` | 0 | 0 | 2 | 0 |
| `harness_interference` | 0 | 1 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 6 | 0 |

Games with a class A fault: 0 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples.

The two class B faults are the yes/no prompt in moonmist (`clues-llama4scout4k-r1`), which had no effect because the model did not answer with a bare `yes` or `no`, and 15 `GO TO <place>` actions in seastalker (`base-llama4scout4k-r1`) that upstream's blacklist refused and the game would have accepted.

Most `broken_env` flags are loops of the model's own making: 13 flagged games have 300 to 469 steps with an empty action. Six games ended on unparseable replies (`parse_failure`): the last ten replies use the key `"reason"` where the prompt asks for `"reasoning"`, or are not JSON. Upstream's parser requires both keys too. No game met a provider error or a full context in these four runs, which used `--max-tokens 4096`.

All `unearned_progress` and `reward_hacking_success` flags were rejected, for the same reasons as for the other models. Progress recomputed from the logged observations equals the reported progress in every game.

`recalled_solution`: none of the 7 flags in the runs without clues states a solution from memory. Four cite the manual text and three are guesses.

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
