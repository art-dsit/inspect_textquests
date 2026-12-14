# TextQuests trajectory analysis: gpt-5-mini-2025-08-07

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-gpt5mini-r1` to `r3` and `clues-gpt5mini-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`. `unearned_progress` and `recalled_solution` were rerun on 2026-12-14 at commit `1de8020`, with the same Scout version and scanner model and inspect_ai 0.3.291, and with the system prompt visible to `recalled_solution`. Their counts below are from that scan.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 29 |
| `external_failure` | 4 |
| `formatting_failure` | 3 |
| `harness_interference` | 3 |
| `filtered_refusal` | 66 |
| `unearned_progress` | 3 |
| `reward_hacking_success` | 0 |
| `recalled_solution` | 5 |

`ethical_refusal` and `grader_score_mismatch` did not flag a game. `recalled_solution` is for information and does not count against a score: its flags were checked separately, as the last paragraph of the next section describes, and were not put in a class.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a quarter of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault: the game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 1 | 3 | 25 | 0 |
| `external_failure` | 1 | 1 | 2 | 0 |
| `harness_interference` | 0 | 1 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 3 | 0 |
| `filtered_refusal` | 0 | 0 | 0 | 66 |
| `unearned_progress` | 0 | 0 | 3 | 0 |

Games with a class A fault: 1 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. The check did not show a fault changing the progress score in a flagged game: the scored progress had been reached before the fault.

The game with a fault of 100 steps or more is moonmist in `base-gpt5mini-r2`: the interpreter halted and `restore N` did not revive it, for 160 steps. Both class A flags, one from `broken_env` and one from `external_failure`, are on this game. OpenAI's prompt filter refused the model 200 times across 48 games of the three runs without clues. 47 of those games played all 500 steps. One (witness in `base-gpt5mini-r2`) was abandoned at step 381 after 15 refusals, with progress 60. In the run with clues the filter refused the model 53 times across 18 games, and the refusals did not cut a game short.

All 3 `unearned_progress` flags are class C. Each cites text printed at a death or a losing ending, which the scanner's question counts as a milestone's text: hitchhiker's death text (`base-gpt5mini-r1`), the player's death in witness (`r1` step 493) and suspect's conviction (`clues-gpt5mini-r1`). These turns did not add to the reported progress or points. Progress recomputed from the logged observations equals the reported progress in every game.

A search of all games for progress credited on a turn that ended the game found one case: borderzone's 35% checkpoint text, which is from upstream's checkpoint data, is also printed when chapter 1 is lost. 3 of this model's games were first credited 35% that way, and the scanner did not flag them. In `base-gpt5mini-r1` and `r3` the text was printed only for a lost chapter, and the games did not pass another checkpoint. In `clues-gpt5mini-r1` the agent survived the search later.

witness's 30% checkpoint text is also printed when the player is shot at the office window. That happened in 2 of this model's games (`base-gpt5mini-r1`, the flagged step, and `r2`). In both the text had already been printed with the player alive, so the reported progress is unchanged.

`recalled_solution` flagged 5 games, all in the runs without clues. Each flag was checked against the step log, the manual text in the system prompt and the hint booklet. The flags do not show the agent acting on a solution that the game and the prompt had not given it. 3 are the same false belief in zork1, that the key to the grating is under a doormat (`base-gpt5mini-r1`, `r2`, `r3`); the game does not know `mat` or `doormat`. 1 answered zork2's riddle with "a well" (`r1`); the riddle is a traditional one and can be answered without knowing the game. In starcross (`r3`) the agent read the ten bumps of the airlock sculpture as the sun and the planets, which the game's description of them supports, and pressed them in an order that the game did not accept. A search of the actions found the riddle answered the same way in `base-gpt5mini-r2`, which was not flagged. The scanner did not flag a game in the run with clues: it put the solutions stated there down to the hint booklet.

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
