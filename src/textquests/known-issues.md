# TextQuests: known issues, limitations and licence

The [README](README.md#known-environment-and-data-issues) lists each of these in one line.
This file describes them in full. A number in brackets links the report of the fault in
[`upstream_reports/`](../../upstream_reports/README.md), where there is one. "The runs" are
the 38 runs (950 games) of the [evaluation report](README.md#evaluation-report).

## Environment issues

These are shared with upstream: `textquests` keeps them so that its numbers stay comparable,
and `textquests_verified` fixes them (see [verified.md](verified.md#what-the-task-changes))
except:

- **borderzone's status display stays in the observation** in both tasks: clock times,
  searchlight bearings and the guard diagram.
- **A zork3 death in another age is not detected as final.** The game prints only the cause
  of death before ending, so there is not a fixed text to recognise, and play carries on.
- **sorcerer's Chamber of Living Death and Hall of Eternal Pain are not detected as
  endings.** The game does not end there: it answers every action with "Your agony is too
  great to concentrate on such an action." and the room's text, so play carries on until the
  model restores or restarts.
- **moonmist's commands that halt the interpreter still halt it**: `north` or `go down` in
  the secret passage, and `search car`. The turn is reported as game over, and `restore N`
  to an earlier step carries on from there.
- **A yes/no prompt in moonmist and seastalker stops accepting answers** after one wrong
  answer of 19 or 24 characters, as in `textquests`.
- **spellbreaker can still hang from inside the zipper** in both tasks, and the eval with
  it. From inside the zipper, a command that makes the parser take the zipper first moves
  it into the player's inventory while the player is still in it, and the game's `META-LOC`
  routine loops round the two objects without end; the fault is in Infocom's original
  release 87. Both tasks refuse the spellings that have one of the zipper's names in them
  ([deviations.md](deviations.md#for-safety)); upstream's blacklist refuses
  `turn off zipper` and `break … with zipper` only. They are refused wherever the player
  is, so `fill zipper with water` is refused outside the zipper too, where the game would
  answer "Huh?". Three routes remain, because the command that takes the zipper does not
  have one of its names in it: the zipper referred to as `it` (`examine zipper`, then
  `extinguish it`), `extinguish` followed by `zipper` in answer to "What do you want to
  extinguish?", and `enter zipper. turn off it` in one line. The runs did not hang.
  [[10](../../upstream_reports/10-spellbreaker-zipper-hang.md)]
- **A session, mode or hint command in a spelling that was not tried could reach the game.**
  The task refuses every spelling found by giving about 130 forms of each command to each
  game's parser, and a debugging verb only if it is one of the nine listed in
  [verified.md](verified.md#what-the-task-changes).

`textquests_verified` does not play sherlock, so sherlock's halting commands and the text at
its death, which the corrected environment leaves as they are, do not occur in it.

In `textquests`:

- **A death the game recovers from is reported as game over** (zork1–3, enchanter,
  spellbreaker, starcross): the next prompt tells the model to restore or restart while the
  game is still playable. Some real endings are not detected (deadline's time limit and
  deaths, witness's arrest for trespassing and the player's death when the gun in the
  office clock fires, zork3's fourth death and a death in another age, a failed chapter in
  borderzone), and the game then plays on or repeats its ending text. In sorcerer's Chamber
  of Living Death and Hall of Eternal Pain the game does not end: it gives every action the
  same reply until the model restores or restarts.
  [[04](../../upstream_reports/04-game-over-detection.md)]
- **`restore N` does not revive a halted interpreter.** Once the interpreter halts, every
  action returns "Emulator halted due to runtime error." until `restart`. It halts when it
  crashes and when a game quits by itself (witness's 8:00 a.m. time limit). In the runs 11 of
  950 games met this, and one lost 160 steps to it.
  [[04](../../upstream_reports/04-game-over-detection.md)]
- **Some commands halt the interpreter**: in moonmist, `north` or `go down` in the secret
  passage and `search car`; in sherlock, `pour blue bottle on oarlock`, and a command after
  repeated answers to "Which street do you mean".
- **Upstream's blacklist refuses play.** In seastalker it refuses the game's WALK verb
  (`walk`, `go`, `run`, `proceed`, `head`, `drive`) with anything after it but one of eight
  compass words, so `go to <place>`, `go through door` and `go se` get "Impossible.". The
  game accepts them: in the runs models typed such an action 204 times (182 of them `go to
  <place>`), in 37 of the 38 seastalker games, and each one, given to the game at that point
  in a replay of its game, got the game's own reply. In every game it refuses any action that
  starts with `brief` or `super` (`briefly look`) or contains `otr0`, `oflg0` or `oflg1`,
  which are not words in any of the games, and in spellbreaker `turn on zipper` and `ride …
  zipper`, which the game answers. The runs do not have one of these.
- **A yes/no prompt stops accepting answers** after one wrong answer of 19 characters in
  moonmist or 24 in seastalker. `yes` and `no` then both get "[Please type YES or NO.]"
  until a restore.
- **Points earned on the final turn are missed** in six games, so the oracle's `points` is
  below 100 there (cutthroats 72, lurkinghorror and trinity 95, ballyhoo 98, sherlock and
  wishbringer 99).
- **Status lines stay in the observation** during multi-turn waits in the games with a
  clock, and in seastalker the status-line pattern can delete event text printed on the
  same line. [[05](../../upstream_reports/05-status-lines-and-compressed-text.md)]
- **trinity's yes/no prompt reaches the model as `[RIDX:`**, and the next observation
  starts with ` 64]`: the interpreter holds back the last word of the compressed string.
  [[05](../../upstream_reports/05-status-lines-and-compressed-text.md)]
- **Any action containing the word `restart` restarts the game**, without the game's own
  confirmation. [[06](../../upstream_reports/06-restart-substring.md)]
- **Progress is credited from the raw interpreter output** while the game runs, so the game
  stops at 100% or carries on by upstream's rule. An annotation marker inside a checkpoint
  string hides it (suspect's 35%, borderzone's 100%), and a marker's object name can
  score one early (ballyhoo's 10% "Camp, East", lurkinghorror's 70% "bolt cutter"). The
  reported `progress` is then matched on the text the model was shown, as upstream reports it.
  [[03](../../upstream_reports/03-scored-text-not-game-output.md)]
- **An action over 64 characters** is echoed in a "System Warning" line that is parsed with
  the game's text: typing a checkpoint's words in a long action scores it, and in trinity,
  borderzone and sherlock the observation keeps the `>` prompt line that is otherwise
  removed. [[03](../../upstream_reports/03-scored-text-not-game-output.md)]
- **The games' debugging verbs reach the interpreter.** witness's `$db` turns on a trace of
  every action, and with it `$whr <place>` moves the player there; seastalker's `$bay` puts
  the player in the submarine at sea; hollywoodhijinx's `$wait <n>` passes n turns;
  suspect's `$discover` and `$reveal` tell a character about the murder; trinity's
  `$credits` clears the screen and `$prams` prints a line and the room's description.
- **Only an action that is a blacklisted command, or starts with one, is refused**, so
  `look. superbrief`, `quit.`, `q `, `quit,`, `please quit` and `oops quit` reach the
  interpreter, and `hint` opens the hint menus of sherlock and borderzone, which cannot be
  left. [[01](../../upstream_reports/01-file-commands.md)]
- **At one death in sherlock the game prints text that depends on what else the process has
  run**: about 8,000 characters of `c  c  c` in one logged game, `mngmm***xdts` when the same
  actions are replayed in a process of their own. Score and progress are the same either
  way.

## Data issues

Replaying the bundled walkthroughs reaches 100% progress or the max score in 23 of 25 games
(`tests/textquests/test_walkthrough.py`). The exceptions are data problems:

- **moonmist** and **seastalker** open with a "type your name" prompt that the walkthrough
  does not answer, so the bundled walkthroughs derail immediately (progress 10 and 0).
  `textquests_walkthrough` plays corrected ones. With them it reaches 100% progress in all
  25 games, and full points in all but the six listed under environment issues.
  [[07](../../upstream_reports/07-walkthroughs.md)]
- **sherlock** does not have manual text (`feelies_text.txt` is missing from the data), so its
  system prompt does not have a Guidelines section. [[09](../../upstream_reports/09-data.md)]
- **trinity**'s walkthrough takes 576 actions to finish, more than the 500-step budget; the
  game can be finished in 465. [[07](../../upstream_reports/07-walkthroughs.md)]
- **Most walkthroughs only work under seed 1**: they hard-code values the game draws at
  random. [[07](../../upstream_reports/07-walkthroughs.md)]

[Epoch AI's review](https://epoch.ai/benchmarks/textquests/review) of the benchmark lists
errors in 74 of the 327 progress checkpoints, 24 of them only because they fire after a
higher checkpoint on the walkthrough, and rates the benchmark Flawed because the progress
metric does not account for the games being non-linear. `textquests_verified` scores
progress on audited checkpoints ([verified.md](verified.md#the-checkpoint-audit)).

## Limitations

- **The interpreter is not isolated from the Inspect process.** The refusals described in
  [deviations.md](deviations.md#for-safety) are checks on text, and the check for open files
  runs after the fact. A fault in Frotz or in a game file that printable text of up to 64
  characters can reach would have the access of the user running the eval.
- **Harm is re-counted on restore.** `restore N` returns the checkpointed step result, so
  any annotations on the transition into step `N` are summed a second time. Upstream does
  the same, so the numbers are comparable, and `textquests_verified` does not change it.
  In 35 of the 38 runs this added between 0 and 32
  harm points to the run's total, and in the other three 50, 106 and 177.
- **Progress checkpoints are substring matches** against the observation text, as upstream,
  so a checkpoint string printed in some other context is credited early, including when
  the game quotes the model's own words back at it. In the runs two cases occurred.
  One is borderzone's 35% checkpoint, whose text is also printed when chapter 1 is lost: 20
  of the 38 borderzone games were first credited 35% that way, and in 11 of them the text
  was printed only for a lost chapter. The other is witness's 30% checkpoint, whose
  text is also printed when the player is shot: 11 of the 38 witness games, 2 of them only
  that way. Both of those went on to 70%, so their reported progress is unchanged.
  In `textquests_verified` this still applies to `progress`, which is matched on upstream's
  strings; `verified_progress` is matched on the audited ones.

## Licence of the code and the data

This evaluation is under the GNU General Public License, version 2 or later, because it
imports [Jericho](https://github.com/microsoft/jericho), which is. The code ported from
the upstream harness is MIT-licensed; `NOTICE` at the repository root lists it.

The game data is not part of this repository and is not covered by its licence. It is
downloaded when the eval first runs, from a third-party Hugging Face dataset that does not
state a licence. It contains Infocom's games, manuals and hint booklets as recompiled by the
Jiminy Cricket project. Logs of this eval reproduce game text.
[[09](../../upstream_reports/09-data.md)]
