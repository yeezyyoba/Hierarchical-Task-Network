// playback.js: steps through a recorded planning run: play, pause, step, jump.
window.HTN = window.HTN || {};

HTN.Playback = class {
  constructor(onChange) {
    this.onChange = onChange;
    this.run = null;
    this.index = -1;          // -1 = before the first event (the start state)
    this.timer = null;
    this.eventsPerSecond = 3;
  }

  load(run) {
    this.pause();
    this.run = run;
    this.index = -1;
    this.onChange();
  }

  get last() { return this.run ? this.run.events.length - 1 : -1; }
  get playing() { return this.timer !== null; }

  // The world at the current index: the latest event that carries a state.
  stateAt(index = this.index) {
    if (!this.run) return null;
    for (let i = index; i >= 0; i--) {
      if (this.run.events[i].state) return this.run.events[i].state;
    }
    return this.run.start_state;
  }

  jump(index) {
    this.index = Math.max(-1, Math.min(this.last, index));
    if (this.index === this.last) this.pause();
    this.onChange();
  }

  step(delta) { this.jump(this.index + delta); }

  play() {
    if (!this.run || this.playing) return;
    if (this.index >= this.last) this.index = -1;
    this.timer = setInterval(() => this.step(1), 1000 / this.eventsPerSecond);
    this.onChange();
  }

  pause() {
    if (this.timer !== null) clearInterval(this.timer);
    this.timer = null;
    if (this.onChange && this.run) this.onChange();
  }

  toggle() { this.playing ? this.pause() : this.play(); }

  setSpeed(eventsPerSecond) {
    this.eventsPerSecond = eventsPerSecond;
    if (this.playing) { this.pause(); this.play(); }
  }
};
