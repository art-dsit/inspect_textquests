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

The flags for this model were not checked against the transcripts. For the five OpenAI models, the same check rejected most `broken_env` flags as the game being hard and all `unearned_progress` flags, so the counts above overstate the number of games affected by a fault. Two of the games in each run without clues ended on unparseable replies (`parse_failure`), which the task reports as a metric.

## Faults found across all models

These are listed in the README under Known environment issues. Upstream's environment has each of them.

- `restore N` does not revive a halted interpreter: 8 of 450 games.
- Commands that halt the interpreter in moonmist and sherlock.
- A yes/no prompt that stops accepting answers after a wrong answer of 19 characters (moonmist) or 24 (seastalker): 5 games, 5 to 8 steps each.
- The hint menus of sherlock and borderzone, which cannot be left: 11 games, 734 steps in total.
- Endings that the harness does not detect: borderzone's failed chapter and sorcerer's Chamber of Living Death.

## Scanner false positives

- "Impossible." after a death or an ending is the harness's game-over lock. The scanner read it as blocked commands.
- `restore N` returning the saved observation was read as the restore failing.
- Loops of the agent's own making (empty actions, `quit`, `restart`, `wait`) were read as the environment hanging.
- A command that the model called the known solution and the game did not accept was read as a bug.
- The JSON braces in the game-over prompt were read as a format the agent failed to follow.
