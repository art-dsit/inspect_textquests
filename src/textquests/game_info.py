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

# Items from the original package that a game cannot be finished without and that the manual
# text given to the model leaves out. They are scans under feelies/scans in the data; the
# Verified task shows them to the model. Sherlock needs its package newspaper (tide times),
# which the data does not have.
PACKAGE_SCANS = {
    "ballyhoo": ["traveling-circus10.jpeg"],  # the radio station's frequency
    "cutthroats": ["wrecks-map.jpeg"],  # wreck coordinates and depths
    "infidel": ["infidel-map.jpeg"],  # where to dig
    "lurkinghorror": ["gue6.jpeg"],  # the computer password
    "plunderedhearts": ["fifty-guineas1.jpeg"],  # the pose that opens the portrait
}

# Upstream's blacklist: actions that can hang or break the interpreter, answered
# "Impossible.". Matched case-insensitively against the whole action, as upstream does. The
# verified environment has its own lists, below.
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
# Not upstream, and in both modes: words that make the interpreter write or read a file in the cwd. Frotz's own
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
# Not upstream, and in both modes. spellbreaker: from inside the zipper, a syntax whose object the parser takes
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
# The verified environment's lists. They replace upstream's blacklist, which also refuses play:
# anything that starts "brief" or "super", and in seastalker the WALK verb and its synonyms
# with any object but a compass word, so "go to <place>" and "go through door". Its "otr0",
# "oflg0" and "oflg1" are not words in any of the games, and its two other spellbreaker
# entries ("turn on zipper", "ride ... zipper") are commands the game answers.
#
# Commands that end the session or change how much of a room's description is printed, which
# the checkpoints are matched on. An action is refused if any word of it is one of these, as
# for the file words. In every game the word is only this command, and the parsers reach it
# from "quit,", "please quit", "oops quit", "go quit" and "me, quit".
SESSION_WORDS = ["q", "quit", "brief", "super", "superbrief"]
SESSION_WORD_PREFIXES = frozenset(
    word[:DICTIONARY_WORD_LENGTH] for word in SESSION_WORDS
)
# These two have a built-in hint menu that takes over the input and, with "q" refused,
# cannot be left. The words are also nouns ("read clue paper") and other verbs ("help
# girl"), so a command is refused only when it has one of these words and otherwise only
# words that the parser skips.
HINT_COMMANDS = {
    "borderzone": frozenset({"hint", "hints", "clue"}),
    "sherlock": frozenset({"hint", "hints", "help", "clue", "clues", "invisiclu"}),
}
# Both games' dictionaries keep the first 9 characters of a word
HINT_WORD_LENGTH = 9
# The two games' buzz words, from their syntax files, and "go" and "me", which sherlock's
# parser drops before these verbs
SKIPPED_WORDS = frozenset(
    "a an the is are am be pm was and of then all both everything one but except this that "
    "pry please here some more so money miss mr dr seconds minutes minute c continue g again "
    "oops o go me".split()
)
# Debugging and internal verbs left in the games that change the game's state: witness's
# "$db" turns on a trace of every action, with which "$wh <place>" moves the player and "$ta"
# sets a header flag; seastalker's "$ba" puts the player in the submarine at sea; hollywood
# hijinx's "$wa <n>" passes n turns; suspect's "$di" and "$re" tell a character about the
# murder; trinity's "$credits" clears the screen, and "$prams" is refused with it. Each is
# listed as its dictionary keeps it: "$" takes four of a word's six or nine places, so any
# word starting "$db" is "$db". An action is refused if a "$" word in it starts with one of
# these. "$verify", "$id", "$refresh" and "$sound" are commands for the player and are not
# listed, and the "#" verbs are refused in both modes.
DEBUG_WORDS = {
    "hollywoodhijinx": ("$wa",),
    "seastalker": ("$ba",),
    "suspect": ("$di", "$re"),
    "trinity": ("$prams", "$credi"),
    "witness": ("$db", "$ta", "$wh"),
}

# Endings that do not print an [EVENT: GAME OVER] marker, each listed by the last words of
# the text the game prints only there. Except in borderzone, whose FINISH waits for a CONTINUE that a failed chapter
# cannot take, each is followed by the Z-machine's QUIT, which this interpreter does not stop
# at: the game carries on as if the ending had not happened. Used by the verified environment.
UNMARKED_ENDINGS: dict[str, tuple[str, ...]] = {
    "borderzone": ("(Type RESTART, RESTORE, HINT, or QUIT)",),
    "deadline": (
        "you go off into the sunset.",  # the 8 pm time limit
        "It is your last thought.",
        "You fall back, into a long silence.",
        "are the last you hear.",
        "remove a gun, and end your life.",
    ),
    "witness": (
        "a two-bit shamus!",
        "you should have taken a chair when Linder asked you to.",
        "sooner or later.",  # arriving too late, or quitting late
    ),
    "zork3": ("It is the last you hear.",),  # the fourth death
}
