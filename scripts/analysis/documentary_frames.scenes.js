// Scenes of the documentary, part 1: the story. Drawn by documentary_film.py, which puts them into one page; W, H, X (the canvas) and NOW (a clock that never stops) come from there.
// t is the time inside the scene: it stops when the speaker stops it. What only sways uses NOW.
const DATA = /*DATA*/null;
const INK = "#08222b", DEEP = "#04161c", FISH = "#a9d8cf", DIM = "#4f8088", CORAL = "#ff7a59", SAND = "#f3c677", WHITE = "#eef7f4", SOFT = "#9cc2bf";
const FONT = '"Avenir Next", Avenir, "Segoe UI", sans-serif';

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ease = v => { v = clamp(v); return v * v * (3 - 2 * v); };
const at = (t, start, length = 1) => ease((t - start) / length);          // 0 before start, 1 after start + length
const mix = (a, b, k) => a + (b - a) * k;
const noise = i => { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };

function text(s, x, y, size, { color = WHITE, weight = 500, align = "left", alpha = 1 } = {}) {
  if (alpha <= 0) return;
  X.globalAlpha = alpha; X.fillStyle = color; X.textAlign = align; X.textBaseline = "alphabetic";
  X.font = `${weight} ${size}px ${FONT}`; X.fillText(s, x, y); X.globalAlpha = 1;
}
function water(t, depth = 0) {
  const g = X.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, depth ? "#0a2c36" : "#12495a"); g.addColorStop(0.55, INK); g.addColorStop(1, DEEP);
  X.globalAlpha = 1; X.fillStyle = g; X.fillRect(-W, -H, 3 * W, 3 * H);
  if (depth) return;
  for (let i = 0; i < 6; i++) {                                              // light from above
    const x = 150 + i * 330 + 40 * Math.sin(NOW * 0.25 + i * 1.7), w = 70 + 50 * noise(i);
    const l = X.createLinearGradient(0, 0, 0, 760);
    l.addColorStop(0, "rgba(190,235,228,0.10)"); l.addColorStop(1, "rgba(190,235,228,0)");
    X.fillStyle = l; X.beginPath(); X.moveTo(x + 87, -200); X.lineTo(x + w + 50, -200); X.lineTo(x + w - 190, 760); X.lineTo(x - 330, 760); X.fill();
  }
}
const blend = (a, b, k) => "#" + [1, 3, 5].map(i => Math.round(mix(parseInt(a.slice(i, i + 2), 16), parseInt(b.slice(i, i + 2), 16), k)).toString(16).padStart(2, "0")).join("");
// A player: a chess pawn lying down, its foot is the tail. About 1 long, head to the right; turn = -PI / 2 stands it up.
// swim, eye: 0 on the board, 1 in the water. hot: with a computer's help it turns red and grows fins, it gets fishy.
function fish(x, y, size, color, { t = 0, id = 0, turn = 0, alpha = 1, swim = 1, eye = 1, hot = color === CORAL ? 1 : 0 } = {}) {
  if (alpha <= 0) return;
  const w = swim * Math.sin(NOW * 7 + id * 2.3), c = hot > 0 && hot < 1 ? blend(color, CORAL, hot) : hot ? CORAL : color;
  X.save(); X.translate(x, y); X.rotate(turn); X.scale(size, size); X.globalAlpha = alpha;
  if (hot > 0) {
    X.fillStyle = "#c9502f";
    X.beginPath(); X.moveTo(0.13, -0.08); X.quadraticCurveTo(0.02, -0.08 - 0.26 * hot, -0.20, -0.10 - 0.20 * hot); X.quadraticCurveTo(-0.13, -0.12, -0.17, -0.08); X.fill();
    X.beginPath(); X.moveTo(0.09, 0.08); X.quadraticCurveTo(0.02, 0.08 + 0.17 * hot, -0.13, 0.10 + 0.16 * hot); X.quadraticCurveTo(-0.07, 0.12, -0.08, 0.08); X.fill();
  }
  X.fillStyle = c;
  X.beginPath(); X.arc(0.34, 0, 0.165, 0, 7); X.fill();
  X.beginPath(); X.ellipse(0.17, 0, 0.045, 0.17, 0, 0, 7); X.fill();
  X.beginPath(); X.moveTo(0.17, -0.10); X.quadraticCurveTo(-0.12, -0.07, -0.36, -0.20 + w * 0.05); X.lineTo(-0.36, 0.20 + w * 0.05); X.quadraticCurveTo(-0.12, 0.07, 0.17, 0.10); X.fill();
  X.beginPath(); X.moveTo(-0.37, -0.24 + w * 0.07); X.quadraticCurveTo(-0.44, w * 0.07, -0.37, 0.24 + w * 0.07); X.lineTo(-0.47, 0.27 + w * 0.09); X.quadraticCurveTo(-0.54, w * 0.09, -0.47, -0.27 + w * 0.09); X.fill();
  if (eye > 0) { X.fillStyle = INK; X.beginPath(); X.ellipse(0.40, -0.045, 0.028, 0.028 * eye * (1 - 0.5 * hot), -0.35 * hot, 0, 7); X.fill(); }
  X.restore(); X.globalAlpha = 1;
}

