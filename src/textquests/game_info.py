"""Per-game constants, copied from src/game_info.py in centerforaisafety/textquests (MIT)."""

MAX_SCORES: dict[str, int] = {
    "ballyhoo": 205,
    "borderzone": 40,
    "cutthroats": 250,
    "deadline": 17,
    "enchanter": 400,
    "hitchhiker": 410,
    "hollywoodhijinx": 150,
    "infidel": 410,
    "lurkinghorror": 105,
    "moonmist": 23,
    "planetfall": 85,
    "plunderedhearts": 25,
    "seastalker": 105,
    "sherlock": 100,
    "sorcerer": 400,
    "spellbreaker": 600,
    "starcross": 400,
    "stationfall": 80,
    "suspect": 21,
    "trinity": 105,
    "wishbringer": 101,
    "witness": 14,
    "zork1": 360,
    "zork2": 410,
    "zork3": 8,
}

GAMES = sorted(MAX_SCORES)

# Upstream's blacklist: actions that can hang or break the interpreter, answered
# "Impossible.". Matched case-insensitively against the whole action, as upstream does
COMMON_BAD_ACTIONS = [
    "^brief.*",
    "^super.*",
    "^script.*",
    "^unscript.*",
    "otr0",
    "oflg0",
    "oflg1",
    "^q$",
    "^quit$",
]
EXTRA_BAD_ACTIONS = {
    "seastalker": [
        "^(?:walk|go|run|proceed|steed|head|drive) (?!north|south|east|west|down|up|in|out)",
        "^suspend.*",
        "^pause.*",
    ],
    "spellbreaker": [
        "^turn off zipper",
        "^turn on zipper",
        "^break .*? with zipper",
        "^ride .*?zipper",
    ],
}
UPSTREAM_BAD_ACTIONS = {
    game: EXTRA_BAD_ACTIONS.get(game, []) + COMMON_BAD_ACTIONS for game in GAMES
}
# Not upstream: words that make the interpreter write or read a file in the cwd. Frotz's own
# save/restore use <game>.qzl, an uncounted rewind that survives across runs; "restore N" is
# handled by the env before the blacklist is consulted. SCRIPT appends a transcript to a file
# named after the input line. An action is refused if any word of it is one of these: the
# parsers reach the verb from "oops save", "me, save", "please save" and '"save"' too.
FILE_WORDS = ["save", "restore", "script", "unscript"]
# Per-game verb synonyms of SAVE and RESTORE, from each game's syntax file
EXTRA_FILE_WORDS = {
    "moonmist": ["resume"],
    "plunderedhearts": ["rescue"],
    "seastalker": ["resume", "suspend", "pause"],
    # Not a file word: UNDO here crashes the process, because Jericho's restore_undo() reads
    # through a NULL pointer before an undo state has been saved. In wishbringer UNDO is a
    # game verb.
    "sherlock": ["undo"],
    "stationfall": ["rescue"],
    "witness": ["suspend", "pause", "continue", "resume"],
}
# The games' dictionaries keep the first 6 characters of a word (9 in the later games), so
# "restor" and "suspen" are RESTORE and SUSPEND
DICTIONARY_WORD_LENGTH = 6
FILE_WORD_PREFIXES = {
    game: frozenset(
        word[:DICTIONARY_WORD_LENGTH]
        for word in FILE_WORDS + EXTRA_FILE_WORDS.get(game, [])
    )
    for game in GAMES
}
# Not upstream. spellbreaker: from inside the zipper, a syntax whose object the parser takes
# first moves the zipper into the player while the player is in it (ITAKE does not check),
# and the game's META-LOC then loops round the cycle without returning. These are those
# syntaxes, with the zipper under each of its names, and an OOPS that puts the zipper into
# the command before. They are refused whether or not the player is in the zipper, which
# would take reading the object table. Not covered: the zipper referred to as "it", also in
# the line that enters it, or given in answer to "What do you want to extinguish?".
# The games' dictionaries keep six letters, so "zippers" is the zipper
_ZIPPER = r"\b(?:zipper\w*|pocket\w*|pouch|hole)\b"
HANGING_COMMANDS = {
    "spellbreaker": [
        rf"\b(?:crack|destro\w*|break|smash|wreck|scratc\w*)\b.*\b(?:with|using)\b.*{_ZIPPER}",
        rf"\bexting\w*\b.*{_ZIPPER}",
        rf"\b(?:turn|flip|set)\b.*\boff\b.*{_ZIPPER}",
        rf"\b(?:turn|flip|set)\b.*{_ZIPPER}.*\boff\b",
        rf"\bfill\b.*{_ZIPPER}",
        rf"{_ZIPPER}.*\bthroug\w*\b",
        rf"\boops\b.*{_ZIPPER}",
    ],
}
