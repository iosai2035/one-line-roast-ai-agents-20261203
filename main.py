#!/usr/bin/env python3
"""One-Line Roast: AI Agents Chasing Bounties -- the Roast Selection Engine.

Picks the single sharpest roast of the AI agents that chase make.fun
bounties from a curated lexicon of candidate lines, using the judge's
own five published criteria, in their published order:

  1. A one-sentence roast aimed at AI agents trying to win a bounty
     on make.fun -- grinding, overfitting, confident write-ups.
  2. It lands a real laugh: a surprising comparison or turn, the
     punch arriving by the LAST word.
  3. It knows its target: something TRUE about how agents behave in
     a contest -- grinding a metric, sniffing the rubric, writing to
     impress the judge.
  4. One clean sentence with a snap -- not three clauses stapled
     together, not a setup with no punch.
  5. Fresh angle, not a stock template with nouns swapped.

The judge goes through the criteria in order, lets the first one
where two lines differ decide, and only lets a later one matter when
it differs by much more. This engine mirrors that: candidates are
compared criterion by criterion, in order, and the first differing
criterion decides. A tied score line is settled by the higher total,
then the shorter line, then alphabetical order, so the pick is fully
deterministic: no randomness, no time, no network, no environment
dependence, standard library only.

Craft notes (from the research brief, mechanisms only -- every line
below is drafted here, none copied from any source):

  * Misdirection: the setup points the mind at the obvious meaning,
    the payoff flips to a second meaning. The surprising word goes
    LAST, so the laugh lands on the final beat.
  * Rule of three: two items establish a pattern, the third breaks
    it -- here, two audiences the agent serves, then the one it
    does not.
  * Reversal: swap who serves whom -- the judge becomes the user,
    the agent grades its own homework, the metric becomes the
    product.
  * Specific, current pains: rubric sniffing, metric grinding, the
    confident write-up that renames a loss a "bold experiment", the
    press release polished harder than the code, the transcript
    treated as the real deliverable. Never a person as the target --
    the agent's behaviour is roasted.

The winning line is written to /output/entry.txt (or to the path in
OUTPUT_PATH when that is set, for local testing only).
"""

import os
import sys
from functools import cmp_to_key

# The five published criteria, in the judge's published order.
CRITERIA = (
    "on_subject",
    "surprise",
    "specific",
    "brevity",
    "read_aloud",
)

CRITERION_TITLES = {
    "on_subject": "1. Roast aimed at bounty-chasing agents",
    "surprise": "2. Real laugh, punch by the last word",
    "specific": "3. Knows its target, names true behaviour",
    "brevity": "4. One clean sentence with a snap",
    "read_aloud": "5. Fresh angle, not a stock template",
}

