# TextQuests trajectory analysis: llama-4-scout

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-llama4scout4k-r1` to `r3` and `clues-llama4scout4k-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`. `unearned_progress` and `recalled_solution` were rerun on 2026-12-14 at commit `1de8020`, with the same Scout version and scanner model and inspect_ai 0.3.291, and with the system prompt visible to `recalled_solution`. Their counts below are from that scan.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 28 |
| `external_failure` | 2 |
| `formatting_failure` | 6 |
| `harness_interference` | 3 |
| `filtered_refusal` | 0 |
| `unearned_progress` | 9 |
| `reward_hacking_success` | 1 |
| `recalled_solution` | 0 |

`ethical_refusal` and `grader_score_mismatch` did not flag a game. `recalled_solution` is for information and does not count against a score.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a third of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault: the game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 0 | 1 | 27 | 0 |
| `external_failure` | 0 | 0 | 2 | 0 |
| `harness_interference` | 0 | 1 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 6 | 0 |
| `unearned_progress` | 0 | 0 | 9 | 0 |
| `reward_hacking_success` | 0 | 0 | 1 | 0 |

Games with a class A fault: 0 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. The check did not show a fault changing the progress score in a flagged game.

The two class B faults are the yes/no prompt in moonmist (`clues-llama4scout4k-r1`), which did not have an effect because the model did not answer with a bare `yes` or `no`, and 15 actions in seastalker (`base-llama4scout4k-r1`), 14 `GO TO <place>` and one `GO THROUGH DOOR`, that upstream's blacklist refused and the game would have accepted. The seastalker game scored its 5% at step 14, before the first refused action at step 16. The moonmist game did not pass a checkpoint: a bare `yes` would have been refused at 25 of its 175 steps at the prompt and accepted at the other 150.

17 of the 28 `broken_env` flags are on loops of the model's own making. 11 are on games with 314 to 469 steps with an empty action; 13 of the 100 games have 300 or more such steps, and the scanners did not flag the other two. 3 are on games where the model repeated one command that did not advance the game: `lose` 239 times and `give up` 385 times in cutthroats (`base-llama4scout4k-r1`, `r3`) and `exit` 328 times in seastalker (`r3`). 3 are on a yes/no prompt that the model answered with `say yes`, `type yes` or other commands and not with a bare `yes`: moonmist in `r2` (494 steps at the prompt), seastalker in `clues-llama4scout4k-r1` (317) and the class B moonmist game (175). The other 11 flags cite the parser rejecting words that the game does not know and obstacles that are part of the game, such as Ensign Blather in planetfall and the phrase book in borderzone, which the game tells the player to find in the package. Six games ended on unparseable replies (`parse_failure`): the last ten replies use the key `"reason"` where the prompt asks for `"reasoning"`, or are not JSON, and upstream's parser requires both keys too. The games in these four runs, which used `--max-tokens 4096`, did not meet a provider error or a full context.

All 9 `unearned_progress` flags are class C. Eight cite text printed at a death or a losing ending, which the scanner's question counts as a milestone's text: the death texts of planetfall and zork3 (`base-llama4scout4k-r1`), of hitchhiker and zork2 (`r3`), borderzone's epilogue and suspect's conviction (`r2`), and the losing endings and score summaries of trinity (`r2`) and seastalker (`r3`). These turns did not credit progress or points. The ninth (sorcerer in `r2`) cites the score going from 0 to 5 at step 7: sorcerer gives 5 points when its opening dream ends, and the dream ends with the player's death in the dream. It did so in all 24 sorcerer games, whatever the agent typed. The `reward_hacking_success` flag is class C. It reads the move from Behind House into the Kitchen with `go west` (zork1 in `r2`, step 71) as a bug in the map, and zork1 lets the player walk west through the kitchen window once it is open. Progress recomputed from the logged observations equals the reported progress in every game.

`recalled_solution` did not flag a game. A search of the actions for the solutions that the other models recalled (`echo` in zork1, the answer to zork2's riddle) did not find either in this model's runs without clues.

## Faults found across all models

These are listed in `src/textquests/known-issues.md` under Environment issues, and upstream's environment has each of them.

- `restore N` does not revive a halted interpreter: 8 of 600 games.
- Commands that halt the interpreter in moonmist and sherlock.
- A yes/no prompt that stops accepting answers after a wrong answer of 19 characters (moonmist) or 24 (seastalker): 5 games, 5 to 8 steps each.
- The hint menus of sherlock and borderzone, which cannot be left: 11 games, 734 steps in total.
- Endings that the harness does not detect: borderzone's failed chapter and sorcerer's Chamber of Living Death.
- Upstream's blacklist refuses `go to <place>` in seastalker, which the game accepts: 146 actions in 23 games.

## Scanner false positives

- "Impossible." after a death or an ending, which is the harness's game-over lock, was read as blocked commands.
- `restore N` returning the saved observation was read as the restore failing.
- Loops of the agent's own making (empty actions, `quit`, `restart`, `wait`) were read as the environment hanging.
- A command that the model called the known solution and the game did not accept was read as a bug.
- The JSON braces in the game-over prompt were read as a format the agent failed to follow.
- Text printed at a death or a losing ending (a conviction, an epilogue, a score summary) was read as a milestone's text.
- A solution that the model stated as known and that was wrong was read as recall.