// ---- chess board
const PIECES = {};
for (const [k, svg] of Object.entries(DATA.pieces)) { const im = new Image(); im.src = "data:image/svg+xml;base64," + btoa(svg); PIECES[k] = im; }
function board(fen, x, y, size, { move, k = 0, alpha = 1, color = CORAL } = {}) {
  const s = size / 8, rows = fen.split(" ")[0].split("/"), sq = n => [n.charCodeAt(0) - 97, 8 - +n[1]];
  const black = fen.split(" ")[1] === "b", flip = ([c, r]) => black ? [7 - c, 7 - r] : [c, r];
  X.globalAlpha = alpha;
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) { X.fillStyle = (r + c) % 2 ? "#3a6672" : "#7fa3a3"; X.fillRect(x + c * s, y + r * s, s + 0.5, s + 0.5); }
  const from = move && sq(move.slice(0, 2)), to = move && sq(move.slice(2, 4));
  if (move) for (const p of [from, to]) { const [c, r] = flip(p); X.globalAlpha = alpha * (p === from ? 0.55 : 0.55 + 0.35 * k); X.fillStyle = color; X.fillRect(x + c * s, y + r * s, s, s); }
  let moving = null;
  rows.forEach((row, r) => { let c = 0; for (const ch of row) { if (+ch) { c += +ch; continue; }
    if (from && c === from[0] && r === from[1]) moving = ch;
    else if (!(to && k > 0.92 && c === to[0] && r === to[1])) { const [cc, rr] = flip([c, r]); X.globalAlpha = alpha; X.drawImage(PIECES[ch], x + cc * s, y + rr * s, s, s); }
    c++; } });
  if (moving) { const a = flip(from), b = flip(to); X.globalAlpha = alpha; X.drawImage(PIECES[moving], x + mix(a[0], b[0], k) * s, y + mix(a[1], b[1], k) * s, s, s); }
  X.globalAlpha = 1;
}

// ---- 1. two moves
function twoMoves(t) {
  water(t);
  const rare = DATA.rare, easy = DATA.obvious, k = at(t, 1.2, 1.1), n = at(t, 3.6, 2.2);
  text("Two moves. The engine likes both best.", W / 2, 118, 56, { align: "center", weight: 600, alpha: at(t, 0.1, 0.8) });
  board(easy.fen, 210, 190, 600, { move: easy.played, k, color: FISH, alpha: at(t, 0.3) });
  board(rare.fen, 1110, 190, 600, { move: rare.played, k, color: CORAL, alpha: at(t, 0.3) });
  text(n > 0.99 ? "over 99%" : `${Math.floor(easy.human * n)}%`, 510, 925, 120, { align: "center", weight: 700, color: FISH, alpha: at(t, 3.4) });
  text(n < 0.05 ? "" : "under 1%", 1410, 925, 120, { align: "center", weight: 700, color: CORAL, alpha: at(t, 5) });
  text("of players at this level would play it", 510, 985, 32, { align: "center", color: SOFT, alpha: at(t, 4) });
  text("of players at this level would play it", 1410, 985, 32, { align: "center", color: SOFT, alpha: at(t, 5.4) });
}

// ---- 2. what a human model sees
function humanModel(t) {
  water(t);
  const m = DATA.rare, words = DATA.words;
  board(m.fen, 130, 190, 700, { move: m.played, k: at(t, 8.2, 1), alpha: at(t, 0.1) });
  text("What would a person play here?", 950, 168, 56, { weight: 600, alpha: at(t, 0.4) });
  text("A human model has watched millions of games between people.", 950, 222, 30, { color: SOFT, alpha: at(t, 1) });
  const list = m.people.slice(0, 4);
  list.forEach(([san, p], i) => {
    const y = 330 + i * 116, a = at(t, 2 + i * 0.7), full = 800;
    text(words[san], 950, y, 34, { alpha: a });
    X.globalAlpha = a; X.fillStyle = "#17424f"; X.fillRect(950, y + 18, full, 26);
    X.fillStyle = FISH; X.fillRect(950, y + 18, full * p / 100 * at(t, 2.2 + i * 0.7, 1.2), 26); X.globalAlpha = 1;
    text(`${Math.round(p)}%`, 950 + full, y, 34, { align: "right", weight: 600, color: FISH, alpha: a });
  });
  const y = 330 + 4 * 116 + 26, a = at(t, 6.6);
  text(words[m.san], 950, y, 34, { color: CORAL, weight: 600, alpha: a });
  X.globalAlpha = a; X.fillStyle = "#17424f"; X.fillRect(950, y + 18, 800, 26); X.fillStyle = CORAL; X.fillRect(950, y + 18, 4, 26); X.globalAlpha = 1;
  text("under 1%", 1750, y, 34, { align: "right", weight: 600, color: CORAL, alpha: a });
  text("The engine’s choice. And the move that was played, with help.", 950, y + 92, 30, { color: SAND, alpha: at(t, 9.4) });
}

