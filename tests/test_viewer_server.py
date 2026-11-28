"""End-to-end tests of the viewer server over real HTTP on a free port."""
import json
import re
import threading
import unittest
import urllib.error
import urllib.request

from htn_starter.viewer import make_server


class ViewerServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def post(self, path, data):
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_page_and_catalog(self):
        status, page = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("HTN planner viewer", page)
        status, body = self.get("/api/scenarios")
        self.assertEqual(len(json.loads(body)), 23)
        status, body = self.get("/api/actions")
        self.assertIn("build_raft", json.loads(body))

    def test_plan_a_catalog_scenario(self):
        status, run = self.post("/api/plan", {"scenario_id": "public/02_bridge_repair"})
        self.assertEqual(status, 200)
        self.assertEqual(run["result"]["status"], "success")
        kinds = [e["kind"] for e in run["events"]]
        self.assertIn("backtrack", kinds)

    def test_plan_greedy_and_from_a_sent_state(self):
        _, greedy = self.post("/api/plan", {"scenario_id": "public/02_bridge_repair",
                                            "greedy": True})
        self.assertEqual(greedy["result"]["status"], "failure")
        _, run = self.post("/api/plan", {"state": {"location": "island", "rope": 1,
                                                   "bridge_usable": True}})
        self.assertEqual(run["result"]["plan"],
                         ["collect_supplies", "cross_bridge", "move_to_camp"])

    def test_act_applies_or_refuses_with_the_real_rules(self):
        _, ok = self.post("/api/act", {"state": {"wood": 2}, "action": "move_to_riverbank"})
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["state"]["location"], "riverbank")
        _, refused = self.post("/api/act", {"state": {"location": "riverbank", "wood": 1},
                                            "action": "build_raft"})
        self.assertFalse(refused["ok"])
        self.assertIn("rope", refused["reason"])

    def test_bad_requests_get_400_or_404(self):
        self.assertEqual(self.post("/api/plan", {"scenario_id": "../secret"})[0], 400)
        self.assertEqual(self.post("/api/act", {"state": {}, "action": "fly"})[0], 400)
        self.assertEqual(self.post("/api/act", {"state": {"gold": 1}, "action": "move_to_camp"})[0],
                         400)
        self.assertEqual(self.post("/api/nothing", {})[0], 404)
        with self.assertRaises(urllib.error.HTTPError):
            self.get("/../pyproject.toml")

    def test_hierarchy_for_each_mission(self):
        status, body = self.get("/api/hierarchy?mission=retrieve_supplies")
        tasks = [t["task"] for t in json.loads(body)]
        self.assertEqual(tasks[0], "retrieve_supplies")
        self.assertIn("reach_island", tasks)
        _, body = self.get("/api/hierarchy?mission=repair_bridge_and_return")
        self.assertIn("ensure_bridge_usable", [t["task"] for t in json.loads(body)])
        with self.assertRaises(urllib.error.HTTPError):
            self.get("/api/hierarchy?mission=nope")

    def test_only_named_page_files_are_served(self):
        for bad in ("/viewer.py", "/../viewer.py", "/missing.js", "/Index.CSS", "/a/b.js"):
            with self.subTest(path=bad), self.assertRaises(urllib.error.HTTPError):
                self.get(bad)

    def test_page_loads_with_a_query_string(self):
        status, page = self.get("/?scenario=public/02_bridge_repair&planner=greedy")
        self.assertEqual(status, 200)
        self.assertIn("HTN planner viewer", page)

    def test_every_file_the_page_loads_is_served(self):
        _, page = self.get("/")
        files = re.findall(r'(?:src|href)="/([a-z_]+\.(?:js|css))"', page)
        self.assertEqual(len(files), 8)  # style.css + 7 scripts
        for name in files:
            with self.subTest(file=name):
                status, body = self.get("/" + name)
                self.assertEqual(status, 200)
                self.assertGreater(len(body), 100)

    def test_page_scripts_only_call_endpoints_that_exist(self):
        _, api = self.get("/api.js")
        paths = re.findall(r"'(/api/[a-z_]+)", api)
        self.assertGreaterEqual(len(paths), 4)
        for path in paths:
            with self.subTest(endpoint=path):
                self.assertIn(path, ("/api/scenarios", "/api/hierarchy", "/api/plan",
                                     "/api/act", "/api/actions", "/api/possible_actions"))

    def test_act_reports_whether_the_goal_is_met(self):
        near = {"location": "riverbank", "rope": 1, "supplies_collected": True}
        _, done = self.post("/api/act", {"state": near, "action": "move_to_camp"})
        self.assertTrue(done["goal_met"])
        _, bridge = self.post("/api/act", {"state": near, "action": "move_to_camp",
                                           "mission": "repair_bridge_and_return"})
        self.assertFalse(bridge["goal_met"])

    def test_possible_actions_follow_the_real_preconditions(self):
        _, rows = self.post("/api/possible_actions", {"state": {"wood": 2, "rope": 1}})
        allowed = {r["action"] for r in rows if r["ok"]}
        self.assertEqual(allowed, {"move_to_riverbank"})
        build = next(r for r in rows if r["action"] == "build_raft")
        self.assertIn("riverbank", build["reason"])
        _, rows = self.post("/api/possible_actions",
                            {"state": {"location": "riverbank", "wood": 2, "rope": 1}})
        allowed = {r["action"] for r in rows if r["ok"]}
        self.assertEqual(allowed, {"move_to_camp", "build_raft", "repair_bridge"})
