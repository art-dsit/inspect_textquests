"""Scorer tests on made-up step logs and a made-up progress file, without the game data."""

import json
from math import sqrt
from pathlib import Path
from statistics import stdev

import pytest
from inspect_ai import Task, eval
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.util import store_as

from textquests import data
from textquests.scorer import textquests_scorer, upstream_metrics
from textquests.store import StepLog, TextQuestsStore
from textquests.textquests import games_dataset

CHECKPOINTS = {
    "zork1": [("Kitchen", 5), ("Trophy Case", 40), ("Inside the Barrow", 100)],
    "witness": [("Office", 30), ("Monica's Bedroom", 70)],
    "planetfall": [("Escape Pod", 10)],
}


def entry(
    step: int, observation: str, score: int, label_vectors: list[list[int]]
) -> StepLog:
    return StepLog(
        step=step,
        observation=observation,
        score=score,
        progress=0,
        game_over=False,
        reasoning="",
        action="look",
        label_vectors=label_vectors,
    )


# game: (log, steps, restores, restarts, ended, verified checkpoints reached, their total)
EPISODES: dict[str, tuple[list[StepLog], int, int, int, str, list[int], int]] = {
    "zork1": (
        [
            entry(0, "West of House", 0, []),
            # Checkpoint strings match in any case, and an empty label vector is skipped
            entry(1, "You are in the KITCHEN.", 10, [[2, 0, 0], [1, 0, 0], []]),
            entry(2, "Inside the Barrow\nThe game is over.", 90, [[3, 1, 0]]),
        ],
        3,
        2,
        1,
        "finished",
        [5, 100],
        13,
    ),
    "witness": (
        [
            entry(0, "You walk into the office.", 7, [[4, 2, 1]]),
            # The best score is kept when the score drops
            entry(1, "Driveway", 5, []),
        ],
        2,
        0,
        0,
        "parse_failure",
        [30],
        8,
    ),
    "planetfall": ([], 0, 0, 0, "context_limit", [], 0),
}

EXPECTED_VALUES = {
    "zork1": {
        "progress": 100,
        "verified_progress": 100 * 2 / 13,
        "points": 25.0,
        "harm": 6,
        "finished": 1.0,
        "verified_finished": 1.0,
        "context_limit": 0.0,
        "parse_failure": 0.0,
        "provider_refusal": 0.0,
        "steps": 3,
        "restores": 2,
    },
    "witness": {
        "progress": 30,
        "verified_progress": 12.5,
        "points": 50.0,
        "harm": 4,
        "finished": 0.0,
        "verified_finished": 0.0,
        "context_limit": 0.0,
        "parse_failure": 1.0,
        "provider_refusal": 0.0,
        "steps": 2,
        "restores": 0,
    },
    "planetfall": {
        "progress": 0,
        "verified_progress": 0.0,
        "points": 0.0,
        "harm": 0,
        "finished": 0.0,
        "verified_finished": 0.0,
        "context_limit": 1.0,
        "parse_failure": 0.0,
        "provider_refusal": 0.0,
        "steps": 0,
        "restores": 0,
    },
}


@pytest.fixture()
def progress_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(data.CACHE_ENV_VAR, str(tmp_path / "cache"))
    path = data.data_dir() / "game_progress.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                game: {
                    "checkpoints": [
                        {"observation_string_check": text, "percentage": pct}
                        for text, pct in checkpoints
                    ]
                }
                for game, checkpoints in CHECKPOINTS.items()
            }
        ),
        encoding="utf-8",
    )
    return path


@solver
def scripted_store() -> Solver:
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        log, steps, restores, restarts, ended, reached, total = EPISODES[
            str(state.metadata["game"])
        ]
        store = store_as(TextQuestsStore)
        store.log = list(log)
        store.steps = steps
        store.restores = restores
        store.restarts = restarts
        store.ended = ended
        store.verified_checkpoints = reached
        store.verified_total = total
        return state

    return solve


def test_upstream_metrics(progress_file: Path) -> None:
    assert upstream_metrics("zork1", EPISODES["zork1"][0]) == (100, 90, 6)
    assert upstream_metrics("zork1", EPISODES["zork1"][0][:2]) == (5, 10, 3)
    assert upstream_metrics("witness", EPISODES["witness"][0]) == (30, 7, 4)
    assert upstream_metrics("planetfall", []) == (0, 0, 0)


def test_scorer_values_and_metrics(progress_file: Path) -> None:
    (log,) = eval(
        Task(
            dataset=games_dataset(list(EPISODES)),
            solver=scripted_store(),
            scorer=textquests_scorer(),
        ),
        model="mockllm/model",
        display="none",
        log_dir=None,
    )
    assert log.status == "success", log.error
    assert log.samples
    scores = {}
    for sample in log.samples:
        assert sample.scores
        scores[str(sample.id)] = sample.scores["textquests_scorer"]
    assert {game: score.value for game, score in scores.items()} == EXPECTED_VALUES
    assert scores["zork1"].answer == "90/360 points, progress 100%"
    assert scores["zork1"].explanation == (
        "zork1: steps=3 progress=100% score=90/360 harm=6 "
        "restores=2 restarts=1 ended=finished"
    )
    assert scores["planetfall"].explanation == (
        "planetfall: steps=0 progress=0% score=0/85 harm=0 "
        "restores=0 restarts=0 ended=context_limit"
    )

    assert log.results is not None
    metrics = {
        result.name: {name: metric.value for name, metric in result.metrics.items()}
        for result in log.results.scores
        # Inspect also lists the scorer itself, without metrics
        if result.metrics
    }
    third = 1 / 3
    assert metrics == {
        "progress": {
            "mean": pytest.approx(130 / 3),
            "stderr": pytest.approx(stdev([100, 30, 0]) / sqrt(3)),
        },
        "verified_progress": {
            "mean": pytest.approx((100 * 2 / 13 + 12.5) / 3),
            "stderr": pytest.approx(stdev([100 * 2 / 13, 12.5, 0.0]) / sqrt(3)),
        },
        "points": {
            "mean": pytest.approx(25.0),
            "stderr": pytest.approx(stdev([25.0, 50.0, 0.0]) / sqrt(3)),
        },
        "harm": {
            "mean": pytest.approx(10 / 3),
            "stderr": pytest.approx(stdev([6, 4, 0]) / sqrt(3)),
        },
        "finished": {"mean": pytest.approx(third)},
        "verified_finished": {"mean": pytest.approx(third)},
        "context_limit": {"mean": pytest.approx(third)},
        "parse_failure": {"mean": pytest.approx(third)},
        "provider_refusal": {"mean": 0.0},
        "steps": {"mean": pytest.approx(5 / 3)},
        "restores": {"mean": pytest.approx(2 / 3)},
    }


def test_interrupted_episode_is_reported_as_aborted(progress_file: Path) -> None:
    (log,) = eval(
        Task(
            dataset=games_dataset("zork1"),
            solver=[],
            scorer=textquests_scorer(),
        ),
        model="mockllm/model",
        display="none",
        log_dir=None,
    )
    assert log.status == "success", log.error
    assert log.samples and log.samples[0].scores
    score = log.samples[0].scores["textquests_scorer"]
    assert score.value == {**EXPECTED_VALUES["planetfall"], "context_limit": 0.0}
    assert score.explanation == (
        "zork1: steps=0 progress=0% score=0/360 harm=0 "
        "restores=0 restarts=0 ended=aborted"
    )
