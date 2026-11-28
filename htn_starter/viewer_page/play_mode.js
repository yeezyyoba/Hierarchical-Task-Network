// play_mode.js: you control the character. Every move is checked by the
// server against the real action rules; the planner can take over at any time.
window.HTN = window.HTN || {};

HTN.ACTION_BUTTONS = [
  ['move_to_riverbank', 'Walk to riverbank', '1'],
  ['move_to_camp', 'Walk to camp', '2'],
  ['gather_materials', 'Gather from store', '3'],
  ['build_raft', 'Build raft', '4'],
  ['repair_bridge', 'Repair bridge', '5'],
  ['cross_bridge', 'Cross by bridge', '6'],
  ['cross_raft', 'Cross by raft', '7'],
  ['collect_supplies', 'Collect supplies', '8'],
];

HTN.PlayMode = class {
  constructor(els, hooks) {
    this.els = els;            // {buttons, log, goal, caption}
    this.hooks = hooks;        // {drawState(state, before), watchRun(run)}
    this.history = [];
    this.entries = [];
    this.mission = 'retrieve_supplies';
    this.busy = false;
    this.lastRun = null;
    this.buildButtons();
  }

  get state() { return this.history[this.history.length - 1]; }

  buildButtons() {
    this.els.buttons.innerHTML = '';
    for (const [action, label, key] of HTN.ACTION_BUTTONS) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'action-btn';
      btn.dataset.action = action;
      btn.innerHTML = '<span class="key"></span><span class="label"></span><span class="why"></span>';
      btn.querySelector('.key').textContent = key;
      btn.querySelector('.label').textContent = label;
      btn.addEventListener('click', () => this.act(action));
      this.els.buttons.appendChild(btn);
    }
  }

  start(startState, mission) {
    this.mission = mission;
    this.history = [startState];
    this.entries = [];
    this.lastRun = null;
    this.log('start', 'START', HTN.eventLog.describeState(startState));
    this.render(null);
  }

  log(kind, badge, text) {
    this.entries.push({kind, badge, text});
  }

  async refreshButtons() {
    const rows = await HTN.api.possibleActions(this.state);
    for (const row of rows) {
      const btn = this.els.buttons.querySelector(`[data-action="${row.action}"]`);
      if (!btn) continue;
      btn.classList.toggle('allowed', row.ok);
      btn.classList.toggle('blocked', !row.ok);
      btn.querySelector('.why').textContent = row.ok ? '' : row.reason;
      btn.title = row.ok ? 'Allowed now' : `Not allowed now: ${row.reason}`;
    }
  }

  render(before) {
    this.hooks.drawState(this.state, before);
    const list = this.els.log;
    list.innerHTML = '';
    for (const entry of this.entries) {
      const li = document.createElement('li');
      li.className = `play-${entry.kind}`;
      li.innerHTML = '<span class="badge"></span><span class="text"></span>';
      li.querySelector('.badge').textContent = entry.badge;
      li.querySelector('.text').textContent = entry.text;
      list.appendChild(li);
    }
    list.scrollTop = list.scrollHeight;
    this.refreshButtons().catch(() => {});
  }

  setCaption(text, kind) {
    this.els.caption.className = `caption kind-${kind}`;
    this.els.caption.textContent = text;
  }

  setGoal(met) {
    this.els.goal.textContent = met ? 'Mission goal: met' : 'Mission goal: not met yet';
    this.els.goal.className = `goal ${met ? 'met' : ''}`;
  }

  // One move by the player (who = 'YOU') or by the planner (who = 'PLANNER').
  async act(action, who = 'YOU') {
    if (this.busy && who === 'YOU') return false;
    const before = this.state;
    const reply = await HTN.api.applyAction(before, action, this.mission);
    if (!reply.ok) {
      this.log('refused', 'REFUSED', `${action}: ${reply.reason}`);
      this.setCaption(`${action} is not allowed: ${reply.reason}.`, 'action_failed');
      this.render(null);
      return false;
    }
    this.history.push(reply.state);
    const diff = HTN.eventLog.changes(before, reply.state);
    this.log(who === 'YOU' ? 'you' : 'planner_does', who, `${action} ✓${diff ? `  (${diff})` : ''}`);
    this.setCaption(`${who === 'YOU' ? 'You' : 'The planner'}: ${action}${diff ? ` (${diff})` : ''}.`, 'action_ok');
    this.setGoal(reply.goal_met);
    if (reply.goal_met) this.log('goal', 'GOAL', 'Mission goal reached.');
    this.render(before);
    return true;
  }

  undo() {
    if (this.busy || this.history.length < 2) return;
    const before = this.state;
    this.history.pop();
    this.log('undo', 'UNDO', `back to: ${HTN.eventLog.describeState(this.state)}`);
    this.setCaption('Undid your last move.', 'expand');
    this.render(before);
  }

  reset() {
    if (this.busy) return;
    this.start(this.history[0], this.mission);
    this.setCaption('Back to the start. Make a move, or ask the planner.', 'expand');
  }

  // Ask the real planner for a plan from the current state.
  async askPlanner() {
    const run = await HTN.api.planFromState(this.state, this.mission, false);
    this.lastRun = run;
    const r = run.result;
    if (r.status === 'success' && r.plan.length === 0) {
      this.log('planner_plan', 'PLANNER', 'Nothing left to do: the goal already holds.');
      this.setCaption('The planner says: nothing to do, the goal already holds.', 'result');
    } else if (r.status === 'success') {
      this.log('planner_plan', 'PLANNER', `plan from here (${r.plan.length} actions): ${r.plan.join(', ')}`);
      this.setCaption(`The planner found ${r.plan.length} actions from here, with ${r.stats.backtracks} backtracks.`, 'method_chosen');
    } else if (r.status === 'failure') {
      this.log('planner_none', 'PLANNER', 'No plan from here (None). An earlier move made the mission impossible.');
      this.setCaption('The planner says None: from this state the mission can no longer be done.', 'action_failed');
    } else {
      this.log('planner_none', 'PLANNER', `search stopped: ${r.reason}`);
      this.setCaption('The planner hit its search limit.', 'action_failed');
    }
    this.render(null);
    return run;
  }

  // Let the planner plan from here and carry the plan out step by step.
  async letPlannerFinish() {
    if (this.busy) return;
    this.busy = true;
    try {
      const run = await this.askPlanner();
      if (run.result.status !== 'success') return;
      for (const action of run.result.plan) {
        await new Promise((r) => setTimeout(r, 650));
        if (!(await this.act(action, 'PLANNER'))) break;
      }
    } finally {
      this.busy = false;
    }
  }

  watchLastRun() {
    if (this.lastRun) this.hooks.watchRun(this.lastRun);
  }
};
