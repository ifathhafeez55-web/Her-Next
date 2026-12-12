"""HerPath: a small Flask app that matches women and girls to scholarships,
mentors, courses and programs, then turns the matches into a four-week plan."""
from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for

import matcher
import planner

app = Flask(__name__)


@app.get("/style.css")
def stylesheet():
    """Serve the stylesheet locally; Vercel serves the same file from public/."""
    return send_from_directory("public", "style.css")


@app.get("/")
def index():
    return render_template(
        "index.html",
        stages=matcher.STAGES,
        fields=matcher.FIELDS,
        regions=matcher.REGIONS,
        goals=matcher.GOALS,
        error=request.args.get("error"),
    )


@app.get("/results")
def results():
    try:
        profile = matcher.parse_profile(request.args)
    except ValueError as err:
        return redirect(url_for("index", error=str(err)))

    matches = matcher.match(profile)
    use_ai = request.args.get("ai") == "1" and planner.ai_available()
    return render_template(
        "results.html",
        profile=profile,
        matches=matches,
        plan=planner.build_plan(profile, matches, use_ai),
        query=profile.query(),
        ai_ready=planner.ai_available(),
        stages=matcher.STAGES,
        fields=matcher.FIELDS,
        regions=matcher.REGIONS,
        goals=matcher.GOALS,
        types=matcher.TYPES,
    )


@app.get("/api/matches")
def api_matches():
    """The same matches as JSON, handy for testing and future integrations."""
    try:
        profile = matcher.parse_profile(request.args)
    except ValueError as err:
        return jsonify(error=str(err)), 400
    return jsonify([m.to_dict() for m in matcher.match(profile)])


if __name__ == "__main__":
    app.run(debug=True)  # debug mode is for local demos only
