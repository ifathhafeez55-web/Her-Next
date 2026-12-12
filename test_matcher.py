import json

import pytest

import matcher
from matcher import Profile

VALID_TYPES = set(matcher.TYPES)
VALID_GOALS = set(matcher.GOALS)
VALID_STAGES = set(matcher.STAGES)
VALID_FIELDS = set(matcher.FIELDS) - {"undecided"} | {"any"}


def names(matches):
    return [m.opportunity["name"] for m in matches]


def test_dataset_is_well_formed():
    ids = set()
    for opp in matcher.load_opportunities():
        assert opp["id"] not in ids, "duplicate id"
        ids.add(opp["id"])
        assert opp["type"] in VALID_TYPES
        assert set(opp["goals"]) <= VALID_GOALS and opp["goals"]
        assert set(opp["stages"]) <= VALID_STAGES and opp["stages"]
        assert set(opp["fields"]) <= VALID_FIELDS and opp["fields"]
        assert opp["region"] in {"india", "global"}
        assert opp["url"].startswith("https://")
        assert opp["summary"] and opp["eligibility_note"]


def test_undergrad_cs_india_funding_finds_scholarships():
    p = Profile("undergrad", "cs", "india", ("funding",))
    found = names(matcher.match(p))
    assert "AICTE Pragati Scholarship for Girls" in found
    assert "Outreachy" in found


def test_school_student_never_sees_postgraduate_schemes():
    p = Profile("school", "science", "india", ())
    found = names(matcher.match(p))
    assert "Vigyan Jyoti" in found
    assert "WISE-KIRAN schemes" not in found


def test_india_only_schemes_hidden_outside_india():
    p = Profile("undergrad", "cs", "other", ("funding",))
    assert "AICTE Pragati Scholarship for Girls" not in names(matcher.match(p))


def test_field_filter_excludes_unrelated_fields():
    p = Profile("undergrad", "science", "other", ())
    assert "Outreachy" not in names(matcher.match(p))  # cs only


def test_no_goals_means_show_everything_that_fits():
    assert matcher.match(Profile("undergrad", "cs", "india", ()))


def test_results_are_sorted_best_first_and_explained():
    matches = matcher.match(Profile("undergrad", "cs", "india", ("funding", "mentorship")))
    scores = [m.score for m in matches]
    assert scores == sorted(scores, reverse=True)
    assert all(m.reasons for m in matches)


def test_profiles_change_the_results():
    a = names(matcher.match(Profile("school", "cs", "other", ())))
    b = names(matcher.match(Profile("postgrad", "science", "india", ())))
    assert a != b


class FakeArgs(dict):
    def getlist(self, key):
        v = self.get(key, [])
        return v if isinstance(v, list) else [v]


def test_parse_profile_accepts_valid_and_drops_unknown_goals():
    p = matcher.parse_profile(FakeArgs(stage="undergrad", field="cs", region="india", goals=["funding", "bogus", "funding"]))
    assert p.goals == ("funding",)


@pytest.mark.parametrize("bad", [
    {"field": "cs", "region": "india"},
    {"stage": "nope", "field": "cs", "region": "india"},
    {"stage": "undergrad", "field": "cs", "region": "mars"},
])
def test_parse_profile_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        matcher.parse_profile(FakeArgs(bad))
