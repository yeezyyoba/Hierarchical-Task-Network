// map_view.js: draws the world (camp, riverbank, river, island) for one state.
window.HTN = window.HTN || {};

HTN.mapView = (() => {
  const SPOTS = {camp: 185, riverbank: 405, island: 640};
  const NS = 'http://www.w3.org/2000/svg';

  const svgMarkup = `
  <svg viewBox="0 0 760 330" role="img" aria-label="World map">
    <rect x="0" y="0" width="760" height="330" fill="#e7f0dc"/>
    <rect x="470" y="0" width="92" height="330" fill="#bcd9ee"/>
    <path d="M470 0 Q480 165 470 330" fill="none" stroke="#a6c8df" stroke-width="3"/>
    <path d="M562 0 Q552 165 562 330" fill="none" stroke="#a6c8df" stroke-width="3"/>
    <rect x="562" y="0" width="198" height="330" fill="#efe3c4"/>
    <path d="M190 212 C260 205 330 218 380 212" fill="none" stroke="#c9b48a" stroke-width="10" stroke-linecap="round"/>

    <g id="tag">
      <rect id="tag-box" x="12" y="292" width="200" height="28" rx="14" fill="#fff7ec" stroke="#b45309"/>
      <text id="tag-text" x="112" y="310" text-anchor="middle" class="small strong"></text>
    </g>
    <text x="110" y="34" class="place">Camp</text>
    <text x="370" y="34" class="place">Riverbank</text>
    <text x="490" y="34" class="place river">River</text>
    <text x="630" y="34" class="place">Island</text>

    <g id="tent">
      <path d="M70 150 L110 92 L150 150 Z" fill="#d97706" stroke="#92400e" stroke-width="2"/>
      <path d="M102 150 L110 118 L118 150 Z" fill="#78350f"/>
    </g>
    <g id="store">
      <rect x="40" y="168" width="96" height="44" rx="6" fill="#fff" stroke="#9ca3af"/>
      <text x="88" y="185" text-anchor="middle" class="small">camp store</text>
      <text id="store-text" x="88" y="203" text-anchor="middle" class="small strong"></text>
    </g>

    <g id="bridge-ok" class="fade">
      <rect x="462" y="146" width="108" height="20" rx="3" fill="#a16207"/>
      <path d="M470 146 V166 M485 146 V166 M500 146 V166 M515 146 V166 M530 146 V166 M545 146 V166 M560 146 V166" stroke="#713f12" stroke-width="2"/>
      <path d="M462 140 H570" stroke="#713f12" stroke-width="3"/>
    </g>
    <g id="bridge-broken" class="fade">
      <rect x="462" y="146" width="30" height="20" rx="3" fill="#a16207" transform="rotate(8 477 156)"/>
      <rect x="540" y="146" width="30" height="20" rx="3" fill="#a16207" transform="rotate(-8 555 156)"/>
      <path d="M506 146 L526 166 M526 146 L506 166" stroke="#b91c1c" stroke-width="3"/>
      <text x="516" y="190" text-anchor="middle" class="small warn">broken</text>
    </g>

    <g id="raft" class="fade">
      <rect x="0" y="0" width="44" height="18" rx="3" fill="#92400e"/>
      <path d="M8 0 V18 M18 0 V18 M28 0 V18 M38 0 V18" stroke="#78350f" stroke-width="2"/>
    </g>

    <g id="supplies" class="fade">
      <rect x="664" y="98" width="40" height="30" rx="3" fill="#2563eb"/>
      <path d="M664 113 H704 M684 98 V128" stroke="#1e40af" stroke-width="2"/>
      <text x="684" y="146" text-anchor="middle" class="small">supplies</text>
    </g>

    <g id="actor" class="actor">
      <circle cx="0" cy="-30" r="11" fill="#fcd34d" stroke="#1f2933" stroke-width="2"/>
      <path d="M0 -19 V8 M-14 -8 H14 M0 8 L-10 28 M0 8 L10 28" stroke="#1f2933" stroke-width="3" stroke-linecap="round"/>
      <g id="carried" class="fade">
        <rect x="12" y="-14" width="18" height="14" rx="2" fill="#2563eb"/>
      </g>
    </g>
  </svg>`;

  let root = null;

  function mount(container) {
    container.innerHTML = svgMarkup;
    root = container.querySelector('svg');
    const style = document.createElementNS(NS, 'style');
    style.textContent = '.place{font:600 14px system-ui;fill:#1f2933}.river{fill:#1e3a5f}' +
      '.small{font:12px system-ui;fill:#374151}.strong{font-weight:700}.warn{fill:#b91c1c;font-weight:700}';
    root.prepend(style);
  }

  function show(id, visible) {
    root.querySelector(id).style.opacity = visible ? 1 : 0;
  }

  function draw(state) {
    if (!root || !state) return;
    const x = SPOTS[state.location] ?? SPOTS.camp;
    root.querySelector('#actor').style.transform = `translate(${x}px, 230px)`;
    show('#bridge-ok', state.bridge_usable);
    show('#bridge-broken', !state.bridge_usable);
    const raft = root.querySelector('#raft');
    if (state.raft_location) {
      const rx = state.raft_location === 'island' ? 512 : 474;
      raft.setAttribute('transform', `translate(${rx}, 236)`);
    }
    show('#raft', Boolean(state.raft_location));
    show('#supplies', !state.supplies_collected);
    show('#carried', state.supplies_collected);
    root.querySelector('#store-text').textContent = `${state.store_wood} wood, ${state.store_rope} rope`;
  }

  // A small label in the corner: is this the planner simulating, or the real run?
  function setTag(text, tone) {
    if (!root) return;
    const colors = {sim: ['#fff7ec', '#b45309'], real: ['#e8f5ec', '#15803d'], none: ['#f2f4f7', '#6b7684']};
    const [fill, stroke] = colors[tone] || colors.none;
    root.querySelector('#tag-box').setAttribute('fill', fill);
    root.querySelector('#tag-box').setAttribute('stroke', stroke);
    root.querySelector('#tag-text').textContent = text;
  }

  return {mount, draw, setTag};
})();
