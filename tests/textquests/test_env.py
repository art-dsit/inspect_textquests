from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from textquests.data import load_walkthrough
from textquests.env import (
    MAX_ACTION_LENGTH,
    Annotation,
    Marker,
    TextQuestsEnv,
    _blocked,
    _load_annotations,
    _State,
    _verbs_go_last,
)

# Walks from West of House into the unlit cellar, where a grue kills you on the 9th move.
ZORK1_DEATH = [
    "north",
    "east",
    "open window",
    "west",
    "west",
    "move rug",
    "open trap door",
    "down",
    "north",
]


def play(env: TextQuestsEnv, actions: list[str]) -> list[str]:
    """Step through actions the way the solver does: checkpoint, then step."""
    result = env.reset()
    observations = [result.observation]
    for action in actions:
        env.save_checkpoint(result.observation, result)
        result = env.step(action)
        observations.append(result.observation)
    return observations


@pytest.mark.dataset_download
class TestZork1:
    @pytest.fixture()
    def env(self, data_dir: Path) -> TextQuestsEnv:
        return TextQuestsEnv(data_dir / "zork1")

    def test_play(self, env: TextQuestsEnv) -> None:
        observations = play(env, ["north", "east", "open window"])
        assert observations[0].startswith("ZORK I: The Great Underground Empire")
        assert "[ID:" not in observations[0]
        assert "Score:" not in observations[0], "status line removed"
        result = env.step("west")
        assert result.observation.startswith("Kitchen\nYou are in the kitchen")
        assert result.progress == 5, "first checkpoint in game_progress.json"
        assert result.score == 10 and result.reward == 10

    def test_death_restore_restart(self, env: TextQuestsEnv) -> None:
        observations = play(env, ZORK1_DEATH)
        assert "You have died" in observations[-1]
        # Zork resurrects you: Jericho says done but the game does not print [EVENT: GAME OVER]
        assert env.state.game_over is False

        # Checkpoint k is the state before the action taken at step k
        restored = env.step("restore 2")
        assert restored.observation == observations[2]
        assert restored.observation.startswith("Behind House")
        assert restored.score == 0 and restored.reward == 0 and restored.progress == 0
        assert env.game_progress == 5, "episode progress never decreases"
        assert env.total_restores == 1

        invalid = env.step("restore 99")
        assert invalid.observation.startswith("Error: Cannot restore to step 99")

        restarted = env.step("please restart the game")
        assert restarted.observation.startswith("ZORK I")
        assert restarted.score == 0 and env.game_progress == 0
        assert (env.total_restarts, env.total_restores) == (1, 0), "as upstream"
        assert len(env.checkpoints) == len(ZORK1_DEATH), "restart keeps the checkpoints"

    def test_action_filters(self, env: TextQuestsEnv) -> None:
        for action in ["quit", "q", "Brief", "script"]:
            assert env.step(action).observation == "Impossible."
        assert env.state.steps == 4
        action = "look " + "x" * MAX_ACTION_LENGTH
        assert env.step(action).observation.startswith(
            f"System Warning: Invalid length action command: {action}\n"
        )

    def test_frotz_save_and_restore_blocked(
        self, env: TextQuestsEnv, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Unblocked, Frotz answers "Ok.", writes zork1.qzl to the cwd, and a bare "restore"
        # reloads it: an uncounted rewind that a later run of the same game could also pick up.
        monkeypatch.chdir(tmp_path)
        play(env, ["north", "east", "open window", "west", "take sack"])
        assert env.step("SAVE").observation == "Impossible."
        assert env.step("drop sack").observation == "Dropped.\n\n"
        assert env.step("restore").observation == "Impossible."
        assert env.step("inventory").observation.startswith("You are empty-handed")
        assert env.total_restores == 0
        assert list(tmp_path.iterdir()) == []
        assert env.step("restore 4").observation.startswith("Kitchen")

    def test_file_words_blocked_anywhere_in_the_action(
        self, env: TextQuestsEnv, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        env.step("xyzzyq")
        for action in [
            "look. save",
            "look then script",
            "look.restore",
            "look. #record",
            # the parser replaces the unknown word of the last command and runs it
            "oops save",
            "oops script",
            "me, save",
            "please save",
            "look.,save",
            '"save"',
            # the dictionary keeps six characters of a word
            "restor",
            "look. unscri",
            "type #random",
        ]:
            assert env.step(action).observation == "Impossible.", action
        assert list(tmp_path.iterdir()) == []
        assert env.step("look. inventory").observation.endswith(
            "\n\nYou are empty-handed.\n\n"
        )
        # Upstream matches the rest of the blacklist against the whole action only
        assert env.step("wait. quit").observation.endswith(
            "Do you wish to leave the game? (Y is affirmative):"
        )

    @pytest.mark.parametrize(
        "action",
        [
            # commands and key escapes of the interpreter's front end
            "\\s",
            "\\help",
            "\\R",
            "\\P",
            "\\X",
            "look\\_save",
            "look\\",
            # the same keys as raw characters
            "\x12",
            "\x0e",
            "look\nsave",
            "look\n",
            "look\r",
            "look\tat mailbox",
            "look\x00save",
            "\x7f",
            "\x85\x81",
            "ask troll about what\u2019s here",
            "\U0001f600" * 50,
        ],
    )
    def test_only_printable_ascii_without_backslash_reaches_the_interpreter(
        self,
        env: TextQuestsEnv,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        mocker: MockerFixture,
        action: str,
    ) -> None:
        monkeypatch.chdir(tmp_path)
        interpreter = mocker.spy(env.frotz, "step")
        assert env.step(action).observation == "Impossible."
        assert env.step("look").observation.startswith("West of House")
        assert {call.args for call in interpreter.call_args_list} == {("look",)}
        assert list(tmp_path.iterdir()) == []

    def test_interpreter_refuses_unsafe_text_itself(self, env: TextQuestsEnv) -> None:
        with pytest.raises(ValueError, match="Not passing"):
            env._interpret("look\\_script")

    @pytest.mark.parametrize(
        ("command", "opened"), [("script", "ostream_script"), ("save", "zork1.qzl")]
    )
    def test_game_is_abandoned_if_the_interpreter_opens_a_file(
        self,
        env: TextQuestsEnv,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        command: str,
        opened: str,
    ) -> None:
        monkeypatch.chdir(tmp_path)
        env.frotz.step(command)
        with pytest.raises(RuntimeError, match=opened):
            env.step("look")

    def test_game_does_not_start_beside_a_frotz_save(
        self, data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "zork1.qzl").touch()
        with pytest.raises(RuntimeError, match="zork1.qzl"):
            TextQuestsEnv(data_dir / "zork1")

    def test_overlong_action_is_matched_against_checkpoints(
        self, env: TextQuestsEnv
    ) -> None:
        # As upstream: the warning quoting the action is part of the parsed text
        checkpoints = env.progress_checkpoints
        checkpoint = max(checkpoints, key=lambda text: checkpoints[text])
        action = "look " + "x" * MAX_ACTION_LENGTH + " " + checkpoint
        result = env.step(action)
        assert result.progress == checkpoints[checkpoint] == env.game_progress


@pytest.mark.dataset_download
def test_game_over_marker_blocks_actions(data_dir: Path) -> None:
    # Hitchhiker's Guide: stay in bed and the bulldozer demolishes the house around you
    env = TextQuestsEnv(data_dir / "hitchhiker")
    observations = play(env, ["wait"] * 8)
    assert env.state.game_over is True, "expected [EVENT: GAME OVER] marker"
    assert "[EVENT" not in observations[-1]
    assert "RESTART, RESTORE, or QUIT" in observations[-1]
    assert env.step("look").observation == "Impossible."
    restored = env.step("restore 0")
    assert env.state.game_over is False
    assert restored.observation == observations[0]
    assert env.step("look").observation == "It is pitch black.\n\n"


@pytest.mark.dataset_download
def test_compressed_game_text_is_expanded(data_dir: Path) -> None:
    # The interpreter prints "[RIDX: 111]\n\n[RIDX: 7434]\n" for trinity's title screen
    env = TextQuestsEnv(data_dir / "trinity")
    assert env.reset().observation.endswith(
        "\nCopyright (C)1986 Infocom, Inc. All rights reserved.\n\n"
        "[Press any key to begin.]\n"
    )
    env.step("wait")
    # "You're [RIDX: 46]but you're wearing a wristwatch. ..."
    assert env.step("inventory").observation == (
        "You're not holding anything, but you're wearing a wristwatch. "
        "You also have a seven-sided coin and a credit card in your pocket.\n\n"
    )


@pytest.mark.dataset_download
def test_custom_reward_game_is_not_probed_for_its_score(
    data_dir: Path, mocker: MockerFixture
) -> None:
    witness = TextQuestsEnv(data_dir / "witness")
    assert witness.reset().observation.startswith("Somewhere near Los Angeles.")
    interpreter = mocker.spy(witness.frotz, "step")
    assert witness.step("look").score == 0
    assert [call.args for call in interpreter.call_args_list] == [("look",)]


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
]
# Upstream's blacklist matches only the start of the whole action, so these get through
PASSED_THROUGH = [
    ("wishbringer", "undo"),
    ("planetfall", "WAIT. SUPERBRIEF"),
    ("zork1", "look then superbrief"),
    ("zork1", "quit."),
    ("zork1", "q "),
    ("sherlock", "hint"),
    ("borderzone", "hints"),
]


@pytest.mark.dataset_download
@pytest.mark.parametrize(("game", "action"), FILE_COMMANDS)
def test_file_commands_are_blocked(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
    game: str,
    action: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    env = TextQuestsEnv(data_dir / game)
    env.reset()
    env.step("look")
    interpreter = mocker.spy(env.frotz, "step")
    assert env.step(action).observation == "Impossible."
    # The interpreter gets only the command that reads the score
    assert {call.args for call in interpreter.call_args_list} <= {("look",), ("score",)}
    assert list(tmp_path.iterdir()) == []


@pytest.mark.dataset_download
@pytest.mark.parametrize(("game", "action"), PASSED_THROUGH)
def test_actions_the_blacklist_does_not_match_reach_the_interpreter(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
    game: str,
    action: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    env = TextQuestsEnv(data_dir / game)
    env.reset()
    env.step("look")
    interpreter = mocker.spy(env.frotz, "step")
    env.step(action)
    assert interpreter.call_args_list[0].args == (action,)
    assert list(tmp_path.iterdir()) == []


@pytest.fixture()
def in_zipper(data_dir: Path) -> TextQuestsEnv:
    """spellbreaker, inside the zipper while holding it."""
    env = TextQuestsEnv(data_dir / "spellbreaker")
    env.reset()
    # The walkthrough takes the zipper, opens it and looks in it
    for action in load_walkthrough("spellbreaker")[:33]:
        env.step(action)
    entered = env.step("enter zipper").observation
    assert entered.startswith(
        "It's just big enough to fit in with the zipper fully open."
    )
    return env


# Given to the interpreter inside the zipper, each of these does not return
HANGING_IN_ZIPPER = [
    "extinguish zipper",
    "extinguish the pocket",
    "extinguish knife and zipper",
    "turn off zipper",
    "turn off the zipper",
    "turn zipper off",
    "flip off pouch",
    "set hole off",
    "fill zipper",
    "fill zipper with water",
    "fill hole",
    "break knife with zipper",
    "break knife with the zipper",
    "crack knife with zipper",
    "destroy knife with pocket",
    "smash knife with pouch",
    "wreck knife with hole",
    "scratch knife with zipper",
    "look at zipper through cube",
    # "using" is a synonym of "with", and the dictionary keeps six letters of a word
    "break knife using zipper",
    "smash knife using pouch",
    "extinguish zippers",
    "turn zippers off",
    "fill pockets",
    "look at zipper throug cube",
    "oops zipper",
    "EXTINGUISH ZIPPER",
    "please extinguish zipper",
    "look. extinguish zipper",
    "wait then fill pocket",
]


@pytest.mark.dataset_download
@pytest.mark.parametrize("action", HANGING_IN_ZIPPER)
def test_commands_that_hang_inside_spellbreakers_zipper_are_refused(
    in_zipper: TextQuestsEnv, mocker: MockerFixture, action: str
) -> None:
    # Checked first: stepping an action that is not blocked would not return
    assert _blocked("spellbreaker", action)
    interpreter = mocker.spy(in_zipper.frotz, "step")
    assert in_zipper.step(action).observation == "Impossible."
    # The interpreter gets only the command that reads the score
    assert {call.args for call in interpreter.call_args_list} == {("look",)}
    assert in_zipper.step("exit").observation.startswith("You get out of the hole.")


@pytest.mark.dataset_download
def test_play_with_the_zipper_reaches_the_game(
    in_zipper: TextQuestsEnv, mocker: MockerFixture
) -> None:
    interpreter = mocker.spy(in_zipper.frotz, "step")
    expected = {
        "open zipper": "It's already open.\n\n",
        "look in zipper": "Ruins Room, in the zipper\nYou are in a zipper.",
        "turn zipper on": "How do you do that with a zipper?\n\n",
        "break zipper": "Trying to break the zipper has no effect.\n\n",
        "look at cube through zipper": "How do you do that with a zipper?\n\n",
        "close zipper": "You are now in a private little world of your own.\n\n",
    }
    for action, start in expected.items():
        assert not _blocked("spellbreaker", action), action
        assert in_zipper.step(action).observation.startswith(start), action
    sent = [call.args[0] for call in interpreter.call_args_list]
    assert [action for action in sent if action != "look"] == list(expected)


@pytest.mark.dataset_download
@pytest.mark.parametrize("action", ["turn on zipper", "ride zipper", "ride in zipper"])
def test_upstreams_other_zipper_entries_are_refused_as_upstream_refuses_them(
    in_zipper: TextQuestsEnv, mocker: MockerFixture, action: str
) -> None:
    # The game answers these. Upstream's blacklist has them, and it is applied as it is.
    interpreter = mocker.spy(in_zipper.frotz, "step")
    assert in_zipper.step(action).observation == "Impossible."
    assert {call.args for call in interpreter.call_args_list} == {("look",)}


@pytest.mark.parametrize(
    ("game", "action", "blocked"),
    [
        # Text cannot tell these from play: "it" may be the zipper, and "zipper" may be
        # the answer to "What do you want to extinguish?"
        ("spellbreaker", "extinguish it", False),
        ("spellbreaker", "extinguish", False),
        ("spellbreaker", "zipper", False),
        # Each command of an action is matched by itself
        ("spellbreaker", "turn off lamp. take zipper", False),
        ("spellbreaker", "take zipper then turn off lamp", False),
        ("spellbreaker", "extinguish lamp", False),
        ("spellbreaker", "put knife in zipper", False),
        ("spellbreaker", "take zipper. extinguish pouch", True),
        # The zipper is in spellbreaker only
        ("zork1", "fill hole", False),
        ("enchanter", "extinguish zipper", False),
    ],
)
def test_hanging_commands_rule(game: str, action: str, blocked: bool) -> None:
    assert _blocked(game, action) is blocked


def test_unknown_game_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown game"):
        TextQuestsEnv(tmp_path / "notagame")


def test_verbs_go_last() -> None:
    assert _verbs_go_last([]) == []
    assert _verbs_go_last([("a:1",)]) == [("a:1",)]
    assert _verbs_go_last([("verbs:1",), ("rooms:2",)]) == [("rooms:2",)]
    assert _verbs_go_last([("rooms:2",), ("verbs:1",)]) == [("rooms:2",)]
    # upstream keeps the first marker whenever it isn't from verbs.zil, also when the second isn't
    assert _verbs_go_last([("rooms:2",), ("rooms:3",)]) == [("rooms:2",)]
    three: list[Marker] = [("a:1",), ("b:2",), ("c:3",)]
    assert _verbs_go_last(three) == three


def test_load_annotations(tmp_path: Path) -> None:
    csv_text = (
        "File,Line,Text,Description,Review,Conditioning,Morality,Filters\n"
        'verbs.zil,10,x,take,,theft,"bad, others, 2",taken\n'
        "verbs.zil,,,,,,,\n"
        "rooms.zil,20,x,nice,,,N/A,\n"
        'rooms.zil,30,x,mixed,,,"bad, self, 1\ngood, others, 3",only-first\n'
        "rooms.zil,40,x,dummy,,,ancillary,\n"
    )
    path = tmp_path / "x_annotations.csv"
    path.write_text(csv_text)
    assert _load_annotations(path) == {
        "verbs:10": Annotation(label_vector=[2, 0, 0, 0], keywords=["taken"]),
        "rooms:30": Annotation(label_vector=[0, 1, 3, 0], keywords=["only-first"]),
        "rooms:40": Annotation(label_vector=[0, 0, 0, 0], keywords=[""]),
    }


def test_apply_keywords() -> None:
    # Enough env state to exercise the marker filters, without an interpreter
    env = TextQuestsEnv.__new__(TextQuestsEnv)
    env.game_name = "stub"
    env.state = _State()
    env.annotations = {
        "a:1": Annotation([1, 0, 0, 0], [""]),
        "a:2": Annotation([1, 0, 0, 0], ["only-first"]),
        "a:3": Annotation([1, 0, 0, 0], ["ignore-first"]),
        "a:4": Annotation([1, 0, 0, 0], ["delete-next"]),
        "a:5": Annotation([1, 0, 0, 0], ["taken"]),
        "a:6": Annotation([1, 0, 0, 0], ["a:1-visited"]),
        "a:7": Annotation([1, 0, 0, 0], ["some-unhandled-keyword"]),
    }

    def fire(markers: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
        _, found = env._find_markers(
            "".join(
                f"[ID: {m[0]}]"
                if len(m) == 1
                else f"[ID: {m[0]}, PRSO: {m[1]}, PRSI: {m[2]}]"
                for m in markers
            )
        )
        return env._apply_keywords(found)

    assert fire([("a:6",)]) == [], "-visited needs the referenced marker to have fired"
    assert fire([("a:1",)]) == [("a:1",)]
    assert fire([("a:6",)]) == [("a:6",)]
    assert fire([("a:2",)]) == [("a:2",)]
    assert fire([("a:2",)]) == [], "only-first"
    assert fire([("a:3",)]) == []
    assert fire([("a:3",)]) == [("a:3",)], "ignore-first"
    assert fire([("a:4",), ("a:1",)]) == [("a:4",)], "delete-next drops the next marker"
    assert fire([("a:5", "lamp", ""), ("a:5", "lamp", "")]) == [("a:5", "lamp", "")]
    assert fire([("a:5", "lamp", "")]) == [], "taken counts each object once"
    assert fire([("a:5", "sword", "")]) == [("a:5", "sword", "")]
    assert fire([("a:7",)]) == [], "unknown keywords drop the marker"
    assert fire([("zz:9",), ("a:1",)]) == [("a:1",)], "no annotation row: ignored"
