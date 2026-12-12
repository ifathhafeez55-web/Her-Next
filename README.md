# HerPath

**Scholarships, mentors, free courses and programs, matched to where you are right now.**

Built for InnovateHER, **Education & Opportunity** track.

Opportunities for women and girls in STEM exist, but they are scattered across dozens of sites, each with different rules about who can apply. HerPath asks four questions (stage, field, location, what you need), lists the opportunities that fit, explains why each one matched, and turns them into a four-week action plan.

## Features

- **Matching you can explain.** Every result shows why it was chosen. No black box.
- **Hard filters keep results usable.** You never see a postgraduate fellowship as a school student, or an India-only scheme if you are elsewhere.
- **A four-week plan** built from your top matches. It works with no AI. If you add an Anthropic API key, a "Personalise with AI" button asks Claude to rewrite the plan, using only the matched opportunities.
- **Shareable results.** Your answers live in the URL, so you can send a results page to a friend.
- **Honest by design.** Every card says what to check before applying and links to the official site. The app does not store anything about you.

## Quick start

You need Python 3.10 or newer.

```bash
git clone <your-repo-url>
cd herpath

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

### Run the tests

```bash
pytest
```

### Optional: turn on the AI plan

```bash
export ANTHROPIC_API_KEY="your-key"     # Windows PowerShell: $env:ANTHROPIC_API_KEY="your-key"
export ANTHROPIC_MODEL="claude-sonnet-5-5"   # optional; change if your account uses another model
python app.py
```

A "Personalise with AI" link then appears under the plan. If the call fails for any reason, the page falls back to the built-in plan.

## How it works

```
Browser form  ->  /results?stage=...&field=...&region=...&goals=...
                    |
                    v
              matcher.parse_profile()    validates answers
              matcher.match()            filters, scores, explains
              planner.build_plan()       4-week plan (template, or Claude if enabled)
                    |
                    v
              templates/results.html
```

Scoring in `matcher.py`:

1. **Filter out** anything that does not fit the student's stage, region or field.
2. **Score** the rest: 3 points per matching goal, +1 for a stage-specific programme, +1 for a field-specific one, +1 for India-specific schemes.
3. **Sort** by score and show the reasons.

## Project structure

```
herpath/
  app.py                  Flask routes: /, /results, /api/matches
  matcher.py              Profile validation and the matching rules
  planner.py              Four-week plan (template and optional Claude)
  data/
    opportunities.json    Curated list of 17 opportunities
  templates/              base.html, index.html, results.html
  static/style.css        All styling
  tests/                  pytest: matching rules, dataset checks, routes
  requirements.txt
  pytest.ini
```

## Adding or editing opportunities

Open `data/opportunities.json` and copy an existing entry. Allowed values:

- `type`: scholarship, mentorship, course, program, community
- `stages`: school, undergrad, postgrad, early_career
- `fields`: cs, engineering, science, math, or `any`
- `region`: `india` (only shown to students in India) or `global`
- `goals`: funding, mentorship, skills, career, community

`pytest` checks that every entry is valid.

## Data accuracy

The 17 entries were written from the programmes' public descriptions and are **summaries, not official statements**. Eligibility, deadlines and regions change. Each entry is marked `"verified": false` until someone has checked it against the official page. The app tells users to confirm on the official site before applying.

## Built with, and acknowledgements

- [Flask](https://flask.palletsprojects.com/) for the web app
- [pytest](https://pytest.org/) for tests
- [Anthropic Claude API](https://docs.anthropic.com/) (optional) for the personalised plan
- No JavaScript libraries, fonts or images are loaded from external sites
- **AI assistance:** Claude (Anthropic) was used to help design the project and write the code, tests and documentation. The team reviewed and tested the result.
- Opportunity information comes from the public websites of the organisations listed in `data/opportunities.json`. All programme names belong to their owners, and HerPath is not affiliated with any of them.

## Limitations and next steps

- Small, hand-curated dataset. A real version needs a way to keep entries current (see the roadmap in the Devpost write-up).
- No accounts, saved plans or deadline reminders yet.
- English only.
