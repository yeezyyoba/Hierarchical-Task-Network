// app.js: wires the page together. Every plan and every state comes from the server.
(() => {
  const $ = (id) => document.getElementById(id);
  const view = {scenarios: [], hierarchy: [], greedy: false, scenarioId: null, executing: false,
                mode: 'watch'};
  const player = new HTN.Playback(refresh);
  let play = null;

  function previousState(index) {
    return index <= 0 ? player.run.start_state : player.stateAt(index - 1);
  }

  function renderInventory(state, before) {
    const items = [
      ['Wood', state.wood, 'wood'], ['Rope', state.rope, 'rope'],
      ['Camp store', `${state.store_wood} wood, ${state.store_rope} rope`, null],
      ['Location', state.location, 'location'],
      ['Bridge', state.bridge_usable ? 'usable' : 'broken', 'bridge_usable'],
      ['Raft', state.raft_location || 'none', 'raft_location'],
      ['Supplies', state.supplies_collected ? 'collected' : 'not collected', 'supplies_collected'],
    ];
    $('inventory').innerHTML = '';
    for (const [label, value, key] of items) {
      const changed = before && (key ? before[key] !== state[key]
        : before.store_wood !== state.store_wood || before.store_rope !== state.store_rope);
      const div = document.createElement('div');
      div.className = 'stat' + (changed ? ' changed' : '');
      div.innerHTML = '<div class="label"></div><div class="value"></div>';
      div.querySelector('.label').textContent = label;
      div.querySelector('.value').textContent = value;
      $('inventory').appendChild(div);
    }
  }

  function renderResult() {
    const run = player.run;
    const done = player.index === player.last;
    $('result').innerHTML = '';
    if (!done) return;
    const r = run.result;
    const box = document.createElement('div');
    box.className = `box ${r.status}`;
    const title = {success: 'Plan found', failure: 'No plan (None)', limit_reached: 'Search stopped'}[r.status];
    box.innerHTML = '<strong></strong> <span class="stats"></span><div class="plan"></div>';
    box.querySelector('strong').textContent = title;
    box.querySelector('.stats').textContent =
      `${r.stats.expansions} expansions, ${r.stats.backtracks} backtracks, ${r.stats.actions_simulated} actions simulated`;
    if (r.plan) {
      box.querySelector('.plan').innerHTML = r.plan
        .map((a, i) => `<span data-step="${i}">${i + 1}. ${a}</span>`).join('&nbsp;&nbsp;');
      if (r.plan.length) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = 'Carry out the plan';
        btn.addEventListener('click', carryOutPlan);
        box.appendChild(btn);
      }
    }
    $('result').appendChild(box);
  }

  function refresh() {
    const run = player.run;
    if (!run || view.mode !== 'watch') return;
    const i = player.index;
    const state = player.stateAt();
    HTN.mapView.draw(state);
    if (i < 0) HTN.mapView.setTag('Start state', 'none');
    else if (i < player.last) HTN.mapView.setTag('Planning: simulated', 'sim');
    else HTN.mapView.setTag(run.result.status === 'success' ? 'Plan found' : 'No plan', 'none');
    renderInventory(state, i >= 0 ? previousState(i) : null);
    HTN.eventLog.render($('event-log'), run, i, (k) => { player.pause(); player.jump(k); });
    HTN.taskTree.render($('task-tree'), view.hierarchy, run, i);
    const cap = $('caption');
    if (i < 0) {
      cap.className = 'caption';
      cap.textContent = `Start: ${HTN.eventLog.describeState(run.start_state)}. Press play.`;
    } else {
      const e = run.events[i];
      cap.className = `caption kind-${e.kind}`;
      cap.textContent = HTN.eventLog.caption(e, previousState(i), run.planner === 'greedy');
    }
    $('step-counter').textContent = `step ${i + 1} of ${run.events.length}`;
    $('btn-play').innerHTML = player.playing ? '&#10074;&#10074; Pause' : '&#9654; Play';
    renderResult();
  }

  async function carryOutPlan() {
    // Replays the final plan through the server's real action rules, one step at a time.
    const run = player.run;
    if (view.executing || !run.result.plan) return;
    view.executing = true;
    player.pause();
    let state = run.start_state;
    HTN.mapView.draw(state);
    HTN.mapView.setTag('Carrying out the plan', 'real');
    for (const [k, action] of run.result.plan.entries()) {
      await new Promise((r) => setTimeout(r, 700));
      const reply = await HTN.api.applyAction(state, action);
      if (!reply.ok) { $('caption').textContent = `${action} refused: ${reply.reason}`; break; }
      const diff = HTN.eventLog.changes(state, reply.state);
      state = reply.state;
      HTN.mapView.draw(state);
      renderInventory(state, null);
      $('caption').className = 'caption kind-action_ok';
      $('caption').textContent = `Carrying out step ${k + 1}: ${action}${diff ? ` (${diff})` : ''}`;
      const mark = $('result').querySelector(`[data-step="${k}"]`);
      if (mark) mark.classList.add('done');
    }
    if (state && run.result.goal_met) {
      $('caption').textContent = `Done: all ${run.result.plan.length} actions carried out and the mission goal holds.`;
    }
    view.executing = false;
  }

  async function loadRun() {
    player.pause();
    const run = await HTN.api.planScenario(view.scenarioId, view.greedy);
    view.hierarchy = await HTN.api.getHierarchy(run.mission);
    $('mission-label').textContent = `Mission: ${run.mission}`;
    player.load(run);
    play.start(run.start_state, run.mission);
    if (view.mode === 'play') showPlayStart();
  }

  function showPlayStart() {
    play.setGoal(false);
    play.setCaption('Your turn: use the buttons (or keys 1 to 8). Green buttons are allowed right now.', 'expand');
    play.render(null);
  }

  // Watch mode replays the planner; Play mode lets you move the character yourself.
  function setMode(mode) {
    view.mode = mode;
    const playing = mode === 'play';
    player.pause();
    $('mode-watch').classList.toggle('active', !playing);
    $('mode-play').classList.toggle('active', playing);
    $('watch-controls').hidden = playing;
    $('result').hidden = playing;
    $('play-controls').hidden = !playing;
    document.querySelector('.tree-panel').hidden = playing;
    $('event-log').hidden = playing;
    $('play-log').hidden = !playing;
    $('log-title').textContent = playing ? 'Your moves and the planner' : 'Live event log';
    $('log-hint').textContent = playing
      ? 'Every move is checked against the real action rules.'
      : 'Click a line to jump to that moment.';
    document.querySelector('.segmented').hidden = playing;
    if (playing) showPlayStart();
    else refresh();
  }

  async function watchRunFromPlay(run) {
    view.hierarchy = await HTN.api.getHierarchy(run.mission);
    player.load(run);
    setMode('watch');
    $('mission-label').textContent = `Mission: ${run.mission} (planning from your Play position)`;
  }

  function setPlanner(greedy) {
    view.greedy = greedy;
    $('planner-htn').classList.toggle('active', !greedy);
    $('planner-greedy').classList.toggle('active', greedy);
    loadRun();
  }

  async function start() {
    HTN.mapView.mount($('map'));
    play = new HTN.PlayMode(
      {buttons: $('action-buttons'), log: $('play-log'), goal: $('goal'), caption: $('caption')},
      {
        drawState: (state, before) => {
          HTN.mapView.draw(state);
          HTN.mapView.setTag('You are playing', 'real');
          renderInventory(state, before);
          $('btn-watch-run').disabled = !play.lastRun;
        },
        watchRun: watchRunFromPlay,
      });
    $('mode-watch').addEventListener('click', () => setMode('watch'));
    $('mode-play').addEventListener('click', () => setMode('play'));
    $('btn-undo').addEventListener('click', () => play.undo());
    $('btn-reset').addEventListener('click', () => play.reset());
    $('btn-ask').addEventListener('click', () => play.askPlanner());
    $('btn-finish').addEventListener('click', () => play.letPlannerFinish());
    $('btn-watch-run').addEventListener('click', () => play.watchLastRun());
    view.scenarios = await HTN.api.listScenarios();
    const groups = {public: 'Public scenarios', extra: 'Extra scenarios', bridge_mission: 'Second mission'};
    const select = $('scenario-select');
    for (const [group, label] of Object.entries(groups)) {
      const og = document.createElement('optgroup');
      og.label = label;
      for (const s of view.scenarios.filter((x) => x.group === group)) {
        const opt = document.createElement('option');
        opt.value = s.id;
        opt.textContent = `${s.name}${s.expected_solvable ? '' : '  (impossible)'}`;
        og.appendChild(opt);
      }
      select.appendChild(og);
    }
    const params = new URLSearchParams(location.search);
    view.scenarioId = params.get('scenario') || 'public/02_bridge_repair';
    select.value = view.scenarioId;
    select.addEventListener('change', () => { view.scenarioId = select.value; select.blur(); loadRun(); });

    $('planner-htn').addEventListener('click', () => setPlanner(false));
    $('planner-greedy').addEventListener('click', () => setPlanner(true));
    $('btn-play').addEventListener('click', () => player.toggle());
    $('btn-forward').addEventListener('click', () => { player.pause(); player.step(1); });
    $('btn-back').addEventListener('click', () => { player.pause(); player.step(-1); });
    $('btn-restart').addEventListener('click', () => { player.pause(); player.jump(-1); });
    $('btn-end').addEventListener('click', () => { player.pause(); player.jump(player.last); });
    $('speed').addEventListener('input', (ev) => player.setSpeed(Number(ev.target.value)));
    document.addEventListener('keydown', (ev) => {
      if (ev.target.tagName === 'SELECT' || ev.target.tagName === 'INPUT') return;
      if (view.mode === 'play') {
        const button = HTN.ACTION_BUTTONS.find(([, , key]) => key === ev.key);
        const tools = {u: () => play.undo(), p: () => play.askPlanner(), f: () => play.letPlannerFinish()};
        if (button) { ev.preventDefault(); play.act(button[0]); }
        else if (tools[ev.key.toLowerCase()]) { ev.preventDefault(); tools[ev.key.toLowerCase()](); }
        return;
      }
      const keys = {' ': () => player.toggle(), ArrowRight: () => { player.pause(); player.step(1); },
        ArrowLeft: () => { player.pause(); player.step(-1); }, Home: () => player.jump(-1),
        End: () => player.jump(player.last)};
      if (keys[ev.key]) { ev.preventDefault(); keys[ev.key](); }
    });
    player.setSpeed(Number($('speed').value));
    if (params.get('planner') === 'greedy') setPlanner(true); else await loadRun();
    if (params.get('mode') === 'play') setMode('play');
  }

  start().catch((err) => { $('caption').textContent = `Could not load the viewer: ${err.message}`; });
})();
