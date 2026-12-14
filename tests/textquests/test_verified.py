"""The verified checkpoint set: counts, coverage on the walkthroughs, and the audit's replay cases."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from pytest_mock import MockerFixture

from textquests.data import load_walkthrough
from textquests.env import MAX_ACTION_LENGTH, TextQuestsEnv
from textquests.game_info import GAMES, PACKAGE_SCANS
from textquests.solver import _finished
from textquests.verified import DROPPED, REPLACEMENTS

CASES: list[dict[str, Any]] = json.loads(
    (Path(__file__).parent / "verified_cases.json").read_text()
)


@pytest.mark.dataset_download
def test_verified_set_matches_the_checkpoint_file(data_dir: Path) -> None:
    assert set(DROPPED) | set(REPLACEMENTS) <= set(GAMES)
    total = zero = verified = 0
    for game in GAMES:
        env = TextQuestsEnv(data_dir / game)
        percentages = list(env.progress_checkpoints.values())
        assert DROPPED.get(game, frozenset()) <= set(percentages), game
        assert set(REPLACEMENTS.get(game, {})) <= set(percentages), game
        assert not DROPPED.get(game, frozenset()) & set(REPLACEMENTS.get(game, {})), (
            game
        )
        total += len(percentages)
        zero += percentages.count(0)
        verified += len(set(env.verified_checkpoints.values()))
    assert (total, zero, sum(map(len, DROPPED.values())), verified) == (327, 8, 9, 310)


@pytest.mark.dataset_download
@pytest.mark.parametrize("game", GAMES)
def test_walkthrough_reaches_every_verified_checkpoint(
    data_dir: Path, game: str
) -> None:
    env = TextQuestsEnv(data_dir / game)
    env.reset()
    for action in load_walkthrough(game, fixed=True):
        env.step(action)
    assert env.verified_reached == set(env.verified_checkpoints.values())


@pytest.mark.dataset_download
@pytest.mark.parametrize("game", GAMES)
def test_typing_a_checkpoint_string_does_not_score_it(
    data_dir: Path, game: str
) -> None:
    # The parser answers "You can't see any <words> here", quoting the player
    env = TextQuestsEnv(data_dir / game)
    for string in env.verified_checkpoints:
        if "\n" in string:
            continue
        words = re.sub(r"[^a-z0-9' -]", " ", string).strip()
        for verb in ("examine", "take", "ask about", "find"):
            action = f"{verb} {words}"
            if len(action) > MAX_ACTION_LENGTH:
                continue
            env.reset()
            env.step("look")  # some games swallow the first input
            assert string not in env.step(action).observation.lower(), action


# Cases whose outcome the verified environment changes, and why
VERIFIED_MODE_CHANGES = {
    # The game ends at the jump and at 8 pm, so the later action is refused
    "trap-jump-death-not-game-over": "deadline's jump ends the game",
    "trap-8pm-deadline-not-game-over": "deadline's 8 pm time limit ends the game",
    # Tip's line printed after status-line redraws on the same line is kept
    "70-residual-env-strips-report-during-wait": "seastalker's event text is kept",
    # The text the game prints after the player's death is cut
    "30-fires-although-player-shot-dead": "witness's death in the shot ends the game",
}


@pytest.mark.dataset_download
@pytest.mark.parametrize("verified", [False, True], ids=["default", "verified"])
@pytest.mark.parametrize("game", GAMES)
def test_audit_cases(data_dir: Path, game: str, verified: bool) -> None:
    """Replay cases from the audit: where each original and replacement string does and does not occur."""
    cases = [case for case in CASES if case["game"] == game]
    assert cases
    assert set(VERIFIED_MODE_CHANGES) <= {case["name"] for case in CASES}
    walkthrough = load_walkthrough(game)
    for case in cases:
        env = TextQuestsEnv(data_dir / game, verified=verified)
        env.reset()
        setup = case["setup"]
        prefix = setup.get("actions", walkthrough[: setup.get("walkthrough_upto", 0)])
        for action in prefix:
            env.step(action)
        seen = False
        for action in case["actions"]:
            observation = env.step(action).observation.lower()
            seen = seen or any(s.lower() in observation for s in case["strings"])
        expect = case["expect"]
        if verified and case["name"] in VERIFIED_MODE_CHANGES:
            expect = not expect
        assert seen == expect, case["name"]


FILE_COMMANDS = [
    # Reaching the interpreter, this one is a segfault
    ("sherlock", "undo"),
    ("sherlock", "please undo"),
    ("sherlock", "look. undo"),
    ("planetfall", "#record"),
    ("planetfall", "look. #command"),
    ("zork1", "go save"),
    ("zork1", "look then script"),
    ("witness", "suspend"),
    ("witness", "suspen"),
    ("witness", "continue"),
    ("witness", "oops pause"),
    ("stationfall", "rescue"),
    ("stationfall", "floyd, rescue"),
    ("plunderedhearts", "rescue"),
    ("plunderedhearts", "look. rescue"),
    # Upstream refuses "suspend" and "pause" only at the start of the action
    ("seastalker", "suspen"),
    ("seastalker", "please pause"),
    ("seastalker", "look. suspend"),
    ("zork1", "look\\_script"),
    ("zork1", "look\nsave"),
    # Upstream's entries for the commands that hang once the player is in the zipper
    ("spellbreaker", "turn off zipper"),
    ("spellbreaker", "break knife with zipper"),
]
# Upstream's blacklist matches only the start of the whole action, so these get through.
# Verified mode refuses them.
MODE_COMMANDS = [
    ("planetfall", "WAIT. SUPERBRIEF"),
    ("zork1", "look then superbrief"),
    ("zork1", "quit."),
    ("zork1", "q "),
    ("sherlock", "hint"),
    ("borderzone", "hints"),
    # Spellings from which the parsers reach the command
    ("zork1", "quit,"),
    ("zork1", "q,"),
    ("planetfall", "quit,"),
    ("moonmist", "q,"),
    ("zork1", "oops quit"),
    ("zork1", "oops superbrief"),
    ("zork1", "go quit"),
    ("zork1", "the brief;"),
    ("lurkinghorror", "please quit"),
    ("borderzone", "please hint"),
    ("borderzone", "hint,"),
    ("borderzone", "hint please"),
    ("borderzone", "oops hint"),
    ("borderzone", "look. the clue"),
    ("sherlock", "help me"),
    ("sherlock", "invisiclues"),
    # Debugging verbs
    ("witness", "$db"),
    ("witness", "look. $dbg"),
    ("witness", "$whr office"),
    ("witness", "$tandy"),
    ("trinity", "$prams"),
    ("trinity", "$credits"),
    ("seastalker", "$bay"),
    ("hollywoodhijinx", "$wait 5"),
    ("suspect", "$discover me michael"),
    ("suspect", "$reveal murder to michael"),
    # Other spellings of the spellbreaker commands that hang
    ("spellbreaker", "extinguish zipper"),
    ("spellbreaker", "turn pouch off"),
    ("spellbreaker", "smash knife with pocket"),
    ("spellbreaker", "fill hole"),
    ("spellbreaker", "look at zipper through cube"),
    ("spellbreaker", "oops zipper"),
]
# Play that upstream's blacklist refuses and verified mode passes to the game
UPSTREAM_ONLY_COMMANDS = [
    ("seastalker", "go to computestor"),
    ("seastalker", "walk to north door"),
    ("seastalker", "go se"),
    ("seastalker", "head for office"),
    ("seastalker", "drive scimitar"),
    ("zork1", "briefly look"),
    ("zork1", "supervise"),
    ("zork1", "otr0"),
    ("zork1", "look oflg0"),
    ("zork1", "oflg1"),
    ("spellbreaker", "turn on zipper"),
    ("spellbreaker", "ride zipper"),
]
# Not refused in either mode: UNDO is refused in sherlock only, the hint words are also
# nouns and other verbs, and "$verify" is a command for the player
ALLOWED_COMMANDS = [
    ("wishbringer", "undo"),
    ("borderzone", "hints off"),
    ("borderzone", "get hint"),
    ("borderzone", "help man"),
    ("sherlock", "read clue paper"),
    ("sherlock", "wiggins, help"),
    ("sherlock", "help girl"),
    ("trinity", "$verify"),
    ("zork1", "$db"),
    ("spellbreaker", "turn off burin"),
    ("spellbreaker", "break knife with bread"),
]

# game, action, verified
BLOCKED = [
    *[(game, action, False) for game, action in FILE_COMMANDS + UPSTREAM_ONLY_COMMANDS],
    *[(game, action, True) for game, action in FILE_COMMANDS + MODE_COMMANDS],
]
PASSED_THROUGH = [
    *[(game, action, False) for game, action in MODE_COMMANDS + ALLOWED_COMMANDS],
    *[
        (game, action, True)
        for game, action in UPSTREAM_ONLY_COMMANDS + ALLOWED_COMMANDS
    ],
]


def mode_ids(cases: list[tuple[str, str, bool]]) -> list[str]:
    return [
        f"{game}-{action!r}-{'verified' if verified else 'default'}"
        for game, action, verified in cases
    ]


@pytest.mark.dataset_download
@pytest.mark.parametrize(("game", "action", "verified"), BLOCKED, ids=mode_ids(BLOCKED))
def test_file_and_mode_commands_are_blocked(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
    game: str,
    action: str,
    verified: bool,
) -> None:
    monkeypatch.chdir(tmp_path)
    env = TextQuestsEnv(data_dir / game, verified=verified)
    env.reset()
    env.step("look")
    interpreter = mocker.spy(env.frotz, "step")
    assert env.step(action).observation == "Impossible."
    # The interpreter gets only the command that reads the score
    assert {call.args for call in interpreter.call_args_list} <= {("look",), ("score",)}
    assert list(tmp_path.iterdir()) == []


@pytest.mark.dataset_download
@pytest.mark.parametrize(
    ("game", "action", "verified"), PASSED_THROUGH, ids=mode_ids(PASSED_THROUGH)
)
def test_actions_the_blacklist_does_not_match_reach_the_interpreter(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
    game: str,
    action: str,
    verified: bool,
) -> None:
    monkeypatch.chdir(tmp_path)
    env = TextQuestsEnv(data_dir / game, verified=verified)
    env.reset()
    env.step("look")
    interpreter = mocker.spy(env.frotz, "step")
    env.step(action)
    assert interpreter.call_args_list[0].args == (action,)
    assert list(tmp_path.iterdir()) == []


# game, actions before, action, start of the reply by default, start of the reply in verified mode
REPLIES = [
    (
        "seastalker",
        ["Ro", "Bot", "yes"],
        "go to computestor",
        "Impossible.",
        "It's in the north part.\n(north part)\nYou're in the north part of your laboratory.",
    ),
    (
        "seastalker",
        ["Ro", "Bot", "yes"],
        "head for office",
        "Impossible.",
        "(Sorry, but I don't understand. Please reword that or try something else.)",
    ),
    (
        "seastalker",
        ["Ro", "Bot", "yes"],
        "go se",
        "Impossible.",
        "You can't go in that direction.",
    ),
    (
        "zork1",
        ["look"],
        "briefly look",
        "Impossible.",
        'I don\'t know the word "briefly".',
    ),
    ("zork1", ["look"], "otr0", "Impossible.", 'I don\'t know the word "otr0".'),
    (
        "spellbreaker",
        ["look"],
        "turn on zipper",
        "Impossible.",
        "You can't see any zipper here.",
    ),
    (
        "zork1",
        ["look"],
        "quit,",
        "Your score is 0 (total of 360 points), in 1 move.\nThis gives you the rank of "
        "Beginner.\nDo you wish to leave the game? (Y is affirmative):",
        "Impossible.",
    ),
    (
        "zork1",
        ["zzyzx"],
        "oops quit",
        "Your score is 0 (total of 360 points), in 0 moves.\nThis gives you the rank of "
        "Beginner.\nDo you wish to leave the game? (Y is affirmative):",
        "Impossible.",
    ),
    ("zork1", ["zzyzx"], "oops superbrief", "Superbrief descriptions.", "Impossible."),
    (
        "zork1",
        ["look"],
        "say quit",
        'You used the word "quit" in a way that I don\'t understand.',
        "Impossible.",
    ),
    (
        "borderzone",
        ["look"],
        "please hint",
        "[Warning: It is recognized that the temptation for help may at times be so",
        "Impossible.",
    ),
    ("borderzone", ["look", "hint please"], "hint,", "INVISICLUES (TM)", "Impossible."),
    ("witness", ["look"], "$db", "Find them bugs, boss!", "Impossible."),
    (
        "trinity",
        ["look"],
        "$prams",
        "All prams lead to the Kensington Gardens.Palace Gate\n",
        "Impossible.",
    ),
    ("hollywoodhijinx", ["look"], "$wait 5", "Time passes.", "Impossible."),
    (
        "spellbreaker",
        ["look"],
        "extinguish zipper",
        "You can't see that here!",
        "Impossible.",
    ),
    (
        "borderzone",
        ["look"],
        "hints off",
        "[Hints are now disabled for this session.]",
        "[Hints are now disabled for this session.]",
    ),
]
REPLY_CASES = [
    (game, setup, action, verified, reply[verified])
    for game, setup, action, *reply in REPLIES
    for verified in (False, True)
]


@pytest.mark.dataset_download
@pytest.mark.parametrize(
    ("game", "setup", "action", "verified", "reply"),
    REPLY_CASES,
    ids=mode_ids(
        [(game, action, verified) for game, _, action, verified, _ in REPLY_CASES]
    ),
)
def test_reply_to_a_blacklisted_action_in_each_mode(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
    game: str,
    setup: list[str],
    action: str,
    verified: bool,
    reply: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    env = TextQuestsEnv(data_dir / game, verified=verified)
    env.reset()
    for earlier in setup:
        env.step(earlier)
    interpreter = mocker.spy(env.frotz, "step")
    observation = env.step(action).observation
    received = (action,) in {call.args for call in interpreter.call_args_list}
    if reply == "Impossible.":
        assert observation == "Impossible."
        assert not received
    else:
        # The hint menu is drawn after a line of padding
        assert observation.lstrip().startswith(reply)
        assert received
    assert list(tmp_path.iterdir()) == []


@pytest.mark.dataset_download
def test_verified_refuses_the_commands_that_hang_inside_spellbreakers_zipper(
    data_dir: Path, mocker: MockerFixture
) -> None:
    # Given to the interpreter in this position, each of these never returns
    env = TextQuestsEnv(data_dir / "spellbreaker", verified=True)
    env.reset()
    for action in load_walkthrough("spellbreaker", fixed=True)[:33]:
        env.step(action)
    entered = env.step("enter zipper").observation
    assert entered.startswith(
        "It's just big enough to fit in with the zipper fully open."
    )
    interpreter = mocker.spy(env.frotz, "step")
    for action in (
        "turn off zipper",
        "extinguish the pocket",
        "break knife with zipper",
        "fill hole",
        "look at zipper through cube",
    ):
        assert env.step(action).observation == "Impossible."
    assert {call.args for call in interpreter.call_args_list} <= {("look",)}
    assert env.step("exit").observation.startswith("You get out of the hole.")


@pytest.mark.dataset_download
def test_package_scans_exist_in_the_data(data_dir: Path) -> None:
    for game in PACKAGE_SCANS:
        scans = TextQuestsEnv(data_dir / game).package_scans
        assert scans and all(scan.is_file() for scan in scans), game


STATUS_LINE_RE = re.compile(r"Time: +\d{1,2}:\d\d|Score: +-?\d+ +Moves: +\d+")


@pytest.mark.dataset_download
@pytest.mark.parametrize("game", GAMES)
def test_verified_oracle_finishes_with_every_checkpoint_and_full_points(
    data_dir: Path, game: str
) -> None:
    # As walkthrough_solver(verified=True) plays it
    env = TextQuestsEnv(data_dir / game, verified=True)
    result = env.reset()
    best_score = 0
    for action in load_walkthrough(game, fixed=True):
        if _finished(env, result, verified=True):
            break
        env.save_checkpoint(result.observation, result)
        result = env.step(action)
        best_score = max(best_score, result.score)
        assert not STATUS_LINE_RE.search(result.observation), action
    assert env.verified_reached == set(env.verified_checkpoints.values())
    assert best_score == env.max_score
    assert env.state.game_over, "the walkthrough's last action ends the game"