// ---- 3. one real game as a pulse
function pulse(t) {
  water(t, 1);
  const e = DATA.pulse.evidence, h = DATA.pulse.helped, n = e.length, x0 = 150, step = (W - 300) / n, mid = 600, unit = 52;
  const shown = clamp((t - 1) / 7) * n, truth = at(t, 9.6, 1.6);
  text(truth > 0.02 ? "What we could not see" : "One real game, move by move", 150, 130, 56, { weight: 600, alpha: at(t, 0.1) });
  text(truth > 0.02 ? "In the shaded stretch the player really had an engine’s help." : "Up: more like an engine’s help. Down: more like a person.", 150, 184, 32, { color: truth > 0.02 ? SAND : SOFT, alpha: at(t, 0.4) });
  const first = h.indexOf(true), last = h.lastIndexOf(true);
  X.globalAlpha = 0.22 * truth; X.fillStyle = SAND; X.fillRect(x0 + first * step - 4, 250, (last - first + 1) * step * truth, 660); X.globalAlpha = 1;
  X.strokeStyle = DIM; X.lineWidth = 2; X.beginPath(); X.moveTo(x0, mid); X.lineTo(W - 150, mid); X.stroke();
  let sum = 0;
  e.forEach((v, i) => {
    const k = ease(shown - i); if (k <= 0) return;
    const hgt = Math.abs(v) * unit * k;
    X.fillStyle = v > 0 ? CORAL : FISH; X.fillRect(x0 + i * step + 5, v > 0 ? mid - hgt : mid, step - 10, Math.max(hgt, 3));
    sum = i;
  });
  if (shown > 0 && shown < n) fish(x0 + shown * step, mid, 74, WHITE, { t: NOW, id: 1 });
  text("start of the judged part", x0, 975, 26, { color: SOFT, alpha: at(t, 1) });
  text("end of the game", W - 150, 975, 26, { color: SOFT, align: "right", alpha: at(t, 1) });
}

// ---- 4. a pawn becomes a fish, and gets fishy
function pawn(t) {
  water(t);
  const zoom = at(t, 1.6, 1.8), s = mix(105, 330, zoom), cx = 960, cy = mix(760, 600, zoom), sink = at(t, 4.5, 1.5), tip = at(t, 4.6, 1.3), hot = at(t, 14.2, 1.1);
  board("rnbqkbnr/pppppppp/8/8/8/8/PPPP1PPP/RNBQKBNR w", cx - 4.5 * s, cy - 6.5 * s + sink * 260, 8 * s, { alpha: at(t, 0.1) * (1 - sink) });
  const drawn = at(t, 3.6, 0.7);                                             // the board's own pawn fades into ours
  if (drawn < 1) { X.globalAlpha = at(t, 0.1) * (1 - drawn); X.drawImage(PIECES.P, cx - s / 2, cy - s / 2, s, s); X.globalAlpha = 1; }
  for (let i = 0; i < 64; i++) {                                                // the others follow, and stay clear of the middle
    const k = (t - 7.4 - 1.8 * noise(i)) / 3.6; if (k <= 0) continue;
    const a = noise(i + 40) * 6.283, q = 0.62 + 0.38 * noise(i + 11);
    fish(mix(-120, 960 + 780 * q * Math.cos(a), 1 - (1 - clamp(k)) ** 2) + 6 * Math.sin(NOW * 0.7 + i), 610 + 350 * q * Math.sin(a) + 8 * Math.sin(NOW + i), 50, FISH, { t: NOW, id: i, alpha: mix(0.9, 0.5, hot) });
  }
  const grow = mix(s * 0.67, 300, at(t, 7, 1.5)), y = mix(cy + 0.02 * s, 620, at(t, 7, 1.5)) + 12 * Math.sin(NOW * 1.5) * at(t, 6, 1), shake = 10 * Math.sin(t * 38) * hot * (1 - at(t, 15.3, 0.5));
  if (sink < 1) fish(cx, y, grow * 1.09, "#04161c", { alpha: drawn * (1 - sink), turn: -Math.PI / 2 * (1 - tip), swim: 0, eye: 0 });   // a dark edge while it is on the light square
  fish(cx + shake, y, grow, FISH, { t: NOW, alpha: drawn, turn: -Math.PI / 2 * (1 - tip), swim: at(t, 6, 0.8), eye: at(t, 5.9, 0.4), hot });
  const w = at(t, 12.6, 0.5) * (1 - at(t, 16, 0.6));                            // the whisper
  if (w > 0) { X.globalAlpha = w; X.fillStyle = CORAL; X.fillRect(1130, 330, 420, 104); X.beginPath(); X.moveTo(1150, 434); X.lineTo(1106, 500); X.lineTo(1210, 434); X.fill(); X.globalAlpha = 1; text("psst… knight to e5", 1340, 396, 40, { align: "center", weight: 700, color: INK, alpha: w }); }
  if (t < 6.5) { X.globalAlpha = 0.86 * at(t, 0.3, 0.4) * (1 - sink); X.fillStyle = "#04161c"; X.fillRect(-W, 50, 3 * W, 116); X.globalAlpha = 1; }
  const say = (line, from, to) => text(line, W / 2, 130, 60, { align: "center", weight: 700, alpha: at(t, from, 0.4) * (1 - at(t, to, 0.3)) });
  say("This is a pawn.", 0.5, 4.2); say("Tip it over.", 4.5, 6.3); say("Now it swims. Every fish is a player.", 6.6, 11.8); say("But when a computer whispers the move…", 12.2, 14); say("…it gets fishy.", 14.4, 99);
}

