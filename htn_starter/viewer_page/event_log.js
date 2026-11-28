// event_log.js: turns planner events into readable log lines and captions.
window.HTN = window.HTN || {};

HTN.eventLog = (() => {
  const BADGES = {
    expand: 'EXPAND', method_rejected: 'SKIP', method_chosen: 'TRY', action_ok: 'ACTION',
    action_failed: 'FAIL', backtrack: 'BACKTRACK', task_failed: 'DEAD END', cycle: 'CYCLE',
    result: 'RESULT',
  };
  const FIELDS = [['wood', 'wood'], ['rope', 'rope'], ['store_wood', 'store wood'],
                  ['store_rope', 'store rope'], ['location', 'at'], ['bridge_usable', 'bridge usable'],
                  ['raft_location', 'raft'], ['supplies_collected', 'supplies']];

  function describeState(s) {
    const raft = s.raft_location || 'none';
    return `at ${s.location}, ${s.wood} wood, ${s.rope} rope, bridge ${s.bridge_usable ? 'usable' : 'broken'}, raft ${raft}`;
  }

  function changes(before, after) {
    if (!before || !after) return '';
    const parts = [];
    for (const [key, label] of FIELDS) {
      if (before[key] !== after[key]) parts.push(`${label} ${before[key] ?? 'none'} → ${after[key] ?? 'none'}`);
    }
    return parts.join(', ');
  }

  // One line of the log: [badge, text]
  function line(event, previousState) {
    const e = event;
    switch (e.kind) {
      case 'expand': return [BADGES.expand, e.task];
      case 'method_rejected': return [BADGES.method_rejected, `${e.task}.${e.method}: ${e.detail}`];
      case 'method_chosen': {
        const subs = e.subtasks.length ? e.subtasks.join(', ') : 'nothing to do';
        return [BADGES.method_chosen, `${e.task}.${e.method} → [${subs}]`];
      }
      case 'action_ok': {
        const diff = changes(previousState, e.state);
        return [BADGES.action_ok, `${e.task} ✓${diff ? `  (${diff})` : ''}`];
      }
      case 'action_failed': return [BADGES.action_failed, `${e.task}: ${e.detail}`];
      case 'backtrack': return [BADGES.backtrack, `undo ${e.task}.${e.method}; back to: ${describeState(e.state)}`];
      case 'task_failed': return [BADGES.task_failed, `${e.task}: ${e.detail}`];
      case 'cycle': return [BADGES.cycle, `${e.task}: same task in the same state, cut off`];
      case 'result':
        if (e.detail === 'success') return [BADGES.result, `PLAN FOUND (${e.plan.length} actions)`];
        if (e.detail === 'failure') return [BADGES.result, 'NO PLAN: returning None'];
        return [BADGES.result, 'SEARCH STOPPED by a limit (not a proof of failure)'];
      default: return [e.kind.toUpperCase(), e.task];
    }
  }

  // A plain-English sentence for the caption above the map.
  function caption(event, previousState, greedy) {
    const e = event;
    switch (e.kind) {
      case 'expand': return `Breaking down ${e.task}: which method applies?`;
      case 'method_rejected': return `${e.method} does not apply: ${e.detail}.`;
      case 'method_chosen': return `Trying ${e.method} for ${e.task}. (Planning only: simulated on a copy of the world.)`;
      case 'action_ok': {
        const diff = changes(previousState, e.state);
        return `Simulated ${e.task}: it works${diff ? ` (${diff})` : ''}.`;
      }
      case 'action_failed': return `${e.task} fails: ${e.detail}. Something chosen earlier caused this.`;
      case 'backtrack':
        return greedy
          ? `Greedy stops here: it never revisits ${e.task}.${e.method}.`
          : `Backtracking: undo ${e.method}. The world is back to ${e.state.wood} wood, ${e.state.rope} rope; try the next method.`;
      case 'task_failed': return `No method of ${e.task} leads to a full plan from here.`;
      case 'cycle': return `${e.task} would repeat itself forever, so this branch is cut off.`;
      case 'result':
        if (e.detail === 'success' && e.plan.length === 0) return 'Plan found: [] (empty). The goal already holds, so there is nothing to do.';
        if (e.detail === 'success') return `Plan found: ${e.plan.length} actions. Press "Carry out the plan" to watch it.`;
        if (e.detail === 'failure') return greedy ? 'Greedy failed: its first choices led to a dead end.' : 'No plan exists: every method combination was tried.';
        return 'The search hit its safety limit. That is not proof that no plan exists.';
      default: return '';
    }
  }

  function render(listEl, run, upTo, onPick) {
    listEl.innerHTML = '';
    const greedy = run.planner === 'greedy';
    let prev = run.start_state;
    run.events.slice(0, upTo + 1).forEach((event) => {
      const [badge, text] = line(event, prev);
      const li = document.createElement('li');
      li.className = `kind-${event.kind}` + (event.kind === 'result' ? ` status-${event.detail}` : '');
      if (event.index === upTo) li.classList.add('current');
      li.style.paddingLeft = `${6 + event.depth * 10}px`;
      li.innerHTML = '<span class="badge"></span><span class="text"></span>';
      li.querySelector('.badge').textContent = badge;
      li.querySelector('.text').textContent = text;
      li.addEventListener('click', () => onPick(event.index));
      listEl.appendChild(li);
      if (event.state) prev = event.state;
    });
    // Scroll only the log box (not the whole page) so the current line is visible.
    const current = listEl.querySelector('.current');
    if (current) {
      const top = current.offsetTop - listEl.offsetTop;
      if (top < listEl.scrollTop || top + current.offsetHeight > listEl.scrollTop + listEl.clientHeight) {
        listEl.scrollTop = top - listEl.clientHeight + current.offsetHeight + 8;
      }
    }
    return greedy;
  }

  return {line, caption, render, describeState, changes};
})();
