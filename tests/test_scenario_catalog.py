import unittest

from htn_starter.scenario_catalog import catalog_as_data, find_scenario, list_all_scenarios


class ScenarioCatalogTests(unittest.TestCase):
    def test_catalog_lists_all_23_scenarios(self):
        groups = [e.group for e in list_all_scenarios()]
        self.assertEqual((groups.count("public"), groups.count("extra"),
                          groups.count("bridge_mission")), (7, 12, 4))

    def test_find_by_id_returns_scenario_and_mission(self):
        case, mission = find_scenario("public/02_bridge_repair")
        self.assertEqual(case.name, "02_bridge_repair")
        self.assertEqual(mission.name, "retrieve_supplies")
        _, bridge = find_scenario("bridge_mission/b2_wood_in_store")
        self.assertEqual(bridge.name, "repair_bridge_and_return")

    def test_unknown_or_path_like_ids_are_rejected(self):
        for bad in ("public/99_missing", "../pyproject", "public/../../etc/passwd", ""):
            with self.subTest(scenario_id=bad), self.assertRaises(KeyError):
                find_scenario(bad)

    def test_catalog_data_is_plain(self):
        rows = catalog_as_data()
        self.assertEqual(len(rows), 23)
        self.assertEqual(rows[0]["id"], "public/01_working_bridge")
        self.assertEqual(set(rows[0]), {"id", "group", "name", "mission", "expected_solvable"})
