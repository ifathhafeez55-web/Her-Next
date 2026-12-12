"""Turn a list of matches into a four-week action plan.

The plan always works without AI (template_plan). If an Anthropic API key is
set, build_plan(use_ai=True) asks Claude to personalise it. Any failure falls
back to the template, so the demo never breaks.
"""
from __future__ import annotations

import json
import os

from matcher import FIELDS, GOALS, STAGES, Match, Profile

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

SYSTEM_PROMPT = (
    "You are a careful guidance counsellor helping a woman or girl act on education "
    "and career opportunities. Use ONLY the opportunities provided. Never invent "
    "deadlines, amounts, eligibility rules or links. Write short, concrete, friendly "
    "tasks. Reply with JSON only: a list of exactly 4 objects, each with "
    '"week" (1 to 4), "title" (string) and "tasks" (list of 2 to 4 strings).'
)


def ai_available() -> bool:
    """True when the SDK is installed and an API key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


def template_plan(profile: Profile, matches: list[Match]) -> list[dict]:
    """A deterministic four-week plan built from the matches."""
    if not matches:
        return []
    first: dict[str, str] = {}
    for m in matches:
        first.setdefault(m.opportunity["type"], m.opportunity["name"])
    top = ", ".join(m.opportunity["name"] for m in matches[:3])

    week2 = ["Collect what applications usually ask for: ID, recent academic records and a short note on your goals."]
    if "mentorship" in first:
        week2.append(f"Write a three-line message for {first['mentorship']}: who you are, what you are working toward, and one question.")
    apply_to = first.get("scholarship") or first.get("program")
    if apply_to:
        week2.append(f"Draft a 150-word statement on why you want {apply_to}.")

    week3 = ["Submit your strongest application first, then the others."]
    if "mentorship" in first:
        week3.append("Book your first mentoring session.")
    if "community" in first:
        week3.append(f"Join {first['community']} and sign up for one event.")

    week4 = [
        f"Start {first['course']} and block two fixed hours a week for it."
        if "course" in first
        else "Pick one skill in your field and set a weekly practice slot.",
        "Set calendar reminders for every deadline you found.",
        "Tell one friend or mentor what you applied for, and ask for feedback.",
    ]
    return [
        {"week": 1, "title": "Shortlist and verify", "tasks": [
            f"Open the official page for your top matches: {top}.",
            "Write down the deadline, eligibility rules and documents needed for each.",
            "Cross out anything you do not qualify for. Keep the best two or three."]},
        {"week": 2, "title": "Get ready to apply", "tasks": week2},
        {"week": 3, "title": "Apply and reach out", "tasks": week3},
        {"week": 4, "title": "Build skills and follow up", "tasks": week4},
    ]


def ai_plan(profile: Profile, matches: list[Match]) -> list[dict]:
    """Ask Claude for a personalised plan. Raises on any problem."""
    import anthropic

    payload = {
        "student": {
            "stage": STAGES[profile.stage],
            "field": FIELDS[profile.field],
            "goals": [GOALS[g] for g in profile.goals] or "no preference",
        },
        "opportunities": [
            {k: m.opportunity[k] for k in ("name", "type", "summary", "eligibility_note")}
            for m in matches[:5]
        ],
    }
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    reply = client.messages.create(
        model=MODEL,
        max_tokens=1200,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": json.dumps(payload)}],
    )
    text = reply.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    plan = json.loads(text)

    # Validate the shape so a malformed reply never reaches the page.
    cleaned = []
    for item in plan:
        tasks = [str(t) for t in item["tasks"]]
        cleaned.append({"week": int(item["week"]), "title": str(item["title"]), "tasks": tasks})
    if len(cleaned) != 4 or not all(c["tasks"] for c in cleaned):
        raise ValueError("Unexpected plan shape")
    return cleaned


def build_plan(profile: Profile, matches: list[Match], use_ai: bool = False) -> dict:
    """Return {"weeks": [...], "source": "ai" | "template", "notice": str | None}."""
    if use_ai and matches:
        try:
            return {"weeks": ai_plan(profile, matches), "source": "ai", "notice": None}
        except Exception:  # network, auth, bad JSON: all fall back the same way
            notice = "The AI plan could not be generated, so this plan was built from your matches instead."
            return {"weeks": template_plan(profile, matches), "source": "template", "notice": notice}
    return {"weeks": template_plan(profile, matches), "source": "template", "notice": None}
