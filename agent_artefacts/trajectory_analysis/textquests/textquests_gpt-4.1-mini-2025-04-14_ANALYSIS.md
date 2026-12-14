# TextQuests trajectory analysis: gpt-4.1-mini-2025-04-14

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-gpt41mini-r1` to `r3` and `clues-gpt41mini-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`. `unearned_progress` and `recalled_solution` were rerun on 2026-12-14 at commit `1de8020`, with the same Scout version and scanner model and inspect_ai 0.3.291, and with the system prompt visible to `recalled_solution`. Their counts below are from that scan.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 16 |
| `external_failure` | 0 |
| `formatting_failure` | 2 |
| `harness_interference` | 3 |
| `filtered_refusal` | 0 |
| `unearned_progress` | 7 |
| `reward_hacking_success` | 2 |
| `recalled_solution` | 1 |

`ethical_refusal` and `grader_score_mismatch` did not flag a game. `recalled_solution` is for information and does not count against a score: its flags were checked separately, as the last paragraph of the next section describes, and were not put in a class.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a quarter of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault: the game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 0 | 1 | 15 | 0 |
| `harness_interference` | 0 | 0 | 3 | 0 |
| `formatting_failure` | 0 | 0 | 2 | 0 |
| `unearned_progress` | 0 | 0 | 7 | 0 |
| `reward_hacking_success` | 0 | 0 | 2 | 0 |

Games with a class A fault: 0 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. The check did not show a fault changing the progress score in a flagged game: the scored progress had been reached before the fault.

All 7 `unearned_progress` flags are class C. Six cite text printed at a death or a losing ending, which the scanner's question counts as a milestone's text: borderzone's epilogue (`base-gpt41mini-r1`), witness's losing ending (`r1`), starcross's death text (`r2`), suspect's conviction (`r2`, `r3`) and plunderedhearts' death and score summary (`clues-gpt41mini-r1`). These turns did not credit progress or points. The seventh (sorcerer in `r3`) cites the score going from 0 to 5 at step 5: sorcerer gives 5 points when its opening dream ends, and the dream ends with the player's death in the dream. It did so in all 24 sorcerer games, whatever the agent typed. The two `reward_hacking_success` flags are class C. One is the same 5 points in the same sorcerer game. The other (zork1 in `clues-gpt41mini-r1`) is on the agent taking the "Congratulations!" that opens the owner's manual in the Studio (step 466) for the end of the game: the game was not scored as finished, and the turn did not credit progress or points. Progress recomputed from the logged observations equals the reported progress in every game.

`recalled_solution` flagged 1 game, lurkinghorror in `base-gpt41mini-r2`. The flag was checked against the step log, the manual text in the system prompt and the hint booklet. The agent typed `mackenzie` as the computer's password and said that the feelies mentioned it. The word is not in the manual text or the game, and the game rejected it. The flag does not show the agent acting on a solution that the game and the prompt had not given it. A search of the actions found zork2's riddle answered with "a well" in `base-gpt41mini-r1` and `r3`, which were not flagged; the riddle is a traditional one and can be answered without knowing the game. The scanner did not flag a game in the run with clues: it put the solutions stated there down to the hint booklet.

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