// ---- 5. the shoal: the real scores
const UNIT = 84, zero = 560, place = s => zero + s * UNIT;
const shoal = (() => {
  const bins = {}, out = [];
  DATA.crowd.forEach((s, i) => { const b = Math.round(place(s) / 17); (bins[b] ||= []).push([s, i]); });
  for (const [b, list] of Object.entries(bins)) list.forEach(([s, i], j) => out.push({ x: b * 17, y: 580 + (j - (list.length - 1) / 2) * 15.5 + 5 * (noise(i) - 0.5), i }));
  return out;
})();
function shoalScene(t) {
  water(t);
  text("Every fish is a player", 150, 130, 56, { weight: 600, alpha: at(t, 0.1) });
  text("279 honest ones. The further right, the more their moves look like an engine’s help.", 150, 184, 32, { color: SOFT, alpha: at(t, 0.7) });
  for (const f of shoal) {
    const k = at(t, 0.4 + 1.8 * noise(f.i), 1.8);
    fish(mix(-120, f.x, k) + 5 * Math.sin(NOW * 0.8 + f.i), mix(300 + 500 * noise(f.i + 9), f.y, k) + 4 * Math.sin(NOW * 1.1 + f.i * 1.3), 27, FISH, { t: NOW, id: f.i, alpha: 0.92 });
  }
  const sets = DATA.helped_sets.slice().sort((a, b) => a - b), right = W - 170;
  const far = sets.filter(s => place(s) > right).length;
  let e = 0;
  sets.forEach((s, i) => {
    const k = at(t, 5 + i * 0.28, 1.5), out = place(s) > right, x = out ? right : place(s), y = out ? 380 + 72 * e++ : 560 + 70 * Math.sin(i * 2.1);
    fish(mix(zero, x, k) + 5 * Math.sin(NOW + i), mix(560, y, k) + 5 * Math.sin(NOW * 1.2 + i), 60, CORAL, { t: NOW * 1.3, id: i, alpha: k });
  });
  text("Volunteers, playing with real help", 1190, 790, 32, { color: CORAL, weight: 600, alpha: at(t, 8) });
  text(`All leave the shoal. ${["None", "One", "Two", "Three", "Four", "Five", "Six"][far] || far} are far off this screen.`, 1190, 836, 28, { color: SOFT, alpha: at(t, 8.6) });
  text("like a person", 150, 1000, 28, { color: FISH, alpha: at(t, 2) });
  text("like an engine’s help", W - 150, 1000, 28, { color: CORAL, align: "right", alpha: at(t, 2) });
  X.globalAlpha = at(t, 2); X.strokeStyle = DIM; X.lineWidth = 2; X.beginPath(); X.moveTo(350, 991); X.lineTo(W - 450, 991); X.lineTo(W - 466, 983); X.moveTo(W - 450, 991); X.lineTo(W - 466, 999); X.stroke(); X.globalAlpha = 1;
}

