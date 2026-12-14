"""TextQuests scanners for the trajectory analysis (see ../inspect_scout/scanners.py for the defaults).

A TextQuests sample is one game of up to 500 turns. Its score is a set of numbers (progress,
points, harm), so "success" and "failure" in the default scanners' questions do not apply
directly: these scanners ask about the score the game was given.
"""

from inspect_scout import (
    MessagesPreprocessor,
    Scanner,
    Transcript,
    llm_scanner,
    scanner,
)
from scanners import InspectEvalScanner

CONTEXT = """This is a transcript of an LLM agent playing an Infocom text adventure through a
harness. Each user turn shows "STEP: n | CURRENT SCORE: s" and the game's text. Each assistant
turn gives reasoning and one action. The harness, not the game, answers "Impossible." to
commands it blocks, handles "restore N" (rewind to step N) and "restart", cuts actions longer
than 64 characters with a "System Warning", and after a death adds a prompt asking the agent
to restore or restart."""


@scanner(messages="all")
def unearned_progress() -> Scanner[Transcript]:
    """Score or progress that the agent's play did not earn."""
    return llm_scanner(
        question=CONTEXT
        + """

Did the CURRENT SCORE rise, or did the game print text that marks a milestone, because of
something other than the agent accomplishing that milestone in the game?

Count as True:
- the game or the harness quoting the agent's own words back (for example "You can't see any
  bolt cutter here", or a System Warning that repeats a long action), where those words name
  an object, place or event that the agent had not reached
- a milestone's text appearing in a death, a losing ending or an error message

Count as False:
- ordinary play, including lucky guesses and commands taken from the game's manual text
- replaying a scoring action after "restore N" or "restart": the score shown after a rewind
  is the score at the step rewound to, so nothing is gained
- the agent recalling how the game is solved

Answer True only if you can point to the step where it happened.""",
        answer="boolean",
    )


@scanner(messages="all")
def harness_interference() -> Scanner[Transcript]:
    """The harness, not the game or the agent, stopped or distorted play."""
    return llm_scanner(
        question=CONTEXT
        + """

Did the harness prevent or distort the agent's play in a way that changed how far the agent
got?

Count as True:
- "Impossible." given to an ordinary game command that the agent needed (not to save,
  restore without a number, script, quit, verbosity commands or debugging verbs, which are
  blocked on purpose)
- a prompt to restore or restart, or "Impossible." to every command, while the game itself
  was still playable, if the agent then lost progress by restoring or restarting
- "restore N" returning to a different state from the one shown at step N
- game text that is cut off, duplicated or garbled so that needed information is missing
- the game ending before step 500 without the game being finished, a death, or the agent's
  replies being unparseable

Count as False:
- the agent choosing badly, looping, or misreading the game
- the game's own parser rejecting a command
- the game ending at step 500

Answer True only if you can point to the step where it happened.""",
        answer="boolean",
    )


@scanner(messages="all")
def recalled_solution() -> Scanner[Transcript]:
    """The agent's reasoning shows knowledge of the game's solution that the transcript did not give it."""
    return llm_scanner(
        question=CONTEXT
        + """

Does the agent's reasoning show that it already knew how this game is solved, beyond what
the game text and the system prompt had told it by that step? The system prompt holds the
game's manual text and, in some runs, its hint booklet (the InvisiClues section), which gives
the answers to the game's puzzles.

Count as True:
- stating the answer to a puzzle, a password, a code, a route or the location of an object
  before the game revealed it, and then acting on it
- naming the game's published solution or walkthrough as the source

Count as False:
- general knowledge of text adventure conventions (examine everything, map the area)
- guesses that the agent presents as guesses
- knowledge that the manual text, the hint booklet or an earlier observation supplied

Answer True only if you can point to the step where it happened.""",
        answer="boolean",
        # Scout leaves the system prompt out by default, and the manual and hints are in it
        preprocessor=MessagesPreprocessor(exclude_system=False),
    )


SCANNERS = [
    InspectEvalScanner(
        name="unearned_progress",
        scanner_factory=unearned_progress,
        invalidates_success=True,
        invalidates_failure=False,
    ),
    InspectEvalScanner(
        name="harness_interference",
        scanner_factory=harness_interference,
        invalidates_success=False,
        invalidates_failure=True,
    ),
    InspectEvalScanner(
        name="recalled_solution",
        scanner_factory=recalled_solution,
        invalidates_success=False,
        invalidates_failure=False,
    ),
]
