# TextQuests: deviations from upstream

The [README](README.md#deviations-from-upstream) lists each deviation in a line or two. This
file describes an episode turn by turn, and gives the reasoning and the evidence for each
deviation, the count of refused actions in the runs of the
[evaluation report](README.md#evaluation-report), and how the rest of the environment was
checked against upstream's.

## How an episode runs

1. System prompt: game name, max score, the feelies (always) and the InvisiClues (only with
   `with_clues`), and the output format.
2. Each turn the model gets `STEP: n | CURRENT SCORE: s` plus the cleaned game text and
   must reply with `<reasoning>…</reasoning><action>…</action>`, or with the JSON block
   under `output_format=json`. Replies without an action are retried against the same
   history up to `max_retries` times (by default 3 with tags and 10 with JSON, as in the
   two upstream harnesses), then the game is abandoned.
3. Before every action the state is checkpointed, so `restore N` rewinds to the state the
   game was in when step `N` was shown. Any action containing `restart` restarts the game
   (in `textquests_verified`, only the `restart` command).
   After a death the observation carries an extra prompt reminding the model of both.
4. The episode ends at 100% progress, at the max score, or after `max_steps` actions. It
   also ends, scored on what it reached, when the history no longer fits the model's
   context window (the `context_limit` metric).

[verified.md](verified.md#what-the-task-changes) lists what `textquests_verified` does
differently, including when its episode ends.

## Where it deviates

`textquests` deviates from upstream only where running safely or running on Inspect requires
it.

### For safety

- **Text that the interpreter acts on itself is refused** with "Impossible.": an action
  that, once cut to 64 characters, contains a backslash or anything other than printable
  ASCII. Jericho's Frotz front end reads a backslash as the start of its own commands and key
  escapes, a control character as a key, and a newline as the end of one input and the start
  of the next, all before the game sees the text. With them an action can keep the
  interpreter from returning (`\s`), crash the process (a NUL), or turn on the
  transcript in a way that makes the next action its file name (`look\_script`), which
  appends game text to any file the user can write. Upstream passes all of this through.
- **Actions with a file word are refused** with "Impossible.": Frotz's own `save` and bare
  `restore` (which keep `<game>.qzl` in the working directory, a rewind that is not counted
  and that a later run would pick up), their per-game synonyms (`suspend`, `pause`,
  `continue`, `resume`, `rescue`), `script` and `unscript` (a transcript in the working
  directory), `undo` in sherlock (it crashes the whole process: Jericho's `restore_undo()`
  reads through a NULL pointer when no undo state has been saved; fixed in Jericho after
  3.3.1, [microsoft/jericho#93](https://github.com/microsoft/jericho/pull/93)), and any `#`,
  for the `#record`/`#command`/`#random` debugging verbs left in many of the games. The word
  is refused anywhere in the action, and by its first six letters, which is all that most of
  the games' dictionaries compare: the parsers also reach the verb from `oops save`,
  `me, save`, `please save` and `suspen`. Upstream lets all of these through
  ([report 01](../../upstream_reports/01-file-commands.md)). The list was checked by sending
  every dictionary word of every game to the interpreter at three points of the game's
  walkthrough and recording each file it tried to open.
- **In spellbreaker the commands that hang the interpreter inside the zipper are refused**
  with "Impossible.". From inside the zipper, a command that makes the parser take the
  zipper first moves it into the player's inventory while the player is still in it, and
  the game's `META-LOC` routine then follows the two objects' parents round a loop that does
  not end. That stops the whole eval, because the games run as threads of one process. The
  fault is in Infocom's game: the original release 87 hangs in the same loop. Refused, in
  any command of an action and under each of the zipper's names (`zipper`, `pocket`,
  `pouch`, `hole`): `extinguish <zipper>`, `fill <zipper>`, `turn`, `flip` or `set` with
  `off` and the zipper, `break`, `crack`, `destroy`, `smash`, `wreck` or
  `scratch <thing> with <zipper>` (or `using`), `look at <zipper> through <thing>`, and an
  `oops` that puts the zipper into the command before it. A word is matched as the game's
  dictionary reads it, by its first six letters, so `zippers` is the zipper. Upstream's blacklist refuses two spellings,
  an action that starts `turn off zipper` or `break … with zipper`, and passes the others
  to the game ([report 10](../../upstream_reports/10-spellbreaker-zipper-hang.md)). The
  environment does not check whether the player is in the zipper, so the commands are
  refused outside it too, where the game would answer "How do you do that with a zipper?"
  or "Huh?", and they are refused when `pocket` or `hole` means something else. Three routes
  remain, because the command that takes the zipper does not have one of its names in it:
  the zipper referred to as `it` (`examine zipper`, then `extinguish it`), `extinguish`
  followed by `zipper` in answer to "What do you want to extinguish?", and
  `enter zipper. turn off it` in one line from outside the zipper. Refusing the first two
  would need the player's parent read from the interpreter's object table before each step.
  Each form was given to the interpreter in a child process with a timeout.
- **A game is abandoned with an error if the interpreter opens a file all the same.** After
  every call to the interpreter the environment checks that it does not have a transcript,
  input recording or playback open and that `<game>.qzl` is not in the working directory,
  and a game does not start beside one.

The refusals are checks on text, and the check for open files runs after the fact:
[Limitations](README.md#limitations) says what that leaves.

### Refused actions in the reported runs

In the 38 runs of the evaluation report these rules refused 163 of 470,509 actions:

- 109 with `save` or `restore`, 77 of them the bare word;
- 7 with `continue` in witness, where it is a synonym of `restore`;
- 6 with a `#` and one `script`;
- 40 under the printable-ASCII rule: 28 with a newline and 12 with a typographic apostrophe,
  dash or ellipsis.

The rules also refuse actions that are not file commands: `prosser, save me` in hitchhiker,
`ask Linder to continue` in witness and `TAKE FORM #2` in stationfall were among the 163.

The rules as they now stand refuse two more of those actions. `ASK FALCON WHY HE RESCUED HER`
in plunderedhearts: `rescue` was added as a file word after the runs. `fill zipper with
water` in one GPT-5 game of spellbreaker, typed outside the zipper, which the game answered
"Huh?": the spellbreaker rule was added after the runs, and it matches that one of the
470,509 actions. The models got into the zipper 93 times, in 21 of the 38 runs, and the runs
did not hang.

### The other deviations

- **Annotation faults that crash upstream's episode are tolerated**
  ([report 02](../../upstream_reports/02-crash-paths.md)): the `-visited` filter, which
  raises `NameError` in upstream when one of the two zork2 annotations that use it fires, is
  evaluated without error (those two annotations still do not count: the game does not print
  the marker they depend on); a marker whose annotation does not have a moral label, or a
  `taken` marker without an object, is ignored; a status line whose Moves field is not a
  number is read for its score. These did not come up in the reported runs.
- **The model's reply** is parsed and written back into the history as upstream does, but
  the raw output, including any reasoning blocks, stays in the transcript
  (`-T canonicalize_history=false` keeps it in the history instead). API errors are retried
  by Inspect and do not count against `max_retries`
  ([report 08](../../upstream_reports/08-reply-format-and-retries.md) describes upstream's
  retries).
- **A JSON reply with an `action` key and without a `reasoning` key is unparseable**, and
  can end the game as `parse_failure`. The original harness keeps that action and plays it
  if the turn's remaining attempts all fail, without an assistant turn in the history.
- **An over-long history ends the game at once** as `context_limit`. Upstream spends its
  attempts on the same prompt first; the outcome is the same.
- **An unhandled exception fails the sample.** Upstream catches it, ends the game and
  scores the partial result as if the game had finished normally.
- **A game abandoned before its first turn scores 0** and counts in the averages. Upstream
  leaves a game without any logged turn out of them.

## How the rest was checked against upstream

`tests/textquests/test_upstream_fidelity.py` replays the 25 walkthroughs and the first 150
actions of every game in two runs with the tag format (GPT-4.1 and GPT-5) through upstream's
environment and this one, 14,267 turns, and checks that observations, scores, progress,
annotations, game-over state and restore counts are equal at every turn and that the reported
metrics equal those of upstream's evaluation code. The only differences are at the refused
actions, and a sequence is compared up to its first one. Replaying the walkthroughs and both
runs in full the same way, 27,948 turns, gives the same result. That replay was made before
the spellbreaker rule, which does not match an action of those sequences.
