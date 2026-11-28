// api.js: talks to the Python server (htn_starter/viewer.py). No planning happens here.
window.HTN = window.HTN || {};

HTN.api = {
  async getJSON(path) {
    const resp = await fetch(path);
    if (!resp.ok) throw new Error(`${path}: ${resp.status}`);
    return resp.json();
  },

  async postJSON(path, body) {
    const resp = await fetch(path, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || `${path}: ${resp.status}`);
    return data;
  },

  listScenarios() { return this.getJSON('/api/scenarios'); },
  getHierarchy(mission) { return this.getJSON(`/api/hierarchy?mission=${encodeURIComponent(mission)}`); },
  planScenario(scenarioId, greedy) { return this.postJSON('/api/plan', {scenario_id: scenarioId, greedy}); },
  planFromState(state, mission, greedy) { return this.postJSON('/api/plan', {state, mission, greedy}); },
  applyAction(state, action, mission = 'retrieve_supplies') {
    return this.postJSON('/api/act', {state, action, mission});
  },
  possibleActions(state) { return this.postJSON('/api/possible_actions', {state}); },
};
