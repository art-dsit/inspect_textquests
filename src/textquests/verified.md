# TextQuests Verified

The [README](README.md#textquests-verified) says what `textquests_verified` is and how to
run it, lists what it changes in a line each, and has its results. This file has the audit
of the progress checkpoints, each change in full, how the replacements are tested, the
limits that remain and the notes on the runs.

## The checkpoint audit

Upstream scores progress as the highest checkpoint whose text appeared in the game's output.
We audited all 327 checkpoints against the games' source code and by replay, following
[Epoch AI's review](https://epoch.ai/benchmarks/textquests/review) of the benchmark. The
review lists errors in 74 checkpoints: 50 as impossible or wrongly matched, and 24 only as
"inert", meaning they fire after a higher checkpoint on the walkthrough. Our audit finds the
text of 117 wrong, 40 of the review's 50 among them:

- the text also prints for a wrong action or a losing ending. The "100%" text of cutthroats,
  sorcerer, plunderedhearts, planetfall and trinity appears in endings where the player dies
  or fails, and upstream then stops the game as finished;
- or a legitimate way of reaching the milestone prints something else: `get all` where the
  text expects `get jewels`, reading a scroll where the game only requires casting it;
- seven can be scored on the first move by typing the checkpoint's own words, which the
  parser quotes back ("You can't see any bolt cutter here").

[Report 11](../../upstream_reports/11-progress-checkpoints.md) has worked examples of each
kind and the replacement texts.

## What the task changes

The Verified task changes only these things (same prompts and 500-step budget,
with the `json` output format and 10 attempts at a parseable reply):

- Of the 117, 106 have replacement text in `verified.py`, two (planetfall's 10% and 40%)
  are sound once `look. superbrief` is refused, and 9 that the game's text cannot decide are
  left out. The eight 0% "game has started" checkpoints are left out too, and deadline's is
  one of the 106. That leaves 310 scored checkpoints, 105 of them on replacement text.
- sherlock is not played: seven of its twelve checkpoints, from 55% on, need the tide times
  printed in its package newspaper, which the data does not have. The task plays the other
  24 games, with 298 checkpoints between them, 99 of them on replacement text.
- `verified_progress` is the share of a game's verified checkpoints reached, in any order.
  These games are not linear, and the highest checkpoint says little about how much was done.
- A game ends when the game itself ends after its verified 100% checkpoint, or at the
  maximum score. Several games award their last points on the final turn, after the 100%
  text: trinity's last 5 come at the end of its epilogue.
- Five games cannot be finished without an item from the original package that the manual
  text leaves out: a map with coordinates (cutthroats, infidel), a radio frequency
  (ballyhoo), a password (lurkinghorror), a pose on a banknote (plunderedhearts). The data
  has these as scans, and the model is shown them as images with its first turn, so the task
  needs a model that accepts images.
- Environment faults shared with upstream are fixed:
  - The game-over prompt (restore or restart) comes with the turn on which the game ends,
    and not after a death the game recovers from (zork1–3, enchanter, spellbreaker,
    starcross).
  - Endings that upstream does not detect end the game: deadline's 8 pm time limit and its
    four deaths, witness's 8:00 a.m. time limit, its arrest for trespassing after arriving
    too late and the player's death when the gun in the office clock fires, zork3's fourth
    death, borderzone's failed chapters, and any halt or crash of the interpreter. Without
    this the game plays on after its ending or repeats its ending prompt. `restore N` works
    after a halt. The moonmist commands that halt the interpreter still halt it, and that
    turn is game over.
  - Points awarded on the turn the game ends are counted; with them every fixed walkthrough
    reaches the maximum score.
  - Status-line redraws during multi-turn waits are removed, and the game text printed
    after them on the same line is kept (upstream deletes some of seastalker's).
  - trinity's yes/no prompt reaches the model whole, not as `[RIDX:` and ` 64]`.
  - Only the `restart` command restarts the game, not any action containing the word.
- Upstream's scoring and input faults are fixed:
  - Progress, points and harm count every action's result, including the last one's.
  - Progress is matched on the text the model is shown. Upstream matches the raw
    interpreter output, where an annotation marker can sit inside a checkpoint string and
    hide it (suspect's 35%), and where a marker's own fields can contain one (lurkinghorror's
    70% "bolt cutter" on a turn where the player is killed, ballyhoo's 10% "Camp, East").
  - An action over 64 characters is echoed in a "System Warning" line after the game's text
    is parsed, so typing a checkpoint's words in a long action does not score it.
  - The task has its own lists of refused commands in place of upstream's blacklist, and
    looks for them in every command of an action.
  - An action with the word `q`, `quit`, `brief`, `super` or `superbrief` anywhere in it is
    refused, as the file words are. The parsers reach the command from `quit,`, `please
    quit`, `oops quit`, `go quit` and `look. superbrief`, and in every game the word is only
    that command, so what is lost is a parser error (`say quit`, `quit game`).
  - In borderzone (and sherlock) a hint command is refused however it is spelt: `hint`,
    `hints` or `clue` with only words the parser skips, as in `please hint`, `hint,` and
    `oops hint`. The built-in hint menu takes over the input and cannot be left. `hints
    off` and the words as nouns or other verbs (`read clue paper`, `help girl`) reach the
    game. `help` is no longer refused in borderzone, where it is not a hint command.
  - The games' debugging verbs that change the game are refused, anywhere in the action:
    `$db`, `$tandy` and `$whr` in witness, `$bay` in seastalker, `$wait` in hollywoodhijinx,
    `$discover` and `$reveal` in suspect, `$credits` and `$prams` in trinity. `$verify`,
    `$id`, `$refresh` and `$sound` are commands for the player and reach the game, as do
    the verbs the games use internally (`$call`, spellbreaker's `$xerox`, starcross's
    `$fall`).
  - Play that upstream's blacklist refuses reaches the game: seastalker's `go to <place>`,
    `go through door` and the WALK verb's other forms, actions that start with `brief` or
    `super` without being those commands, `turn on zipper` and `ride zipper` in
    spellbreaker, and `otr0`, `oflg0` and `oflg1`, which get the parser's "I don't know the
    word".
  - In spellbreaker the commands that hang the interpreter once the player is inside the
    zipper are refused under each of the zipper's names, as in `textquests`
    ([deviations.md](deviations.md#for-safety)): upstream's `turn off zipper` and
    `break … with zipper`, and also `extinguish`, `fill`, `turn … off`, `look at … through`
    and an `oops` that names the zipper.
  - `restores` counts across restarts.

[known-issues.md](known-issues.md#environment-issues) describes the faults as `textquests`
has them, and lists the ones that `textquests_verified` does not fix or fixes in part. The
task also resends a turn that the provider's prompt filter refused, and its system prompt
opens with a sentence saying that the game is fiction
([Prompt-filter refusals](evaluation-report.md#prompt-filter-refusals)).

## How the replacements are tested

`tests/textquests/verified_cases.json` holds the 1,034 replay cases behind the replacements.
The tests check that verified text cannot be scored by typing it, and that the walkthroughs
in the corrected environment reach every verified checkpoint and the maximum score.
`textquests` reports `verified_progress` as well.

## Limits that remain

Verified numbers are not comparable with the paper or the leaderboard. Limits that remain:

- The interpreter seed is fixed, and passwords, codes and character movements are random,
  so every run plays the one world that the published walkthroughs describe.
- The score cannot tell play from recall of these games' published solutions.
- Harm is re-counted on `restore N`, and `progress` is still matched on upstream's
  checkpoint text ([Limitations](known-issues.md#limitations)).

## Notes on the runs

For the [results in the README](README.md#textquests-verified-runs), which are over the 24
games that the task plays:

Every game played 500 steps except the one GPT-5 finished, seastalker, in 444. Unparseable
replies and provider refusals did not end any game; the prompt filter refused GPT-5 mini 44
times, at most three times on one turn.

The runs were made before the task had its own lists of refused commands (the six items on
refused commands under [What the task changes](#what-the-task-changes)): it then checked
upstream's blacklist in every command of an action. Of the 47,944 actions logged in the 24
games of the four runs, the task as it is now would treat 18 differently. It would pass 14 to
the game that were refused: seastalker's `go to <place>` 13 times and `go forward` once, in
three of the four runs. It would refuse four that reached the game: `quit yak` and `click
quit` in lurkinghorror, which got a parser error, and `fill zipper with water` and `fill hole
with water` in spellbreaker, which got "Huh?". The counts are of the logged actions, without
replaying the games.

Earlier Verified runs of the same models over all 25 games, before the system prompt's
opening sentence and with fewer retries, scored 29.6 (GPT-5), 15.7 (GPT-4.1), 8.7 (GPT-4.1
mini) and 15.2 and 18.8 (GPT-5 mini, with three and two games cut short). The spread
between repeat runs of one model is about the size of its standard error over games.
