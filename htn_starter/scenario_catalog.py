"""Every scenario the viewer can show, with a stable id and the mission to plan.

Ids look like 'public/02_bridge_repair', 'extra/x07_start_at_riverbank_trap'
or 'bridge_mission/b2_wood_in_store'. Only ids from this list can be loaded,
so a request can never read an arbitrary file.
"""
from dataclasses import dataclass
from pathlib import Path

from .missions import BRIDGE, SUPPLIES, Mission
from .scenarios import Scenario, load_scenario

SCENARIO_ROOT = Path(__file__).resolve().parent.parent / "scenarios"

GROUPS: dict[str, tuple[Path, Mission]] = {
    "public": (SCENARIO_ROOT, SUPPLIES),
    "extra": (SCENARIO_ROOT / "extra", SUPPLIES),
    "bridge_mission": (SCENARIO_ROOT / "bridge_mission", BRIDGE),
}


@dataclass(frozen=True)
class CatalogEntry:
    id: str
    group: str
    path: Path
    mission: Mission


def list_all_scenarios() -> list[CatalogEntry]:
    entries = []
    for group, (folder, mission) in GROUPS.items():
        for path in sorted(folder.glob("*.json")):
            entries.append(CatalogEntry(f"{group}/{path.stem}", group, path, mission))
    return entries


def find_scenario(scenario_id: str) -> tuple[Scenario, Mission]:
    """Load a scenario by its catalog id; unknown ids raise KeyError."""
    for entry in list_all_scenarios():
        if entry.id == scenario_id:
            return load_scenario(entry.path), entry.mission
    raise KeyError(f"unknown scenario id: {scenario_id!r}")


def catalog_as_data() -> list[dict]:
    rows = []
    for entry in list_all_scenarios():
        scenario = load_scenario(entry.path)
        rows.append({"id": entry.id, "group": entry.group, "name": scenario.name,
                     "mission": entry.mission.name,
                     "expected_solvable": scenario.expected_solvable})
    return rows
