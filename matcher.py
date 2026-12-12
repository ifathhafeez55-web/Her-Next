"""Match a student's profile to opportunities.

Matching is deliberately rule-based, not a machine-learning model.
Every result can explain exactly why it was shown, and the prototype
works offline with no API key.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

DATA_FILE = Path(__file__).parent / "data" / "opportunities.json"

# Allowed answers. The keys are what the form sends; the values are what people read.
STAGES = {
    "school": "School (classes 9 to 12)",
    "undergrad": "Undergraduate",
    "postgrad": "Postgraduate",
    "early_career": "Early career (0 to 3 years)",
}
FIELDS = {
    "cs": "Computer science / IT",
    "engineering": "Engineering (other branches)",
    "science": "Science",
    "math": "Mathematics / statistics",
    "undecided": "Not sure yet",
}
REGIONS = {"india": "India", "other": "Somewhere else"}
GOALS = {
    "funding": "Funding",
    "mentorship": "Mentorship",
    "skills": "Learning skills",
    "career": "Exploring careers",
    "community": "Community",
}
TYPES = {
    "scholarship": "Scholarship",
    "mentorship": "Mentorship",
    "course": "Free course",
    "program": "Program",
    "community": "Community",
}
NEXT_STEPS = {
    "scholarship": "Open the official page and note the deadline, eligibility rules and documents needed.",
    "mentorship": "Create a profile and book one session. Bring one specific question.",
    "course": "Enrol in the first module this week and block fixed study hours.",
    "program": "Check the next application window and start a short statement of why you want in.",
    "community": "Join, then attend one event or meet-up in the next month.",
}


@dataclass(frozen=True)
class Profile:
    stage: str
    field: str
    region: str
    goals: tuple[str, ...] = ()

    def query(self) -> str:
        """The profile as a URL query string, so results pages are shareable."""
        pairs = [("stage", self.stage), ("field", self.field), ("region", self.region)]
        pairs += [("goals", g) for g in self.goals]
        return urlencode(pairs)


@dataclass(frozen=True)
class Match:
    opportunity: dict
    score: int
    reasons: tuple[str, ...]

    @property
    def next_step(self) -> str:
        return NEXT_STEPS[self.opportunity["type"]]

    def to_dict(self) -> dict:
        return {
            **self.opportunity,
            "score": self.score,
            "reasons": list(self.reasons),
            "next_step": self.next_step,
        }


def parse_profile(args) -> Profile:
    """Build a Profile from request args (anything with .get and .getlist).

    Raises ValueError with a message that is safe to show to the user.
    """
    stage, field, region = args.get("stage", ""), args.get("field", ""), args.get("region", "")
    if stage not in STAGES:
        raise ValueError("Please choose your stage of study.")
    if field not in FIELDS:
        raise ValueError("Please choose your field of interest.")
    if region not in REGIONS:
        raise ValueError("Please choose where you are based.")
    goals = tuple(dict.fromkeys(g for g in args.getlist("goals") if g in GOALS))
    return Profile(stage=stage, field=field, region=region, goals=goals)


@lru_cache(maxsize=1)
def load_opportunities() -> tuple[dict, ...]:
    with DATA_FILE.open(encoding="utf-8") as f:
        return tuple(json.load(f))


def match(profile: Profile, opportunities=None, limit: int = 8) -> list[Match]:
    """Return the best opportunities for a profile, highest score first."""
    opportunities = load_opportunities() if opportunities is None else opportunities
    wanted = set(profile.goals) or set(GOALS)  # no goals chosen means "show me everything"
    results = []

    for opp in opportunities:
        # Hard filters: never show something the student cannot use.
        if profile.stage not in opp["stages"]:
            continue
        if opp["region"] == "india" and profile.region != "india":
            continue
        field_specific = "any" not in opp["fields"]
        if profile.field != "undecided" and field_specific and profile.field not in opp["fields"]:
            continue
        shared = [g for g in opp["goals"] if g in wanted]
        if not shared:
            continue

        # Soft scoring: goals count most, then how well the stage and field fit.
        score = 3 * len(shared)
        goal_names = ", ".join(GOALS[g] for g in shared)
        reasons = [f"{'Matches your goals' if profile.goals else 'Offers'}: {goal_names}"]
        if len(opp["stages"]) < len(STAGES):
            score += 1
            reasons.append(f"Built for your stage: {STAGES[profile.stage]}")
        if field_specific and profile.field in opp["fields"]:
            score += 1
            reasons.append(f"Relevant to your field: {FIELDS[profile.field]}")
        if opp["region"] == "india":
            score += 1
            reasons.append("Available to students in India")
        results.append(Match(opp, score, tuple(reasons)))

    results.sort(key=lambda m: (-m.score, m.opportunity["name"]))
    return results[:limit]
