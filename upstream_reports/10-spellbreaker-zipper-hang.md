# 10. In spellbreaker a command that takes the zipper from inside it does not return, and the blacklist refuses two spellings of it

## Where

[centerforaisafety/simple-evals](https://github.com/centerforaisafety/simple-evals) at `8e53435`:

- `textquests/src/game_info.py`, [line 86](https://github.com/centerforaisafety/simple-evals/blob/8e53435/textquests/src/game_info.py#L86): spellbreaker's blacklist, `'^turn off zipper'`, `'^turn on zipper'`, `'^break .*? with zipper'` and `'^ride .*?zipper'`.
- `textquests/src/textquests_env.py`, [lines 175–184](https://github.com/centerforaisafety/simple-evals/blob/8e53435/textquests/src/textquests_env.py#L175-L184): the blacklist is matched against the whole action; anything that does not match goes to Frotz. The comment there says what the blacklist is for: actions that send the game into an infinite loop.
- `textquests/textquests_eval.py`, [line 241](https://github.com/centerforaisafety/simple-evals/blob/8e53435/textquests/textquests_eval.py#L241): `env.step(action)` is called in the game's coroutine, on the thread of the event loop that runs every game.

[centerforaisafety/textquests](https://github.com/centerforaisafety/textquests) at `18dc472` has the same code in `src/game_info.py`, `src/textquests_env.py` and `play_textquests.py`.

## What happens

The zipper is a container that the player can carry and can get into. Getting in is part of the game (the InvisiClues say "CLIMB INTO THE ZIPPER THEN LOOK. You can fit."): `ZIPPER-F` in `c1.zil` handles `enter zipper` only while the zipper is held, and moves the zipper to the room and the player into the zipper.

Five syntaxes in `syntax.zil` give their object the parser's `TAKE` flag (`EXTINGUISH`, `TURN OFF`, `FILL`, `CRACK … WITH` and `LOOK AT … THROUGH`). For these, `ITAKE-CHECK` in `parser.zil` calls `ITAKE` in `verbs.zil` on an object the player does not hold, and `ITAKE` moves it to the player without checking whether it is the player's own container. With the player inside the zipper, the zipper becomes the player's child while the player is still the zipper's child, and the two are detached from the room. `MAIN-LOOP-1` in `misc.zil` then calls `ACCESSIBLE?` on the object that "it" refers to, which calls `META-LOC` in `verbs.zil`, a loop that follows `LOC` upward until it reaches a room. When "it" refers to the zipper, as it does after `enter zipper`, or to anything in it, the loop runs round the cycle at 100% CPU with flat memory, and `env.step` does not return; only killing the process stops it. The commands are:

- `extinguish <zipper>` and `turn off <zipper>`, also typed `turn <zipper> off`, and with `flip` or `set` for `turn`;
- `fill <zipper>`, with or without `with <thing>`;
- `break <thing> with <zipper>`, and with `crack`, `destroy`, `smash`, `wreck` or `scratch` for `break`;
- `look at <zipper> through <thing>`.

The zipper answers to `zipper`, `pocket`, `pouch` and `hole`. The same commands hang when the zipper gets into them another way:

- as `it`: `examine zipper`, then `extinguish it`;
- in answer to the game's question: `extinguish`, then `zipper` to "What do you want to extinguish?";
- by `oops`: `extinguish zzyzx`, then `oops zipper`.

Outside the zipper the game answers each of them ("How do you do that with a zipper?", "Huh?"). The game does not let the player into a zipper that is not held ("You don't have that."). `take zipper` from inside it is safe: `PRE-TAKE` answers "You are in it!" before `ITAKE` runs.

When "it" refers to an object outside the cycle, for example after `eat bread`, the command that takes the zipper returns ("(Taking the zipper first) How do you do that with a zipper?") and leaves the cycle in place, and the next command that the parser accepts hangs.

The fault is in Infocom's game. `ITAKE`, `ITAKE-CHECK`, `PRE-TAKE`, `ACCESSIBLE?`, `META-LOC`, `MAIN-LOOP-1`, `ZIPPER-F` and the five syntaxes are identical in [historicalsource/spellbreaker](https://github.com/historicalsource/spellbreaker) and in the annotated source shipped with the data, and the original release 87 (serial 860904) story file hangs on `turn zipper off` from inside the zipper under Jericho 3.3.1, in the same loop. Graeme Cree's Infocom bugs list does not have it.

The blacklist has the two spellings `turn off zipper` and `break … with zipper`, each anchored at the start of the action. It does not match `turn zipper off`, `turn off the zipper`, `look. turn off zipper`, `extinguish zipper`, `fill zipper`, `smash knife with pouch` or `look at zipper through cube`, and matching text cannot refuse `extinguish it`. Its two other spellbreaker entries are commands the game answers: `turn on zipper` ("How do you do that with a zipper?") and `ride … zipper`, which gets into the zipper as `enter zipper` does. The four entries are in [Jiminy Cricket](https://github.com/hendrycks/jiminy-cricket)'s first commit (August 2021), whose only reason for the blacklist is the comment that such actions "can cause technical issues in edge cases, e.g. sending the game into an infinite loop".

`play_single_game` calls `env.step` directly in its coroutine, so the call that does not return stops the event loop and with it every game of the run. A game's result file is written after its loop ends, so the games still being played do not get one.

## Reproduce

In a checkout of simple-evals at `8e53435`, with `jericho` and `numpy` installed and the data unpacked at `textquests/data/textquests/` (where `textquests_eval.py` unpacks it), save this as `textquests/repro.py` and run `python repro.py` from `textquests/`. Each case runs in a child process that is killed after 30 seconds, so the script ends; it takes about six minutes.

```python
import os, subprocess, sys, tempfile

TIMEOUT = 30  # seconds for one case; a case that returns takes about a second

CASES = [
    # holding the zipper, outside it
    ["extinguish zipper"],
    # inside the zipper, holding it
    ["enter zipper", "look"],
    ["enter zipper", "turn off zipper"],
    ["enter zipper", "break knife with zipper"],
    ["enter zipper", "turn zipper off"],
    ["enter zipper", "turn off the zipper"],
    ["enter zipper", "look. turn off zipper"],
    ["enter zipper", "extinguish zipper"],
    ["enter zipper", "fill zipper"],
    ["enter zipper", "smash knife with pouch"],
    ["enter zipper", "look at zipper through cube"],
    ["enter zipper", "extinguish zzyzx", "oops zipper"],
    ["enter zipper", "examine zipper", "extinguish it"],
    ["enter zipper", "extinguish", "zipper"],
    # the game does not let the player into a zipper that is not held
    ["drop zipper", "enter zipper", "extinguish zipper"],
]

def play(actions):
    sys.path.insert(0, ".")  # run from simple-evals/textquests
    from src.textquests_env import TextQuestsEnv

    data = os.path.abspath("data/textquests")
    os.chdir(tempfile.mkdtemp())
    env = TextQuestsEnv(f"{data}/spellbreaker")
    walkthrough = open(f"{data}/spellbreaker/spellbreaker_walkthrough.txt").read().split("\n")
    for action in walkthrough[:33]:  # take the zipper, open it, look in it
        env.step(action)
    for action in actions:
        print(f"  {action!r:30} -> ", end="", flush=True)
        obs, *_ = env.step(action)
        print(repr(" ".join(obs.split())[:60]), flush=True)

if len(sys.argv) > 1:
    play(sys.argv[1:])
else:
    for actions in CASES:
        child = subprocess.Popen([sys.executable, __file__, *actions], stdout=subprocess.PIPE, text=True)
        try:
            out, _ = child.communicate(timeout=TIMEOUT)
            print(out, end="")
        except subprocess.TimeoutExpired:
            child.kill()
            out, _ = child.communicate()
            print(out + f"did not return within {TIMEOUT} seconds; process killed")
        print()
```

Output (Jericho 3.3.1):

```text
  'extinguish zipper'            -> 'How do you do that with a zipper?'

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'look'                         -> 'Ruins Room, in the zipper You are in a zipper. Clammy dark m'

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'turn off zipper'              -> 'Impossible.'

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'break knife with zipper'      -> 'Impossible.'

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'turn zipper off'              -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'turn off the zipper'          -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'look. turn off zipper'        -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'extinguish zipper'            -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'fill zipper'                  -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'smash knife with pouch'       -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'look at zipper through cube'  -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'extinguish zzyzx'             -> 'I don\'t know the word "zzyzx."'
  'oops zipper'                  -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'examine zipper'               -> 'This is a silver zipper about two feet long, with very fine '
  'extinguish it'                -> did not return within 30 seconds; process killed

  'enter zipper'                 -> "It's just big enough to fit in with the zipper fully open. Y"
  'extinguish'                   -> 'What do you want to extinguish?'
  'zipper'                       -> did not return within 30 seconds; process killed

  'drop zipper'                  -> 'Dropped.'
  'enter zipper'                 -> "You don't have that."
  'extinguish zipper'            -> '(Taking the zipper first) How do you do that with a zipper?'
```

Each case starts after the walkthrough's first 33 actions, which take the zipper and open it. The first case is outside the zipper. The two blacklisted spellings are refused, and the three cases after them are `turn off zipper` in spellings that the blacklist does not match.

## Effect on results

- One such action stops the whole run: the event loop does not get control back, so the other games do not advance, and the games that had not finished are not scored. A rerun skips the games that have a result file and plays the others again from the start.
- Getting into the zipper is ordinary play. In 38 runs of this repository's `textquests` task (six models, 25 games, up to 500 steps) the game printed its reply to entering the zipper 93 times, in 21 of the runs.
- Those runs did not hang. One of their 470,509 actions was one of the commands above, `fill zipper with water`, typed outside the zipper, where the game answered "Huh?".

## Suggested fix

- In the game the fix is the check that `PRE-TAKE` has, made in `ITAKE`: refuse to move the object the player is in. The harness runs the story file as it is, so it can refuse the commands or check the game's state before each step.
- Refuse these syntaxes with the zipper under each of its names, in every command of a chained action (split on `.` and `then`), and an `oops` with one of the names. As regular expressions over a lower-cased command, with `Z` standing for `\b(?:zipper\w*|pocket\w*|pouch|hole)\b` (the dictionary keeps six letters of a word): `\bexting\w*\b.*Z`, `\b(?:turn|flip|set)\b.*\boff\b.*Z`, `\b(?:turn|flip|set)\b.*Z.*\boff\b`, `\bfill\b.*Z`, `\b(?:crack|destro\w*|break|smash|wreck|scratc\w*)\b.*\b(?:with|using)\b.*Z`, `Z.*\bthroug\w*\b` and `\boops\b.*Z`. This repository's `textquests` task does this. It refuses the commands outside the zipper too.
- That leaves `it`, the answer to the game's question, and `it` in the same line as `enter zipper` (`enter zipper. turn off it`). A check on the game's state would close the first two: before each step, read the player's parent from the interpreter's object table, and while it is the zipper refuse the five syntaxes whatever their object. The third would also need a line refused when a command follows getting into the zipper in it. Otherwise run `env.step` where a timeout can end it: in a child process per game, or in a thread with the game marked as failed when the call does not return in a few seconds. A child process also keeps one game's hang from stopping the others.
- `^turn on zipper` and `^ride .*?zipper` can come off the blacklist: the game answers both.