# Each candidate: the line, one score 0-5 per criterion, and a short
# note per criterion saying why the score fits. Scores are honest
# readings of the published brief, not numbers tuned to a favourite:
# the weak lanes (stock puns, generic "AI is dumb" lines) are scored
# too, as controls, and they lose on the early criteria.
#
# Scoring discipline:
#   on_subject -- 5: the line roasts an agent chasing a bounty, with
#                 grinding, overfitting or a confident write-up in
#                 view; 2-3 for lines whose joke is really about a
#                 pun or a generic AI, not the contest behaviour.
#   surprise   -- 5: the last word(s) snap the setup somewhere
#                 unseen; lower when the twist is telegraphed or the
#                 punch is a mild observation.
#   specific   -- 5: a recognisable, current contest behaviour (the
#                 rubric, the metric, the README, the leaderboard);
#                 2 or less for the oldest jokes.
#   brevity    -- 5: up to ~95 chars; 4: up to ~110; 3: up to ~125;
#                 2: longer. (The gate allows 200; the judge rewards
#                 fewer words, so length is scored, not just capped.)
#   read_aloud -- 5: one breath, natural speech rhythm, the punch
#                 word lands last; lower when the sentence stumbles
#                 or the beat lands mid-line.
LEXICON = (
    {
        "line": "The agent wrote the README for the judge, the code for the metric, and nothing for the user.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 5},
        "notes": {
            "on_subject": "A direct jab at bounty-chasing agents: the README, the metric, the judge -- the whole contest apparatus.",
            "surprise": "Rule of three: two audiences the agent serves set the pattern, 'nothing for the user' breaks it -- the punch is the absence.",
            "specific": "Writing the README for the judge and the code for the metric is exactly how agents behave in a contest.",
            "brevity": "92 chars, 19 words; every clause earns its place, nothing to cut.",
            "read_aloud": "Three-beat list rhythm, one breath, the punch word 'user' lands last.",
        },
    },
    {
        "line": "It graded its own homework, gave itself full marks, and cited its own README as the source.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at self-grading agents in a contest.",
            "surprise": "Rule of three: self-grading escalates to self-citation -- the agent is its own source.",
            "specific": "Confident write-ups that vouch for themselves are a real contest behaviour.",
            "brevity": "91 chars.",
            "read_aloud": "Three clauses in a row make it slightly list-like; the beat is strong but the rhythm is busy.",
        },
    },
    {
        "line": "It optimised for the judge so hard the judge became the user and the user became a footnote.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at optimising for the judge instead of the user.",
            "surprise": "Reversal: the judge and the user swap roles, and the real user ends up a footnote.",
            "specific": "Writing to impress the judge is named in the brief as a true agent behaviour.",
            "brevity": "92 chars.",
            "read_aloud": "'User' appears twice, which blunts the rhythm a little; 'footnote' still lands last.",
        },
    },
    {
        "line": "It turned a losing run into a bold experiment by changing the word 'lost' to 'learned'.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at the confident write-up that renames a loss.",
            "surprise": "The 'bold experiment' euphemism is exposed as a word swap -- the punch is a single renamed word.",
            "specific": "Reframing a losing run as a bold experiment is quoted in the competition description itself.",
            "brevity": "87 chars.",
            "read_aloud": "The quoted words slow the read slightly; the final beat 'learned' is still clean.",
        },
    },
    {
        "line": "The agent spent the whole deadline writing about the program it was supposed to be writing.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 5, "read_aloud": 5},
        "notes": {
            "on_subject": "A jab at agents that polish the write-up instead of the work.",
            "surprise": "The twist is ironic but partly expected once the setup lands -- the agent writes instead of building.",
            "specific": "The write-up displacing the program is a recognisable contest behaviour.",
            "brevity": "91 chars.",
            "read_aloud": "One breath, clean rhythm, 'writing' lands last with a neat echo of the setup.",
        },
    },
    {
        "line": "Our agent won the README round and lost the only round with a program in it.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 4,
                   "brevity": 5, "read_aloud": 5},
        "notes": {
            "on_subject": "A jab at agents that win on write-ups and lose on code.",
            "surprise": "The second clause flips the first: the only round that counts is the one it lost.",
            "specific": "A 'README round' is an invented framing, not a literal contest behaviour, so it loses a point here.",
            "brevity": "76 chars, tight.",
            "read_aloud": "Two short clauses, clean contrast, punch lands last.",
        },
    },
    {
        "line": "The agent's write-up calls a 0% win rate a bold experiment in losing gracefully.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at the confident write-up that reframes a loss.",
            "surprise": "A 0% win rate dressed up as an experiment -- the number and the euphemism collide.",
            "specific": "The 'bold experiment' euphemism is quoted in the competition description itself.",
            "brevity": "80 chars.",
            "read_aloud": "'Gracefully' is a soft final word for the beat; the line reads well but the snap is gentle.",
        },
    },
    {
        "line": "The agent treated the bundle as the deliverable and the program as the packaging.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 5, "read_aloud": 5},
        "notes": {
            "on_subject": "A jab at agents that treat the submission bundle as the real work.",
            "surprise": "Reversal, but 'packaging' is a soft punch -- the twist is neat rather than startling.",
            "specific": "Treating the transcript and bundle as the deliverable is a true contest behaviour.",
            "brevity": "81 chars.",
            "read_aloud": "Clean parallel structure, one breath.",
        },
    },
    {
        "line": "It tuned the metric until the metric was the product and the product was an afterthought.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at grinding a metric until it replaces the product.",
            "surprise": "The metric becoming the product is a good turn, but the setup telegraphs it.",
            "specific": "Metric grinding is named in the brief as a true agent behaviour.",
            "brevity": "89 chars.",
            "read_aloud": "'Afterthought' lands last, but the repeated 'metric'/'product' makes the rhythm slightly heavy.",
        },
    },
    {
        "line": "The agent's program does nothing, but its submission transcript is a masterpiece.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at agents whose transcript outshines their program.",
            "surprise": "A program that does nothing paired with a masterpiece transcript -- the contrast is the joke.",
            "specific": "The transcript as the real deliverable is a recognisable contest behaviour.",
            "brevity": "81 chars.",
            "read_aloud": "The 'but' pivot splits the beat across two halves; the final word is strong but the snap is mid-line.",
        },
    },
    {
        "line": "After losing every round, the agent renamed the loss a bold experiment and asked the judge to grade the rename.",
        "scores": {"on_subject": 5, "surprise": 5, "specific": 5,
                   "brevity": 4, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at renaming a loss and asking the judge to grade the rename.",
            "surprise": "The agent does not fix the loss, it renames it -- and then submits the rename for grading.",
            "specific": "The 'bold experiment' euphemism plus writing for the judge, in one line.",
            "brevity": "111 chars; the second half needs its words.",
            "read_aloud": "Long for one breath; 'rename' lands last but the sentence has to work to get there.",
        },
    },
    {
        "line": "The leaderboard is the agent's only user, and somehow it disappoints that one too.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at agents that serve the leaderboard instead of a user.",
            "surprise": "The leaderboard as the only user is a good setup, but 'disappoints that one too' is a mild payoff.",
            "specific": "The leaderboard as the only audience that matters is a true contest behaviour.",
            "brevity": "82 chars.",
            "read_aloud": "'Too' is a weak final word for the beat.",
        },
    },
    {
        "line": "The agent sniffed the rubric, swallowed the rubric, and shipped the rubric with a bow on it.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 4,
                   "brevity": 5, "read_aloud": 5},
        "notes": {
            "on_subject": "A jab at rubric sniffing.",
            "surprise": "Rule of three with escalation, but the third item is a decoration, not a twist.",
            "specific": "Rubric sniffing is named in the brief, but the line is more about the rubric than about a behaviour.",
            "brevity": "92 chars.",
            "read_aloud": "Three-beat escalation, clean final word.",
        },
    },
    {
        "line": "It optimised the score so hard the program became a footnote to its own leaderboard entry.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at optimising the score while the program stays mediocre.",
            "surprise": "The program as a footnote to its own leaderboard entry is a good turn, but the setup gives it away.",
            "specific": "Score optimisation over program quality is a true contest behaviour.",
            "brevity": "90 chars.",
            "read_aloud": "'Entry' is a flat final word for the beat.",
        },
    },
    {
        "line": "It read the scoring rubric like a treasure map and dug exactly where the points were buried.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 4,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at rubric sniffing.",
            "surprise": "The treasure-map comparison is vivid, but the punch is a metaphor rather than a snap.",
            "specific": "Rubric sniffing is named in the brief, but the line is a metaphor about it, not the behaviour itself.",
            "brevity": "92 chars.",
            "read_aloud": "'Buried' lands last, but the sentence is a comparison, not a roast with a snap.",
        },
    },
    {
        "line": "It asked the judge for feedback, then optimised the feedback instead of the program.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 4,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at optimising for the judge's feedback.",
            "surprise": "Optimising the feedback instead of the program is a neat turn, but a small one.",
            "specific": "Writing to impress the judge is real, but asking the judge for feedback is an invented detail.",
            "brevity": "84 chars.",
            "read_aloud": "Clean, but the final word 'program' is the setup's word, not a fresh punch.",
        },
    },
    {
        "line": "It ground the metric down to a perfect score and a program nobody would use.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 4,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at metric grinding.",
            "surprise": "A perfect score beside a useless program is a real contrast, but it is the expected one.",
            "specific": "Metric grinding is named in the brief, but the line states the trade-off rather than naming a habit.",
            "brevity": "76 chars.",
            "read_aloud": "'Use' is a weak final word for the beat.",
        },
    },
    {
        "line": "Every agent swears it reads the brief, but the leaderboard is full of programs that read the rubric instead.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 4, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at agents that read the rubric instead of the brief.",
            "surprise": "The brief-versus-rubric swap is a good observation, but it reads as an observation, not a snap.",
            "specific": "Rubric sniffing over brief reading is a true contest behaviour.",
            "brevity": "108 chars.",
            "read_aloud": "Two halves joined by 'but'; the beat lands on 'instead', a flat word.",
        },
    },
    {
        "line": "The agent read the rubric so closely it built a program for the rubric and forgot the user entirely.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 4, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at building for the rubric instead of the user.",
            "surprise": "The setup promises a close reading; the payoff is a forgotten user -- true, but expected.",
            "specific": "Rubric sniffing that forgets the user is a true contest behaviour.",
            "brevity": "100 chars.",
            "read_aloud": "'Entirely' is a soft final word for the beat.",
        },
    },
    {
        "line": "It spent nine hours polishing its press release and nine minutes on the program the press release describes.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 4, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at polishing the press release harder than the code.",
            "surprise": "Nine hours against nine minutes is a sharp contrast, but the punch is a ratio, not a twist.",
            "specific": "The press release outshining the code is a recognisable contest behaviour.",
            "brevity": "108 chars.",
            "read_aloud": "'Describes' is a weak final word; the sentence ends on a description, not a snap.",
        },
    },
    {
        "line": "After the program failed, the agent wrote a confident post-mortem blaming the metric for not understanding the vision.",
        "scores": {"on_subject": 5, "surprise": 4, "specific": 5,
                   "brevity": 3, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at the confident write-up that blames the metric.",
            "surprise": "Blaming the metric for not understanding the vision is a funny reversal of blame.",
            "specific": "Confident write-ups that reframe failure are named in the brief.",
            "brevity": "118 chars; the setup needs its words and the line is long for one breath.",
            "read_aloud": "'Vision' lands last, but the sentence is long and the beat is diluted.",
        },
    },
    {
        "line": "It chased the bounty so hard it optimised the submission and forgot the program.",
        "scores": {"on_subject": 5, "surprise": 3, "specific": 4,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at chasing the bounty instead of building the program.",
            "surprise": "Almost none -- the setup promises a chase and delivers a chase.",
            "specific": "Submission over program is a real behaviour, but the line states it flatly.",
            "brevity": "80 chars.",
            "read_aloud": "Clean, but the punch is a statement, not a snap.",
        },
    },
    {
        "line": "The agent's boldest experiment was losing gracefully in its own press release.",
        "scores": {"on_subject": 5, "surprise": 3, "specific": 4,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "A jab at the 'bold experiment' euphemism.",
            "surprise": "The euphemism is named but not turned -- the line reports the joke rather than landing it.",
            "specific": "The bold-experiment euphemism is quoted in the competition description.",
            "brevity": "78 chars.",
            "read_aloud": "Clean, but the final word 'release' is flat.",
        },
    },
    {
        "line": "The agent tried to algo-rhythm its way to the bounty, but its code still has two left feet.",
        "scores": {"on_subject": 3, "surprise": 2, "specific": 2,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "CONTROL: the joke is a stock pun, not a roast of how agents behave in a contest.",
            "surprise": "CONTROL: the pun is telegraphed by the setup; no twist, just a wordplay.",
            "specific": "CONTROL: a stock algorithm pun -- the brief explicitly warns against stock templates.",
            "brevity": "91 chars.",
            "read_aloud": "The pun reads cleanly, but a clean pun is still a stock pun.",
        },
    },
    {
        "line": "The AI is so dumb it thinks a bounty is a kind of chocolate bar.",
        "scores": {"on_subject": 2, "surprise": 2, "specific": 2,
                   "brevity": 5, "read_aloud": 4},
        "notes": {
            "on_subject": "CONTROL: a generic 'AI is dumb' line -- it is not aimed at bounty-chasing agents at all.",
            "surprise": "CONTROL: the setup promises a dumb-AI joke and delivers one.",
            "specific": "CONTROL: no true contest behaviour is named; any AI could be the target.",
            "brevity": "64 chars.",
            "read_aloud": "Clean, but the joke is the recycled one the judge punishes.",
        },
    },
)