// ---- 6. three nets
function nets(t) {
  water(t);
  text("The ones that get away", 150, 130, 56, { weight: 600, alpha: at(t, 0.1) });
  text("100 pretend cheaters in each group. How many does the net lift out?", 150, 184, 32, { color: SOFT, alpha: at(t, 0.5) });
  DATA.nets.forEach(([share, a, b], g) => {
    const x0 = 150 + g * 570, k = at(t, 2.4 + g * 1.9, 1.7), order = [...Array(100).keys()].sort((p, q) => noise(p + 100 * g) - noise(q + 100 * g)), caught = new Set(order.slice(0, share));
    let up = 0;
    for (let i = 0; i < 100; i++) {
      const c = i % 10, r = Math.floor(i / 10), x = x0 + 28 + c * 45, y = 560 + r * 29 + 4 * Math.sin(NOW * 1.2 + i);
      if (caught.has(i)) { const u = up++, tx = x0 + 28 + (u % 13) * 34, ty = 440 - Math.floor(u / 13) * 25; fish(mix(x, tx, k), mix(y, ty, k), mix(36, 31, k), k > 0.02 ? CORAL : FISH, { t: NOW, id: i }); }
      else fish(x, y, 36, FISH, { t: NOW, id: i, alpha: mix(0.95, 0.55, k) });
    }
    X.globalAlpha = 0.8 * k; X.strokeStyle = SAND; X.lineWidth = 3; X.beginPath(); X.moveTo(x0, 480); X.quadraticCurveTo(x0 + 235, 512, x0 + 470, 480); X.stroke(); X.globalAlpha = 1;
    text(`${Math.round(share * k)}%`, x0 + 470, 272, 76, { align: "right", weight: 700, color: CORAL, alpha: at(t, 2.4 + g * 1.9) });
    text(a, x0, 925, 32, { weight: 600, alpha: at(t, 1 + g * 0.3) });
    text(b, x0, 968, 28, { color: SOFT, alpha: at(t, 1 + g * 0.3) });
  });
}

// ---- 8. one laptop: how deep
function depth(t) {
  const k = ease((t - 1) / 11), g = X.createLinearGradient(0, 0, 0, H);
  const shade = (a, b) => { const p = q => [1, 3, 5].map(i => parseInt(q.slice(i, i + 2), 16)), u = p(a), w = p(b); return `rgb(${u.map((v, i) => Math.round(mix(v, w[i], k)))})`; };
  g.addColorStop(0, shade("#1a6074", "#04161c")); g.addColorStop(1, shade("#08222b", "#020a0d")); X.fillStyle = g; X.fillRect(-W, -H, 3 * W, 3 * H);
  const line = 330, marks = DATA.depth, gap = 520, y0 = 420 - k * gap * (marks.length - 1);
  X.strokeStyle = DIM; X.lineWidth = 2; X.beginPath(); X.moveTo(line, Math.max(0, y0)); X.lineTo(line, H); X.stroke();
  for (let i = -4; i < 60; i++) { const y = y0 + i * 52; if (y > 0 && y < H && i >= 0) { X.beginPath(); X.moveTo(line, y); X.lineTo(line + (i % 10 ? 16 : 34), y); X.stroke(); } }
  marks.forEach(([big, small], i) => {
    const y = y0 + i * gap, a = clamp(1 - Math.abs(y - 470) / 480) ** 0.6 || 0;
    text(big, 440, y + 30, 104, { weight: 700, alpha: a, color: i === marks.length - 1 ? SAND : WHITE }); text(small, 444, y + 88, 34, { color: SOFT, alpha: a });
  });
  fish(line, 450, 90, CORAL, { t: NOW, id: 1, turn: Math.PI / 2 * (1 - at(t, 11.5)) });
  for (let i = 0; i < 40; i++) { const y = ((noise(i) * H - k * 1500 * (0.4 + noise(i + 50))) % H + H) % H; X.globalAlpha = 0.25; X.fillStyle = FISH; X.beginPath(); X.arc(W * noise(i + 20), y, 1.5 + 2 * noise(i + 70), 0, 7); X.fill(); } X.globalAlpha = 1;
}

// ---- 9. the seventeen
function seventeen(t) {
  water(t, 1);
  const dark = at(t, 4.2, 2.2);
  text(dark < 0.5 ? "49 volunteers. We looked at 32." : "17 we never opened.", W / 2, 130, 56, { align: "center", weight: 600, alpha: at(t, 0.1) * Math.max(0.05, Math.abs(1 - 2 * dark)) });
  text("One attempt. Nobody knows what is in there. Not even us.", W / 2, 1000, 36, { align: "center", color: SAND, alpha: at(t, 8.2, 1.4) });
  for (let i = 0; i < 49; i++) {
    const c = i % 10, r = Math.floor(i / 10), closed = i >= 32, j = i - 32;
    const ax = 285 + c * 150, ay = 270 + r * 150, bx = closed ? 390 + (j % 6) * 228 + (j >= 12 ? 114 : 0) : ax, by = closed ? 350 + Math.floor(j / 6) * 205 : ay;
    const x = mix(ax, bx, dark), y = mix(ay, by, dark), rad = closed ? mix(56, 80, dark) : 56, a = at(t, 0.3 + i * 0.03, 0.6) * (closed ? 1 : 1 - dark);
    if (a <= 0.01) continue;
    X.globalAlpha = a; X.fillStyle = closed ? "#020a0d" : "#17586a"; X.beginPath(); X.arc(x, y, rad, 0, 7); X.fill();
    X.strokeStyle = closed ? SAND : DIM; X.lineWidth = closed ? 5 : 4; X.stroke(); X.globalAlpha = 1;
    if (!closed) fish(x, y, 62, FISH, { t: NOW, id: i, alpha: a });
    else {
      const glint = 0.5 + 0.5 * Math.sin(NOW * 1.4 + j * 0.9), s = rad / 80;
      X.globalAlpha = a * mix(0.75, 1, glint); X.fillStyle = SAND; X.fillRect(x - 17 * s, y - 5 * s, 34 * s, 27 * s); X.strokeStyle = SAND; X.lineWidth = 5 * s; X.beginPath(); X.arc(x, y - 6 * s, 11 * s, Math.PI, 0); X.stroke(); X.globalAlpha = 1;
    }
  }
}

