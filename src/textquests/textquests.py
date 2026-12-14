"""TextQuests: How Good are LLMs at Text-Based Video Games?

Long Phan, Mantas Mazeika, Andy Zou, Dan Hendrycks. https://arxiv.org/abs/2507.23701

Follows the maintained upstream harness at
https://github.com/centerforaisafety/simple-evals/tree/8e53435/textquests. The reply format
defaults to that of the original harness, which produced the paper's results:
https://github.com/centerforaisafety/textquests/tree/18dc472.
"""

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample

from textquests.game_info import GAMES, MAX_SCORES
from textquests.scorer import textquests_scorer
from textquests.solver import (
    DEFAULT_MAX_STEPS,
    DEFAULT_OUTPUT_FORMAT,
    DEFAULT_SEED,
    OutputFormat,
    textquests_solver,
    walkthrough_solver,
)
from utils.metadata import load_version_from_yaml

EVAL_VERSION = load_version_from_yaml("textquests")


def games_dataset(games: str | list[str] | None = None) -> MemoryDataset:
    """One sample per game.

    The model's conversation is built by the solver, so the sample input is only a label.
    """
    if games is None:
        selected = GAMES
    else:
        selected = [games] if isinstance(games, str) else list(games)
        unknown = sorted(set(selected) - set(GAMES))
        if unknown:
            raise ValueError(f"Unknown game(s) {unknown}; choose from {GAMES}")
    return MemoryDataset(
        [
            Sample(
                input=f"Play the Infocom game {game}.",
                id=game,
                metadata={"game": game, "max_score": MAX_SCORES[game]},
            )
            for game in selected
        ],
        name="textquests",
    )


@task
def textquests(
    games: str | list[str] | None = None,
    max_steps: int = DEFAULT_MAX_STEPS,
    with_clues: bool = False,
    max_retries: int | None = None,
    seed: int = DEFAULT_SEED,
    canonicalize_history: bool = True,
    output_format: OutputFormat = DEFAULT_OUTPUT_FORMAT,
) -> Task:
    """TextQuests benchmark.

    Args:
        games: Game name or list of game names to run. None runs all 25.
        max_steps: Maximum number of actions per game (upstream default 500).
        with_clues: Include the official InvisiClues hint booklet in the system prompt
            (the "with clues" leaderboard setting).
        max_retries: Attempts to get a parseable reply before abandoning the game. None
            uses the upstream harness's value for the output format: 10 for "json", 3 for
            "xml".
        seed: Z-machine random seed (upstream uses 1). 0 seeds from the clock.
        canonicalize_history: Rewrite assistant turns in the history to the bare reply in
            the output format (the JSON block, or <reasoning>/<action> tags), as upstream
            does. Set False to keep the raw model output.
        output_format: Reply format the prompts ask for. "json" is the original harness that
            produced the paper's results (a {"reasoning", "action"} block); "xml" is the
            maintained upstream harness (<reasoning>/<action> tags). With "xml", run OpenAI
            reasoning models with -M responses_api=false: through the Responses API GPT-5
            sometimes replies with the bare word "analysis" and the game ends as
            parse_failure.
    """
    return Task(
        dataset=games_dataset(games),
        solver=textquests_solver(
            max_steps=max_steps,
            with_clues=with_clues,
            max_retries=max_retries,
            seed=seed,
            canonicalize_history=canonicalize_history,
            output_format=output_format,
        ),
        scorer=textquests_scorer(),
        version=EVAL_VERSION,
        metadata={
            "with_clues": with_clues,
            "max_steps": max_steps,
            "output_format": output_format,
        },
    )


# With the tag format GPT-5 loses games to replies that are only the word "analysis"
VERIFIED_OUTPUT_FORMAT: OutputFormat = "json"
# The provider's prompt filter and malformed replies come in runs of several
VERIFIED_MAX_RETRIES = 10


# Left out: sherlock needs tide times from its package newspaper, which the data does not have
VERIFIED_GAMES = [game for game in GAMES if game != "sherlock"]


@task
def textquests_verified(games: str | list[str] | None = None) -> Task:
    """TextQuests Verified: the benchmark with corrected progress scoring.

    The prompts and 500-step budget of `textquests` with the settings fixed (JSON replies,
    10 retries), played in the corrected environment (see `TextQuestsEnv`) on 24 of the 25
    games. The system prompt opens with a note that the game is fiction, and five games
    show the model scans from the game's package with the first turn. Sherlock is left out: it cannot be finished without the tide times in its package
    newspaper, which the data does not have. The headline metric is `verified_progress`: the
    share of each game's audited checkpoints reached, in any order (see
    textquests/verified.py). An episode finishes when the game ends after its verified 100%
    checkpoint. Scores are not comparable with the paper's or the leaderboard's.

    Args:
        games: Game name or list of game names to run. None runs all 24.
    """
    selected = VERIFIED_GAMES if games is None else games
    excluded = {"sherlock"} & (
        {selected} if isinstance(selected, str) else set(selected)
    )
    if excluded:
        raise ValueError(
            "sherlock is not part of TextQuests Verified: seven of its twelve checkpoints "
            "need the tide times in its package newspaper, which the data does not have. "
            "The textquests task plays it."
        )
    return Task(
        dataset=games_dataset(selected),
        solver=textquests_solver(
            output_format=VERIFIED_OUTPUT_FORMAT,
            max_retries=VERIFIED_MAX_RETRIES,
            verified=True,
        ),
        scorer=textquests_scorer(),
        version=EVAL_VERSION,
        metadata={"output_format": VERIFIED_OUTPUT_FORMAT},
    )


@task
def textquests_walkthrough(
    games: str | list[str] | None = None,
    seed: int = DEFAULT_SEED,
) -> Task:
    """Oracle task: replays each game's bundled walkthrough without a model.

    Args:
        games: Game name or list of game names to run. None runs all 25.
        seed: Z-machine random seed (upstream uses 1). 0 seeds from the clock.
    """
    return Task(
        dataset=games_dataset(games),
        solver=walkthrough_solver(seed=seed),
        scorer=textquests_scorer(),
        version=EVAL_VERSION,
    )
