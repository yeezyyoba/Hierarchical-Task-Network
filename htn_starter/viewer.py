"""Local web viewer for the planner: python3 -m htn_starter.viewer

Starts a small server on this computer only (127.0.0.1) using Python's
standard library, and opens the viewer page in the browser. The page draws
what the real planner reports; it has no planning logic of its own.

Endpoints:
    GET  /                 the viewer page
    GET  /<name>.css|.js   the page's style and script files (names checked)
    GET  /api/scenarios    every scenario with its id and mission
    GET  /api/actions      the primitive actions the player can try
    GET  /api/hierarchy?mission=NAME   the task tree for a mission
    POST /api/plan         run the planner and return every event
    POST /api/act          apply one action to a state (Play mode)
    POST /api/possible_actions   which actions the rules allow in a state
"""
import argparse
import json
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .actions import ACTIONS, ActionError, apply_action
from .event_recorder import record_planning_run, state_from_dict, state_to_dict
from .domain import task_hierarchy
from .missions import MISSIONS
from .scenario_catalog import catalog_as_data, find_scenario

PAGE_DIR = Path(__file__).resolve().parent / "viewer_page"
PAGE_FILE = re.compile(r"^/([a-z_]+)\.(css|js)$")
CONTENT_TYPES = {"css": "text/css; charset=utf-8", "js": "text/javascript; charset=utf-8"}
MAX_BODY_BYTES = 64 * 1024


class ViewerRequestHandler(BaseHTTPRequestHandler):
    server_version = "HTNViewer/1.0"

    def log_message(self, format, *args):  # keep the terminal quiet
        pass

    def send_json(self, status: int, data) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_page(self, name: str, content_type: str) -> None:
        body = (PAGE_DIR / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            raise ValueError("request too large")
        data = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("request body must be a JSON object")
        return data

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        if path in ("/", "/index.html"):
            self.send_page("index.html", "text/html; charset=utf-8")
        elif PAGE_FILE.match(path) and (PAGE_DIR / path[1:]).is_file():
            ext = PAGE_FILE.match(path).group(2)
            self.send_page(path[1:], CONTENT_TYPES[ext])
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        elif path == "/api/scenarios":
            self.send_json(200, catalog_as_data())
        elif path == "/api/actions":
            self.send_json(200, sorted(ACTIONS))
        elif path == "/api/hierarchy":
            name = parse_qs(url.query).get("mission", ["retrieve_supplies"])[0]
            if name not in MISSIONS:
                self.send_json(400, {"error": f"unknown mission: {name!r}"})
            else:
                self.send_json(200, task_hierarchy(MISSIONS[name].task))
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        try:
            data = self.read_json_body()
            path = urlparse(self.path).path
            if path == "/api/plan":
                self.send_json(200, handle_plan_request(data))
            elif path == "/api/act":
                self.send_json(200, handle_act_request(data))
            elif path == "/api/possible_actions":
                self.send_json(200, handle_possible_actions_request(data))
            else:
                self.send_json(404, {"error": "not found"})
        except (ValueError, KeyError, TypeError) as exc:
            self.send_json(400, {"error": str(exc)})


def handle_plan_request(data: dict) -> dict:
    """Plan from a catalog scenario, or from a state sent by the page."""
    greedy = bool(data.get("greedy", False))
    if "scenario_id" in data:
        scenario, mission = find_scenario(str(data["scenario_id"]))
        state = scenario.state
    else:
        state = state_from_dict(data.get("state", {}))
        mission = MISSIONS[str(data.get("mission", "retrieve_supplies"))]
    return record_planning_run(state, mission, greedy=greedy)


def handle_act_request(data: dict) -> dict:
    """Try one primitive action; report the new state or why it was refused.

    goal_met says whether the mission's goal holds afterwards.
    """
    state = state_from_dict(data.get("state", {}))
    mission = MISSIONS[str(data.get("mission", "retrieve_supplies"))]
    action = str(data.get("action", ""))
    if action not in ACTIONS:
        raise ValueError(f"unknown action: {action!r}")
    try:
        after = apply_action(state, action)
    except ActionError as exc:
        return {"ok": False, "action": action, "reason": str(exc).split(": ", 1)[-1],
                "state": state_to_dict(state), "goal_met": mission.goal(state)}
    return {"ok": True, "action": action, "state": state_to_dict(after),
            "goal_met": mission.goal(after)}


def handle_possible_actions_request(data: dict) -> list[dict]:
    """For each action, whether the real preconditions allow it, and if not, why."""
    state = state_from_dict(data.get("state", {}))
    rows = []
    for action in ACTIONS:
        try:
            apply_action(state, action)
            rows.append({"action": action, "ok": True, "reason": ""})
        except ActionError as exc:
            rows.append({"action": action, "ok": False, "reason": str(exc).split(": ", 1)[-1]})
    return rows


def make_server(port: int = 8765) -> ThreadingHTTPServer:
    """A server bound to this computer only; port 0 picks a free port."""
    return ThreadingHTTPServer(("127.0.0.1", port), ViewerRequestHandler)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    args = parser.parse_args()
    server = make_server(args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"HTN viewer running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nViewer stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