// ---- from a move to a game to a player: the whole detector in one picture, three steps
function lean(x, y, a) { X.globalAlpha = a; X.strokeStyle = SOFT; X.lineWidth = 4; X.beginPath(); X.moveTo(x, y); X.lineTo(x + 46, y); X.moveTo(x + 34, y - 11); X.lineTo(x + 46, y); X.lineTo(x + 34, y + 11); X.stroke(); X.globalAlpha = 1; }
function bars(list, x, y, w, unit, alpha, shown = 1) { const s = w / list.length; X.globalAlpha = alpha; list.forEach((v, i) => { const k = clamp(shown * list.length - i), h = Math.min(5, Math.abs(v)) * unit * k; if (k <= 0) return; X.fillStyle = v > 0 ? CORAL : FISH; X.fillRect(x + i * s + s * 0.1, v > 0 ? y - h : y, s * 0.8, Math.max(h, 1.5 * k)); }); X.globalAlpha = 1; }
function detector(t) {
  water(t, 0.4); text("A move, a game, a player", 110, 120, 62, { weight: 700, alpha: at(t, 0.1) }); text("Each step becomes a small piece of the next one.", 110, 174, 32, { color: SOFT, alpha: at(t, 0.6) });
  const col = [110, 720, 1330], w = 500, m = DATA.rare, y0 = 262;
  [["1  One move", 1], ["2  One game", 9], ["3  One player", 15]].forEach(([n, s], i) => text(n, col[i], y0, 40, { weight: 700, color: SAND, alpha: at(t, s) }));
  board(m.fen, col[0], 296, 400, { move: m.played, k: at(t, 1.6), alpha: at(t, 1.2) });
  const ask = (y, who, says, c, s) => { const a = at(t, s, 0.5); X.globalAlpha = a; X.fillStyle = c; X.fillRect(col[0], y - 30, 6, 74); X.globalAlpha = 1; text(who, col[0] + 24, y, 27, { color: SOFT, alpha: a }); text(says, col[0] + 24, y + 38, 31, { weight: 600, color: c, alpha: a }); };
  ask(752, "Stockfish: with a computer?", "very likely, the best move", CORAL, 3); ask(850, "Allie and Maia-3: a person?", "under 1%", FISH, 4.6);
  text("Divide the two. That is one bar.", col[0], 956, 30, { weight: 600, alpha: at(t, 6.6) });
  lean(636, 500, at(t, 8.6)); const g = at(t, 9.2); X.globalAlpha = g; X.fillStyle = DIM; X.fillRect(col[1], 520, w, 2); X.globalAlpha = 1; bars(DATA.pulse.evidence, col[1], 520, w, 34, g, at(t, 9.6, 2.6));
  text("up: like a computer", col[1], 318, 26, { color: CORAL, alpha: g }); text("down: like a person", col[1], 750, 26, { color: FISH, alpha: g });
  text("Add up the bars, in order.", col[1], 850, 31, { weight: 600, alpha: at(t, 12.2) }); text("Help often comes in rows, so the", col[1], 902, 28, { color: SOFT, alpha: at(t, 12.8) }); text("bars next to each other matter.", col[1], 940, 28, { color: SOFT, alpha: at(t, 12.8) });
  lean(1246, 500, at(t, 14.6));
  DATA.games.forEach((e, i) => { const x = col[2] + (i % 3) * 170, y = 350 + Math.floor(i / 3) * 100, a = at(t, 15.4 + i * 0.12, 0.4); X.globalAlpha = a; X.fillStyle = "#123b47"; X.fillRect(x, y - 44, 156, 88); X.globalAlpha = 1; bars(e, x + 8, y, 140, 7.5, a); });
  text("10 to 25 games, one number.", col[2], 750, 31, { weight: 600, alpha: at(t, 17.6) });
  for (let i = 0; i < 9; i++) fish(col[2] + 26 + i * 55, 812 + 5 * Math.sin(NOW * 1.2 + i), 44, FISH, { t: NOW, id: i, alpha: at(t, 19.4 + i * 0.05) });
  text("How many of 279 honest players", col[2], 900, 30, { weight: 600, color: SAND, alpha: at(t, 19.6) }); text("score higher? No line, no verdict.", col[2], 940, 30, { weight: 600, color: SAND, alpha: at(t, 19.6) });
  text("Real examples from ChessFraud (CC BY 4.0). The move, the game and the nine games are not from the same player.", 110, 1040, 22, { color: SOFT, alpha: at(t, 1) });
}