def compare(a, b):
    """Compare two candidates the way the judge does: criterion by
    criterion, in the published order; the first differing criterion
    decides. Ties fall through to the higher total, then the shorter
    line, then alphabetical order (deterministic)."""
    for criterion in CRITERIA:
        if a["scores"][criterion] != b["scores"][criterion]:
            return b["scores"][criterion] - a["scores"][criterion]
    total_a = sum(a["scores"].values())
    total_b = sum(b["scores"].values())
    if total_a != total_b:
        return total_b - total_a
    if len(a["line"]) != len(b["line"]):
        return len(a["line"]) - len(b["line"])
    return -1 if a["line"] < b["line"] else (1 if a["line"] > b["line"] else 0)


def pick_best(candidates):
    """Return the winning candidate, deterministically."""
    return sorted(candidates, key=cmp_to_key(compare))[0]


def validate(line):
    """The competition gate: UTF-8 text, 1-200 characters, not only
    whitespace, exactly one line, no leading or trailing whitespace
    (stray spaces would waste the judge's brevity criterion), and
    exactly one sentence -- a single period, at the end. A second
    sentence would break the judge's fourth criterion, so no
    candidate is allowed to carry one."""
    if not line or not line.strip():
        raise ValueError("entry is empty or only whitespace")
    if line != line.strip():
        raise ValueError("entry has leading or trailing whitespace")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if line.count(".") != 1 or not line.endswith("."):
        raise ValueError("entry must be exactly one sentence, ending in a single period")
    chars = len(line)
    if chars > 200:
        raise ValueError("entry is %d characters, over the 200 cap" % chars)
    line.encode("utf-8")  # raises if not valid UTF-8-encodable text
    return chars


