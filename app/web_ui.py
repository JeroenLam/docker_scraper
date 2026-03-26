"""
Web UI for the Scraper Orchestrator.
Provides a Flask-based interface to manage and configure scrapers.
"""

from flask import Flask, render_template, request, jsonify
from orchestrator import ScraperOrchestrator
from typing import Dict, Any
import json


app = Flask(__name__)
orchestrator = ScraperOrchestrator()


@app.before_request
def discover_scrapers():
    """Discover scrapers before each request."""
    orchestrator.discover_scrapers()


@app.route("/")
def index():
    """Render the main dashboard."""
    return render_template("index.html")


@app.route("/api/scrapers", methods=["GET"])
def get_scrapers():
    """Get list of all discovered scrapers."""
    scrapers = orchestrator.list_scrapers()
    return jsonify(scrapers)


@app.route("/api/scrapers/<scraper_name>", methods=["GET"])
def get_scraper(scraper_name: str):
    """Get information about a specific scraper."""
    info = orchestrator.get_scraper_info(scraper_name)
    if info is None:
        return jsonify({"error": "Scraper not found"}), 404
    return jsonify(info)


@app.route("/api/schedules", methods=["GET"])
def get_schedules():
    """Get all scraper schedules."""
    schedules = orchestrator.list_schedules()
    return jsonify(schedules)


@app.route("/api/schedules/<scraper_name>", methods=["GET"])
def get_schedule(scraper_name: str):
    """Get schedule for a specific scraper."""
    schedule = orchestrator.get_schedule(scraper_name)
    if schedule is None:
        return jsonify({"error": "No schedule found"}), 404
    return jsonify(schedule)


@app.route("/api/schedules/<scraper_name>", methods=["POST"])
def set_schedule(scraper_name: str):
    """Set or update schedule for a scraper."""
    data = request.get_json()

    if not data or "interval_minutes" not in data:
        return jsonify({"error": "Missing interval_minutes"}), 400

    interval_minutes = data.get("interval_minutes")
    config = data.get("config", {})

    success = orchestrator.set_schedule(scraper_name, interval_minutes, config)

    if success:
        return jsonify({"success": True, "message": "Schedule updated"})
    else:
        return jsonify({"error": "Scraper not found"}), 404


@app.route("/api/schedules/<scraper_name>", methods=["DELETE"])
def delete_schedule(scraper_name: str):
    """Delete schedule for a scraper."""
    if scraper_name not in orchestrator.schedules:
        return jsonify({"error": "Schedule not found"}), 404

    del orchestrator.schedules[scraper_name]
    orchestrator._save_config()

    return jsonify({"success": True, "message": "Schedule deleted"})


@app.route("/api/scrapers/<scraper_name>/run", methods=["POST"])
def run_scraper(scraper_name: str):
    """Run a scraper immediately."""
    data = request.get_json() or {}
    config = data.get("config", {})

    result = orchestrator.run_scraper(scraper_name, config)
    return jsonify(result)


@app.route("/api/scrapers/<scraper_name>/output", methods=["GET"])
def get_scraper_output(scraper_name: str):
    """Get the last output file for a scraper."""
    from pathlib import Path
    import json

    output_dir = Path("/app/output")
    if not output_dir.exists():
        return jsonify({"error": "No output directory"}), 404

    # Find the most recent output file for this scraper
    output_files = sorted(
        output_dir.glob(f"{scraper_name}*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )

    if not output_files:
        return jsonify({"error": "No output files found"}), 404

    try:
        with open(output_files[0], "r") as f:
            data = json.load(f)
        return jsonify(
            {"success": True, "filename": output_files[0].name, "data": data}
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/refresh", methods=["POST"])
def refresh_scrapers():
    """Refresh the list of discovered scrapers."""
    scrapers = orchestrator.discover_scrapers()
    return jsonify(
        {
            "success": True,
            "message": f"Discovered {len(scrapers)} scrapers",
            "scrapers": list(scrapers.keys()),
        }
    )


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    # Start the scheduler in the background
    orchestrator.discover_scrapers()
    orchestrator.start_scheduler()

    # Run the Flask app
    app.run(host="0.0.0.0", port=5000, debug=False)