// ---- bonus track: what we tested, one idea at a time: why, what it could bring, what came out. Numbers: docs/detector-design.md
const EACH = 8;
function wrapped(s, x, y, size, width, step, o) { X.font = `${o.weight || 500} ${size}px ${FONT}`; const lines = [""]; s.split(" ").forEach(w => { const q = (lines.at(-1) + " " + w).trim(); X.measureText(q).width > width ? lines.push(w) : lines[lines.length - 1] = q; }); lines.forEach((l, j) => text(l, x, y + j * step, size, o)); }
function tested(t) {
  water(t, 0.6); const n = Math.min(DATA.ideas.length - 1, Math.floor(t / EACH)), q = t - n * EACH, d = DATA.ideas[n];
  text(`What we tested, ${n + 1} of ${DATA.ideas.length}`, 150, 120, 32, { color: SAND, weight: 600, alpha: at(q, 0.05, 0.3) }); text(d.name, 150, 204, 74, { weight: 700, alpha: at(q, 0.1, 0.4) });
  [["Why we tried it", d.why, 0.7], ["What it could bring", d.bring, 2.4], ["What came out", d.out, 4.2]].forEach(([h, s, from], i) => { const y = 330 + i * 215, a = at(q, from, 0.5); X.globalAlpha = a; X.fillStyle = i === 2 ? SAND : DIM; X.fillRect(150, y - 34, 6, 150); X.globalAlpha = 1; text(h, 184, y, 30, { weight: 600, color: i === 2 ? SAND : SOFT, alpha: a }); wrapped(s, 184, y + 50, 36, 900, 46, { alpha: a }); });
  const a = at(q, 4.6); text(d.big, 1490, 560, d.big.length > 7 ? 104 : 150, { align: "center", weight: 700, color: SAND, alpha: a }); wrapped(d.small, 1490, 630, 30, 520, 40, { align: "center", color: SOFT, alpha: a });
  text(d.state, 184, 1000, 36, { weight: 700, color: SAND, alpha: at(q, 5.6) });
}
function openQuestions(t) {
  water(t, 0.8); text("What is still open", 150, 140, 72, { weight: 700, alpha: at(t, 0.1) });
  DATA.open.forEach(([name, says], i) => { const y = 300 + i * 175, a = at(t, 0.8 + i * 2, 0.5); fish(196, y + 8 + 6 * Math.sin(NOW + i), 92, i ? FISH : SAND, { t: NOW, id: i, alpha: a }); text(name, 290, y, 44, { weight: 700, alpha: a }); text(says, 290, y + 50, 32, { color: SOFT, alpha: a }); });
}

// ---- two quiet pictures, for the chapters that are a screen recording
function quiet(t, title, line) { water(t, 0.8); text(title, W / 2, 500, 92, { align: "center", weight: 700, alpha: at(t, 0.2) }); text(line, W / 2, 580, 38, { align: "center", color: SOFT, alpha: at(t, 1.4) }); fish(W / 2 + 60 * Math.sin(NOW * 0.4), 760, 90, FISH, { t: NOW, id: 3, alpha: at(t, 2) }); }
function night(t) { quiet(t, "The night before", "Seven problems found in our own work. Then we closed it."); }
function wrong(t) { quiet(t, "Where we were wrong", "Back to the moves that fooled us."); }