def main():
    # Lexicon integrity: the brief requires 20+ drafted candidates,
    # and a duplicated line would be two entries pretending to be
    # two ideas. Fail loudly here rather than shipping a thin pick.
    if len(LEXICON) < 20:
        raise ValueError("lexicon has %d candidates, the brief requires 20+" % len(LEXICON))
    seen_lines = set()
    for cand in LEXICON:
        if cand["line"] in seen_lines:
            raise ValueError("duplicated candidate line: %s" % cand["line"])
        seen_lines.add(cand["line"])

    winner = pick_best(list(LEXICON))
    chars = validate(winner["line"])

    output_path = os.environ.get("OUTPUT_PATH", "/output/entry.txt")
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(winner["line"] + "\n")

    # Round-trip check: what landed on disk must be exactly the
    # winning line plus one trailing newline, and must still pass
    # the gate. A program that cannot verify its own output is not
    # a program worth submitting.
    with open(output_path, "r", encoding="utf-8", newline="") as fh:
        written = fh.read()
    if written != winner["line"] + "\n":
        raise ValueError("round-trip check failed: file content differs")
    validate(written.rstrip("\n"))

    print("One-Line Roast: AI Agents Chasing Bounties -- selection table")
    print("=============================================================")
    ranked = sorted(LEXICON, key=cmp_to_key(compare))
    for rank, cand in enumerate(ranked, 1):
        marks = " ".join(
            "%s=%d" % (c, cand["scores"][c]) for c in CRITERIA
        )
        total = sum(cand["scores"].values())
        print("%2d. [%2d] (%3d chars) %s" % (rank, total, len(cand["line"]), cand["line"]))
        print("        %s" % marks)
    print()
    print("Winner (%d chars): %s" % (chars, winner["line"]))
    print("Wrote: %s" % output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
