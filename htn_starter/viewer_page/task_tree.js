// task_tree.js: shows every compound task and its methods, coloured by what
// the planner has done with them so far.
window.HTN = window.HTN || {};

HTN.taskTree = (() => {
  // Work out each method's status from the events seen so far.
  function statuses(run, upTo) {
    const tasks = {};
    const method = (t, m) => {
      tasks[t] = tasks[t] || {status: 'idle', methods: {}};
      tasks[t].methods[m] = tasks[t].methods[m] || {status: 'idle', why: ''};
      return tasks[t].methods[m];
    };
    for (const e of run.events.slice(0, upTo + 1)) {
      if (e.kind === 'expand') {
        // A fresh expansion starts the task's methods again from scratch.
        tasks[e.task] = {status: 'active', methods: {}};
      } else if (e.kind === 'method_rejected') {
        Object.assign(method(e.task, e.method), {status: 'rejected', why: e.detail});
      } else if (e.kind === 'method_chosen') {
        Object.assign(method(e.task, e.method), {status: 'trying', why: ''});
      } else if (e.kind === 'backtrack') {
        Object.assign(method(e.task, e.method), {status: 'failed', why: 'failed later'});
      } else if (e.kind === 'task_failed' && tasks[e.task]) {
        tasks[e.task].status = 'failed';
      } else if (e.kind === 'result' && e.detail === 'success') {
        for (const t of Object.values(tasks)) {
          for (const m of Object.values(t.methods)) if (m.status === 'trying') m.status = 'used';
        }
      }
    }
    return tasks;
  }

  function render(el, hierarchy, run, upTo) {
    const now = run && upTo >= 0 ? run.events[upTo] : null;
    const seen = run ? statuses(run, upTo) : {};
    el.innerHTML = '';
    for (const node of hierarchy) {
      const info = seen[node.task] || {status: 'idle', methods: {}};
      const box = document.createElement('div');
      box.className = `task ${info.status}`;
      const name = document.createElement('div');
      name.className = 'task-name';
      name.textContent = node.task;
      box.appendChild(name);
      node.methods.forEach((m, i) => {
        const st = info.methods[m.name] || {status: 'idle', why: ''};
        const row = document.createElement('div');
        row.className = `method ${st.status}`;
        if (now && now.task === node.task && now.method === m.name) row.classList.add('current');
        row.title = m.subtasks.length ? `→ ${m.subtasks.join(', ')}` : '→ nothing to do';
        row.innerHTML = '<span class="num"></span><span class="mname"></span><span class="why"></span>';
        row.querySelector('.num').textContent = i + 1;
        row.querySelector('.mname').textContent = m.name;
        row.querySelector('.why').textContent = st.why;
        box.appendChild(row);
      });
      el.appendChild(box);
    }
  }

  return {render, statuses};
})();