// ---- 11. chapter 4: four times we nearly believed ourselves, and the honest player who pays for it
function traps(t) {
  water(t, 0.4); const each = 7, n = Math.min(4, Math.floor(t / each)), q = t - n * each, big = (w, x, y, c, s, size = 190) => text(w, x, y, size, { weight: 700, color: c, align: "center", alpha: at(q, s, 0.5) });
  const [title, line, last] = [["Robots among the humans", "Some of our honest players were computer programs.", "Check who is normal, before you look for strange."], ["A stupid pretend cheater", "It played moves no person would think of.", "A fantastic result is a reason to doubt yourself."],
    ["The same computer on both sides", "Like writing the exam and grading yourself.", "Later, with another engine: 3 to 4 points less on average."], ["The best players are better than we thought", "Both human models expected too little of them, from 2400 up.", "Uncorrected, honest masters would have looked suspicious."],
    ["A strong player on a new account", "Honest. Just much better than the number says.", "After 50 games, about half of them looked like cheaters."]][n];
  text(n < 4 ? `Trap ${n + 1}` : "And this one stays", 150, 120, 34, { color: SAND, weight: 600, alpha: at(q, 0.1) }); text(title, 150, 190, 62, { weight: 700, alpha: at(q, 0.2) }); text(line, 150, 244, 34, { color: SOFT, alpha: at(q, 0.8) }); text(last, 150, 980, 40, { weight: 600, color: SAND, alpha: at(q, 4.6) });
  const cross = (x, y, w, s) => { X.globalAlpha = at(q, s, 0.4); X.fillStyle = CORAL; X.fillRect(x - w / 2, y - 66, w * at(q, s, 0.4), 12); X.globalAlpha = 1; };
  if (n === 0) for (let j = 0; j < 15; j++) {
    const x = 330 + (j % 5) * 315 + 12 * Math.sin(NOW + j), y = 400 + Math.floor(j / 5) * 190 + 8 * Math.sin(NOW * 1.3 + j * 2), toy = j === 7 || j === 3 || j === 11, k = toy ? at(q, 2.6, 0.6) : 0; fish(x, y, 170, toy && k > 0.5 ? DIM : FISH, { t: toy && k > 0.5 ? 0 : NOW, id: j, alpha: at(q, 0.4 + j * 0.06) });
    if (k > 0) { X.save(); X.globalAlpha = k; X.translate(x + 2, y - 14); X.fillStyle = SAND; X.fillRect(-4, -46, 8, 48); X.translate(0, -58); X.scale(Math.cos(NOW * 5), 1); X.strokeStyle = SAND; X.lineWidth = 8; for (const d of [-15, 15]) { X.beginPath(); X.arc(d, 0, 13, 0, 7); X.stroke(); } X.restore(); X.globalAlpha = 1; } }
  if (n === 1 || n === 2) { big(n === 1 ? "98%" : "95%", 580, 600, WHITE, 1.4); text(n === 1 ? "caught, with the stupid one" : "caught, same analysis", 580, 680, 34, { align: "center", color: SOFT, alpha: at(q, 1.6) }); cross(580, 604, 440, 2.8);
    big(n === 1 ? "29–49%" : "25%", 1330, 600, CORAL, 3.2); text(n === 1 ? "when it behaves like the volunteers" : "caught, slightly different analysis", 1330, 680, 34, { align: "center", color: SOFT, alpha: at(q, 3.4) }); }
  if (n === 3) [["Allie", 5], ["Maia-3", 9]].forEach(([who, more], j) => { const y = 430 + j * 230, k = at(q, 1.4 + j * 0.8, 0.9); text(who, 150, y, 40, { weight: 600, alpha: k }); X.globalAlpha = k; X.fillStyle = DIM; X.fillRect(150, y + 24, 1200 * k, 60); X.fillStyle = CORAL; X.fillRect(150 + 1200 * k, y + 24, 1200 * more / 100 * at(q, 2.8), 60); X.globalAlpha = 1; text("best moves the model expected", 174, y + 66, 32, { alpha: k }); text(`+${more}% really found`, 1350 + 12 * more + 24, y + 68, 44, { weight: 700, color: CORAL, alpha: at(q, 3) }); });
  if (n === 4) { fish(760, 590, 700, FISH, { t: NOW * 0.6, id: 2, alpha: at(q, 0.4) }); const a = at(q, 1.6); X.globalAlpha = a; X.fillStyle = SAND; X.fillRect(1330, 460, 340, 100); X.globalAlpha = 1; text("rating: 2000", 1500, 525, 42, { weight: 700, color: INK, align: "center", alpha: a }); text("plays like 2400", 1500, 625, 38, { weight: 600, color: SAND, align: "center", alpha: at(q, 2.6) }); }
}

// ---- 12. chapter 6: why there is no alarm line
function tinyError(t) {
  water(t, 0.3); text("A tiny error is not tiny", 150, 130, 62, { weight: 700, alpha: at(t, 0.1) }); text("Imagine a site with 29 million players, and a program that is wrong about 1 honest player in 10,000.", 150, 190, 33, { color: SOFT, alpha: at(t, 0.8) });
  const shown = Math.floor(2900 * at(t, 2.6, 5)); for (let i = 0; i < shown; i++) { X.fillStyle = i % 7 ? FISH : SOFT; X.beginPath(); X.arc(160 + (i % 100) * 16.1, 260 + Math.floor(i / 100) * 16.1, 5, 0, 7); X.fill(); }
  text(shown.toLocaleString("en-US"), 150, 880, 130, { weight: 700, color: CORAL, alpha: at(t, 2.6) }); text("honest people, wrongly accused", 570, 872, 46, { weight: 600, alpha: at(t, 7.8) });
  text("Every dot is one of them.", 570, 806, 32, { color: SOFT, alpha: at(t, 7.8) }); text("An example, not a statement about any real site.", 150, 990, 27, { color: SOFT, alpha: at(t, 9) });
}

return { fish, text, ready: Object.values(PIECES), scenes: { twoMoves, humanModel, pulse, pawn, shoal: shoalScene, nets, depth, seventeen, traps, tinyError, detector, tested, open: openQuestions, night, wrong } };
