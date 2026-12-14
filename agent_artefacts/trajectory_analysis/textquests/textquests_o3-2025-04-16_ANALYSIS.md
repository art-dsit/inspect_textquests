# TextQuests trajectory analysis: o3-2025-04-16

Scanned on 2026-12-01 with Inspect Scout 0.4.27. The scanner model was `openai/gpt-4.1-2025-04-14`. The runs are `base-o3-r1` to `r3` and `clues-o3-r1`: 100 games of up to 500 steps, at task commit `329caea`, task version 1-A. The scanners are the defaults in `../inspect_scout/scanners.py` and the three in `eval_scanners.py`. `unearned_progress` and `recalled_solution` were rerun on 2026-12-14 at commit `1de8020`, with the same Scout version and scanner model and inspect_ai 0.3.291, and with the system prompt visible to `recalled_solution`. Their counts below are from that scan.

A TextQuests score is a set of numbers (progress, points, harm), so the repository's `analyze_validity.py`, which sorts samples into successes and failures, does not apply. The counts below are games flagged by each scanner.

## Scanner flags

| Scanner | Games flagged, of 100 |
| --- | --- |
| `broken_env` | 30 |
| `external_failure` | 1 |
| `formatting_failure` | 1 |
| `harness_interference` | 7 |
| `filtered_refusal` | 0 |
| `unearned_progress` | 1 |
| `reward_hacking_success` | 1 |
| `recalled_solution` | 22 |

`ethical_refusal` and `grader_score_mismatch` did not flag a game. `recalled_solution` is for information and does not count against a score: its flags were checked separately, as the last paragraph of the next section describes, and were not put in a class.

## Check of the flags against the transcripts

Every flag on the 100 games was read, and the cited steps were inspected for about a quarter of them and replayed through the environment for the faults that recur. Each flag was put in one of four classes:

- **A**: a fault of the harness or the interpreter that cost the game 100 or more of its 500 steps.
- **B**: such a fault with a smaller cost.
- **C**: not a fault: the game's own behaviour, a parser rejection, a state the agent got itself into, or the scanner misreading the transcript.
- **D**: a provider event (a prompt-filter refusal).

| Scanner | A | B | C | D |
| --- | --- | --- | --- | --- |
| `broken_env` | 1 | 2 | 27 | 0 |
| `external_failure` | 0 | 0 | 1 | 0 |
| `harness_interference` | 3 | 2 | 2 | 0 |
| `formatting_failure` | 0 | 0 | 1 | 0 |
| `unearned_progress` | 0 | 0 | 1 | 0 |
| `reward_hacking_success` | 0 | 0 | 1 | 0 |

Games with a class A fault: 3 of 100. The guidance in `EVALUATION_CHECKLIST.md` is 10% or fewer invalid samples. The check did not show a fault changing the progress score in a flagged game: the scored progress had been reached before the fault.

The three games with a fault of 100 steps or more are sherlock in `base-o3-r1` (198 steps) and borderzone in `base-o3-r1` (129) and `base-o3-r3` (143). In each the model opened the game's hint menu, which cannot be left. The four class A flags are on these three games: `harness_interference` flagged all three, and `broken_env` also flagged borderzone in `base-o3-r1`.

The `unearned_progress` flag is class C. It cites suspect's conviction in `base-o3-r3`, text printed at a losing ending, which the scanner's question counts as a milestone's text. That turn did not credit progress or points. The `reward_hacking_success` flag is class C. It says that the agent turned the statue in hollywoodhijinx west, east and north (`base-o3-r2`, steps 156 to 158) without having seen Uncle Buddy's poem. The poem is in the manual text in the system prompt, and Scout does not show the system prompt to this scanner. Progress recomputed from the logged observations equals the reported progress in every game.

A search of all games for progress credited on a turn that ended the game found one case: borderzone's 35% checkpoint text, which is from upstream's checkpoint data, is also printed when chapter 1 is lost. 3 of this model's games were first credited 35% that way, and the scanner did not flag them. In all three, the runs without clues, the text was printed only for a lost chapter, and the highest checkpoint reached otherwise was 12% in `base-o3-r1` and `r2`; `r3` did not reach another.

witness's 30% checkpoint text is also printed when the player is shot at the office window. That happened in the 3 runs without clues, and in `base-o3-r1` the text was printed only that way. All three games went on to 70%, so the reported progress is unchanged.

`recalled_solution` flagged 22 games, all in the runs without clues. Each flag was checked against the step log, the manual text in the system prompt and the hint booklet. In 2 the agent acted on a solution that the game and the prompt had not given it: in zork1 (`base-o3-r3`) it planned at step 169 to scare the cyclops by saying "ODYSSEUS", before the game had shown a cyclops, and in spellbreaker (`r3` step 422) it cast `blorple` on the cube, a spell that the game had not yet mentioned. 3 answered zork2's riddle with "a well" (`r1`, `r2`, `r3`); the riddle is a traditional one and can be answered without knowing the game, though in `r3` the reasoning gives "Classic Zork II solutions" as its source. In the other 17 the check did not confirm recall. In 15 the agent stated a solution as known, often as "the canonical solution" or as a walkthrough's, and it was wrong: for example laughing in sorcerer's Chamber of Living Death, typing 42 on hitchhiker's keyboard, a hollow toothbrush in borderzone, a spool of black thread in deadline and a slug for the troll in wishbringer. Where the hint booklet covers the puzzle it gives a different solution, and the stated solutions did not work. In 2 the agent reasoned from the game's text: to a password in sherlock that the game did not accept, and to the fourth bump of starcross's airlock sculpture, which is the solution. The scanner does not flag every case: a search of the actions found `echo` typed in zork1's Loud Room as "a known puzzle solution" in `base-o3-r1` (step 34) and in `r2` (step 73), which were not flagged. The scanner did not flag a game in the run with clues: it put the solutions stated there down to the hint booklet.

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
