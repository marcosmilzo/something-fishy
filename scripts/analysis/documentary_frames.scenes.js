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
// ---- one number, nothing else
function number(n, line, small) { return t => { water(t, 1); text(n, W / 2, 640, n.length > 4 ? 380 : 460, { align: "center", weight: 700, color: CORAL, alpha: at(t, 0.2, 0.8) }); text(line, W / 2, 800, 48, { align: "center", weight: 600, alpha: at(t, 1.4) }); text(small, W / 2, 866, 32, { align: "center", color: SOFT, alpha: at(t, 1.9) }); }; }
const fourPercent = number("4%", "One careful move per game. This is all we see.", "Pretend cheaters who ended up among the strangest 1%.");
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

function arrow(move, x, y, size, color, alpha, black = false) {                    // from the middle of one square to the middle of another
  if (alpha <= 0) return; const s = size / 8, spot = n => { const c = n.charCodeAt(0) - 97, r = 8 - +n[1]; return [x + ((black ? 7 - c : c) + 0.5) * s, y + ((black ? 7 - r : r) + 0.5) * s]; };
  const [ax, ay] = spot(move.slice(0, 2)), [bx, by] = spot(move.slice(2, 4)), d = Math.atan2(by - ay, bx - ax), h = s * 0.42;
  X.save(); X.globalAlpha = alpha; X.strokeStyle = X.fillStyle = color; X.lineWidth = s * 0.15; X.beginPath(); X.moveTo(ax, ay); X.lineTo(bx - h * 0.8 * Math.cos(d), by - h * 0.8 * Math.sin(d)); X.stroke();
  X.translate(bx, by); X.rotate(d); X.beginPath(); X.moveTo(0, 0); X.lineTo(-h, -h * 0.55); X.lineTo(-h, h * 0.55); X.fill(); X.restore(); X.globalAlpha = 1;
}
const about = r => `rated about ${Math.round(r / 50) * 50}`;
// ---- 1. two moves: the left one first, the right one waits for the speaker
function twoMoves(t) {
  water(t);
  const rare = DATA.rare, easy = DATA.obvious, n = at(t, 3.2, 1.8), both = at(t, 8.3, 0.6), one = at(t, 10.6, 0.6), dim = 1 - 0.7 * at(t, 12.6, 0.8), you = at(t, 14.6, 0.6), nine = at(t, 16.6, 0.6);
  const title = (s, alpha) => text(s, W / 2, 118, 56, { align: "center", weight: 600, alpha });
  title("The computer’s favourite move.", at(t, 2.2, 0.6) * (1 - both)); title("Two moves. The computer likes both best.", both * (1 - one)); title("One of these two came from a machine.", one * (1 - you));
  text("You: five seconds.", W / 2 - 40, 118, 56, { align: "right", weight: 600, alpha: you }); text("My laptop: more than 40 hours.", W / 2 + 40, 118, 56, { weight: 600, color: SAND, alpha: nine });
  board(easy.fen, 210, 180, 600, { move: easy.played, k: at(t, 1.2, 1.1), color: FISH, alpha: at(t, 0.3) * dim }); text(`a player ${about(easy.rating)}`, 510, 822, 28, { align: "center", color: SOFT, alpha: at(t, 0.6) * dim });
  text(n > 0.99 ? "over 99%" : `${Math.floor(easy.human * n)}%`, 510, 945, 120, { align: "center", weight: 700, color: FISH, alpha: at(t, 3) * dim });
  text("of players at this rating would play it", 510, 1000, 32, { align: "center", color: SOFT, alpha: at(t, 3.6) * dim });
  board(rare.fen, 1110, 180, 600, { move: rare.played, k: at(t, 7.2, 1.1), color: CORAL, alpha: at(t, 6.3) }); text(`a player ${about(rare.rating)}`, 1410, 822, 28, { align: "center", color: SOFT, alpha: at(t, 6.6) });
  text("under 1%", 1410, 945, 120, { align: "center", weight: 700, color: CORAL, alpha: at(t, 9.2) }); text("of players at this rating would play it", 1410, 1000, 32, { align: "center", color: SOFT, alpha: at(t, 9.6) });
}

// ---- the obvious idea: same move as the computer? It accuses everybody
function obviousIdea(t) {
  const intro = 1 - at(t, 2.3, 0.3), d = 1 - 0.88 * at(t, 12.2, 0.4), mid = (s, y, size, o) => text(s, W / 2, y, size, { align: "center", ...o });
  water(t); mid("A phone plays better chess", 440, 84, { weight: 700, alpha: at(t, 0.1) * intro }); mid("than the world champion.", 545, 84, { weight: 700, alpha: at(t, 0.1) * intro });
  mid("How do we catch somebody who gets help?", 690, 48, { color: SOFT, alpha: at(t, 1.3) * intro });
  text("The obvious idea", 130, 116, 72, { weight: 700, alpha: at(t, 2.6, 0.8) * d }); text("Same move as the computer? Then it must be a cheater.", 130, 176, 34, { color: SOFT, alpha: at(t, 4.4, 0.6) * d });
  DATA.easy.forEach((r, i) => {
    const x = 130 + i * 575, a = at(t, 5.2 + i * 0.6, 0.5) * d, s = 7.1 + i * 0.5; board(r.fen, x, 250, 500, { move: r.played, k: at(t, s, 0.8), color: FISH, alpha: a });
    text(`a player ${about(r.rating)}`, x, 792, 28, { color: SOFT, alpha: a }); text(r.says, x, 844, 34, { weight: 700, alpha: at(t, s + 0.4, 0.5) * d }); text("the computer’s move", x, 890, 30, { weight: 600, color: CORAL, alpha: at(t, s + 0.7, 0.5) * d });
    text("over 98% of people play it too", x, 932, 30, { weight: 600, color: FISH, alpha: at(t, 9.5 + i * 0.4, 0.5) * d });
  });
  text("This test accuses nearly everybody.", 130, 1018, 44, { weight: 700, color: SAND, alpha: at(t, 11) * d });
  mid("Would a person like me", 510, 92, { weight: 700, color: SAND, alpha: at(t, 12.5, 0.8) }); mid("have found this move?", 625, 92, { weight: 700, color: SAND, alpha: at(t, 12.5, 0.8) });
}

// ---- 2. what a human model sees
function humanModel(t) {
  water(t);
  const m = DATA.rare, words = DATA.words;
  board(m.fen, 130, 190, 700, { move: t > 6.5 ? m.played : undefined, k: at(t, 6.6, 1), alpha: at(t, 0.1) }); text(`a player ${about(m.rating)}`, 130, 936, 28, { color: SOFT, alpha: at(t, 0.4) });
  arrow(m.usual, 130, 190, 700, FISH, 0.92 * at(t, 2.1, 0.5) * (1 - at(t, 6.4, 0.3))); arrow(m.played, 130, 190, 700, CORAL, 0.92 * at(t, 6.5, 0.4));       // the pawn takes; then the knight
  text("What would a person play here?", 950, 168, 56, { weight: 600, alpha: at(t, 0.4) });
  text("A human model has watched millions of games between people.", 950, 222, 30, { color: SOFT, alpha: at(t, 1) });
  const list = m.people.slice(0, 4);
  list.forEach(([san, p], i) => {
    const y = 330 + i * 116, s = i ? 3 + i * 0.5 : 2, a = at(t, s, 0.6), full = 800;       // the first bar is full before the others come
    text(words[san], 950, y, 34, { alpha: a });
    X.globalAlpha = a; X.fillStyle = "#17424f"; X.fillRect(950, y + 18, full, 26);
    X.fillStyle = FISH; X.fillRect(950, y + 18, full * p / 100 * at(t, s + 0.1, 1.2), 26); X.globalAlpha = 1;
    text(`${Math.round(p)}%`, 950 + full, y, 34, { align: "right", weight: 600, color: FISH, alpha: a });
  });
  const y = 330 + 4 * 116 + 26, a = at(t, 6.6);
  text(words[m.san], 950, y, 34, { color: CORAL, weight: 600, alpha: a });
  X.globalAlpha = a; X.fillStyle = "#17424f"; X.fillRect(950, y + 18, 800, 26); X.fillStyle = CORAL; X.fillRect(950, y + 18, 4, 26); X.globalAlpha = 1;
  text("under 1%", 1750, y, 34, { align: "right", weight: 600, color: CORAL, alpha: at(t, 7.8, 0.6) });
  text("The computer’s choice.", 950, y + 92, 34, { weight: 600, color: SAND, alpha: at(t, 8.8, 0.6) }); text("And the move that was really played.", 950, y + 138, 34, { weight: 600, color: SAND, alpha: at(t, 9.8, 0.6) });
}

// ---- the volunteers: where the games with help come from, and what the colours mean from here on
function volunteers(t) {
  water(t); text("Cheating, with permission", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("To test a detector, you need games where you know the truth.", 130, 176, 34, { color: SOFT, alpha: at(t, 0.7) });
  [["49", "volunteers", ["They agreed to use a computer’s help", "in some of their games, for a study."], 1.6, WHITE], ["every hint", "recorded", ["So we know in which games there was", "help, and at which moves."], 4.4, WHITE], ["250+", "honest players", ["Long-standing Lichess accounts,", "to know what normal looks like."], 7.2, FISH]].forEach(([n, what, lines, s, c], i) => {
    const x = 130 + i * 575, a = at(t, s, 0.6); text(n, x, 430, n.length > 5 ? 92 : 170, { weight: 700, color: c, alpha: a }); text(what, x, 500, 44, { weight: 600, alpha: a }); lines.forEach((l, j) => text(l, x, 566 + j * 42, 29, { color: SOFT, alpha: at(t, s + (i ? 0.6 : 1.4), 0.5) })); });
  const a = at(t, 10.2), b = at(t, 11.4); fish(190, 850 + 5 * Math.sin(NOW), 120, FISH, { t: NOW, id: 1, alpha: a }); text("From here on, every fish is a player.", 290, 862, 36, { weight: 600, alpha: a });
  fish(1080, 850 + 5 * Math.sin(NOW + 1), 120, CORAL, { t: NOW, id: 2, alpha: b }); text("Red means: the player had help.", 1180, 842, 36, { weight: 600, color: CORAL, alpha: b }); text("The kind you plug in.", 1180, 890, 36, { weight: 600, color: CORAL, alpha: at(t, 12.4) });
  text("ChessFraud, Linich et al., KDD 2026, CC BY 4.0. https://doi.org/10.1145/3770855.3817587", 130, 1040, 22, { color: SOFT, alpha: at(t, 2.3, 0.6) });
}

// ---- the heartbeat: one real game, the board next to what every move measures. Three moves are explained, the rest runs.
const SLOW = [5, 10, 13], BEATS = (() => { let t = 1; return DATA.pulse.evidence.map((_, i) => { const from = t; t += SLOW.includes(i) ? 4.2 : i > 13 ? 0.34 : 0.42; return from; }); })();   // when each move begins
const AFTER = BEATS.at(-1) + 0.6, SHOWN = SLOW.map(i => BEATS[i] + 3.9);
function pulse(t) {
  water(t, 1); const d = DATA.pulse, e = d.evidence, h = d.helped, truth = at(t, AFTER + 0.1, 1.3), n = Math.max(0, BEATS.filter(b => b <= t).length - 1), q = t - BEATS[n], slow = SLOW.includes(n), x = 840, w = 960;
  text("One real game, move by move", 130, 116, 64, { weight: 700, alpha: at(t, 0.1) * (1 - truth) }); text("What we could not see", 130, 116, 64, { weight: 700, alpha: truth });
  text("Every move gets one bar.", 130, 174, 34, { color: SOFT, alpha: at(t, 0.4) * (1 - truth) }); text("In the shaded stretch the player really had a computer’s help.", 130, 174, 34, { color: SAND, alpha: truth });
  board(d.fens[n], 130, 240, 620, { move: d.played[n], k: at(q, slow ? 0.4 : 0.05, slow ? 0.8 : 0.2), color: e[n] > 0.3 ? CORAL : FISH, alpha: at(t, 0.3) }); text(`a player ${about(d.rating)}`, 130, 902, 28, { color: SOFT, alpha: at(t, 0.5) });
  const chance = (name, v, y, c, s) => { const a = (slow ? at(q, s, 0.4) : 1) * at(t, 1) * (1 - truth); text(name, x, y, 30, { alpha: a }); X.globalAlpha = a; X.fillStyle = "#17424f"; X.fillRect(x, y + 16, w, 22); X.fillStyle = c; X.fillRect(x, y + 16, Math.max(3, w * v / 100), 22); X.globalAlpha = 1; text(v < 1 ? "under 1%" : `${Math.round(v)}%`, x + w, y, 32, { align: "right", weight: 700, color: c, alpha: a }); };
  text(d.says[n], x, 270, 40, { weight: 700, alpha: at(t, 1) * (1 - truth) }); chance("Would somebody with a computer play this?", d.computer[n], 336, CORAL, 1.2); chance("Would a person of this level play this?", d.person[n], 426, FISH, 1.9);
  if (slow) text(["More like a person. The bar goes down.", "Both would. No bar: this move tells us nothing.", "More like a computer. The bar goes up."][SLOW.indexOf(n)], x, 520, 34, { weight: 700, color: SAND, alpha: at(q, 2.8, 0.4) * (1 - truth) });
  const mid = 770, step = w / e.length, unit = 38, first = h.indexOf(true), last = h.lastIndexOf(true);
  X.globalAlpha = 0.24 * truth; X.fillStyle = SAND; X.fillRect(x + first * step - 2, 545, (last - first + 1) * step * truth, 400); X.globalAlpha = at(t, 0.8); X.fillStyle = DIM; X.fillRect(x, mid - 1, w, 2); X.globalAlpha = 1;
  e.forEach((v, i) => { const from = BEATS[i] + (SLOW.includes(i) ? 2.6 : 0.1), k = at(t, from, SLOW.includes(i) ? 0.5 : 0.2); if (k <= 0) return; const tall = Math.min(5.5, Math.abs(v)) * unit * k; X.fillStyle = v > 0 ? CORAL : FISH; X.fillRect(x + i * step + 3, v > 0 ? mid - tall : mid, step - 6, Math.max(tall, 3)); });
  text(String(last - first + 1), x, 400, 190, { weight: 700, color: SAND, alpha: at(t, AFTER + 1.6) }); text("moves in a row, all with help", x + 290, 398, 40, { weight: 600, alpha: at(t, AFTER + 1.9) });
  text("up: like a computer", x, 985, 26, { color: CORAL, alpha: at(t, 0.8) }); text("down: like a person", x + w, 985, 26, { align: "right", color: FISH, alpha: at(t, 0.8) });
  text("Real game from ChessFraud, picked because it is easy to see. Only positions that are still open are judged.", 130, 1045, 22, { color: SOFT, alpha: at(t, 0.5) });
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
  text("The shoal", 150, 130, 56, { weight: 600, alpha: at(t, 0.1) });
  text("More than 250 honest players. The further right, the more their moves look like a computer’s.", 150, 184, 32, { color: SOFT, alpha: at(t, 0.7) });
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
  text(`All leave the group. ${["None", "One", "Two", "Three", "Four", "Five", "Six"][far] || far} are far off this screen.`, 1190, 836, 28, { color: SOFT, alpha: at(t, 8.6) });
  const line = at(t, 9.7, 0.6) * (1 - at(t, 11.4, 0.6)), lx = place(DATA.crowd.slice().sort((a, b) => b - a)[2]) + 24;       // "So you draw a line"; then it is taken out
  X.globalAlpha = line; X.strokeStyle = SAND; X.lineWidth = 5; X.setLineDash([18, 12]); X.beginPath(); X.moveTo(lx, 250); X.lineTo(lx, 940); X.stroke(); X.setLineDash([]); X.globalAlpha = 1; text("everybody behind it: a cheater?", lx + 24, 276, 32, { color: SAND, weight: 600, alpha: line });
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
    const x0 = 150 + g * 570, k = at(t, 2.4 + g * 1.9, 1.3), order = [...Array(100).keys()].sort((p, q) => noise(p + 100 * g) - noise(q + 100 * g)), caught = new Set(order.slice(0, share));
    let up = 0;
    for (let i = 0; i < 100; i++) {
      const c = i % 10, r = Math.floor(i / 10), x = x0 + 28 + c * 45, y = 560 + r * 29 + 4 * Math.sin(NOW * 1.2 + i);
      if (caught.has(i)) { const u = up++, tx = x0 + 28 + (u % 13) * 34, ty = 440 - Math.floor(u / 13) * 25; fish(mix(x, tx, k), mix(y, ty, k), mix(36, 31, k), k > 0.02 ? CORAL : FISH, { t: NOW, id: i }); }
      else fish(x, y, 36, FISH, { t: NOW, id: i, alpha: mix(0.95, 0.55, k) });
    }
    X.globalAlpha = 0.8 * k; X.strokeStyle = SAND; X.lineWidth = 3; X.beginPath(); X.moveTo(x0, 480); X.quadraticCurveTo(x0 + 235, 512, x0 + 470, 480); X.stroke(); X.globalAlpha = 1;
    text(`${Math.round(share * k)}%`, x0 + 470, 282, 76, { align: "right", weight: 700, color: CORAL, alpha: at(t, 2.4 + g * 1.9) });
    const say = at(t, 1.9 + g * 1.9, 0.4); text(g ? "1" : "2", x0, 282, 96, { weight: 700, alpha: say }); text(g ? "move" : "moves", x0 + 70, 282, 44, { weight: 600, alpha: say });
    text(a, x0, 925, 32, { weight: 600, alpha: say }); text(b, x0, 968, 28, { color: SOFT, alpha: say });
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
  text("The code: written by an AI.", 444, 660, 44, { weight: 600, alpha: at(t, 13.2) }); text("The decisions: not.", 444, 722, 44, { weight: 600, color: SAND, alpha: at(t, 14.4) });
  text("It also counted its own computing time. Several times too high.", 444, 840, 36, { color: SOFT, alpha: at(t, 15.6) });
  fish(line, 450, 90, CORAL, { t: NOW, id: 1, turn: Math.PI / 2 * (1 - at(t, 11.5)) });
  for (let i = 0; i < 40; i++) { const y = ((noise(i) * H - k * 1500 * (0.4 + noise(i + 50))) % H + H) % H; X.globalAlpha = 0.25; X.fillStyle = FISH; X.beginPath(); X.arc(W * noise(i + 20), y, 1.5 + 2 * noise(i + 70), 0, 7); X.fill(); } X.globalAlpha = 1;
}

// ---- 9. the seventeen
function seventeen(t) {
  water(t, 1);
  const dark = at(t, 4.2, 2.2);
  text(dark < 0.5 ? "49 volunteers. We worked with 32." : "17 we kept closed until the end.", W / 2, 130, 56, { align: "center", weight: 600, alpha: at(t, 0.1) * Math.max(0.05, Math.abs(1 - 2 * dark)) });
  text("We opened them once. After that, nothing could be changed.", W / 2, 1000, 36, { align: "center", color: SAND, alpha: at(t, 8.2, 1.4) });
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
  board(m.fen, col[0], 288, 390, { move: m.played, k: at(t, 1.6), alpha: at(t, 1.2) }); text(`a player ${about(m.rating)}`, col[0], 708, 24, { color: SOFT, alpha: at(t, 1.4) });
  const ask = (y, who, says, c, s) => { const a = at(t, s, 0.5); X.globalAlpha = a; X.fillStyle = c; X.fillRect(col[0], y - 30, 6, 74); X.globalAlpha = 1; text(who, col[0] + 24, y, 27, { color: SOFT, alpha: a }); text(says, col[0] + 24, y + 38, 31, { weight: 600, color: c, alpha: a }); };
  ask(766, "Stockfish: with a computer?", "very likely, the best move", CORAL, 3); ask(860, "Allie and Maia-3: a person?", "under 1%", FISH, 4.6);
  text("Divide the two. That is one bar.", col[0], 956, 30, { weight: 600, alpha: at(t, 6.6) });
  lean(636, 500, at(t, 8.6)); const g = at(t, 9.2); X.globalAlpha = g; X.fillStyle = DIM; X.fillRect(col[1], 520, w, 2); X.globalAlpha = 1; bars(DATA.pulse.evidence, col[1], 520, w, 34, g, at(t, 9.6, 2.6));
  text("up: like a computer", col[1], 304, 26, { color: CORAL, alpha: g }); text("down: like a person", col[1], 750, 26, { color: FISH, alpha: g });
  text("Add up the bars, in order.", col[1], 850, 31, { weight: 600, alpha: at(t, 12.2) }); text("Help often comes in rows, so the", col[1], 902, 28, { color: SOFT, alpha: at(t, 12.8) }); text("bars next to each other matter.", col[1], 940, 28, { color: SOFT, alpha: at(t, 12.8) });
  lean(1246, 500, at(t, 14.6));
  DATA.games.forEach((e, i) => { const x = col[2] + (i % 3) * 170, y = 350 + Math.floor(i / 3) * 100, a = at(t, 15.4 + i * 0.12, 0.4); X.globalAlpha = a; X.fillStyle = "#123b47"; X.fillRect(x, y - 44, 156, 88); X.globalAlpha = 1; bars(e, x + 8, y, 140, 7.5, a); });
  text("10 to 25 games, one number.", col[2], 750, 31, { weight: 600, alpha: at(t, 17.6) });
  for (let i = 0; i < 9; i++) fish(col[2] + 26 + i * 55, 812 + 5 * Math.sin(NOW * 1.2 + i), 44, FISH, { t: NOW, id: i, alpha: at(t, 19.4 + i * 0.05) });
  text("Of more than 250 honest players,", col[2], 900, 30, { weight: 600, color: SAND, alpha: at(t, 19.6) }); text("how many score higher?", col[2], 940, 30, { weight: 600, color: SAND, alpha: at(t, 19.6) });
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
function quiet(t, title, line) { water(t, 0.8); text(title, W / 2, 500, 92, { align: "center", weight: 700, alpha: at(t, 0.2) }); text(line, W / 2, 580, 38, { align: "center", color: SOFT, alpha: at(t, 1.4) }); fish(W / 2 + 60 * Math.sin(NOW * 0.4), 760, 90, FISH, { t: NOW, id: 3, alpha: at(t, 0.6, 0.6) }); }
function night(t) { quiet(t, "The night before", "Seven problems found in our own work. Then we closed it."); }
const noVerdict = t => quiet(t, "No verdict", "The program says how unusual somebody is. People decide the rest."), stillHere = t => quiet(t, "Two known methods", "We were not the first ones to try this."), notMade = t => quiet(t, "The ideas that did not make it", "Each one had a good reason.");
// ---- before the doors: what counts as a success, written down first (docs/detector-design.md)
function rules(t) {
  water(t, 0.8); text("Written down before", 110, 120, 62, { weight: 700, alpha: at(t, 0.1) }); text("One game with help, one without. Which one is which?", 110, 178, 34, { color: SOFT, alpha: at(t, 1) });
  [["88 of 100", "right, on the 32 players we knew", 2.1, FISH], ["78 or more", "needed on the 17: at most 10 points less", 3.1, SAND], ["At most 1", "set of honest games may end up at the top", 4.1, SAND]].forEach(([big, says, s, c], i) => { const y = 370 + i * 190, a = at(t, s, 0.5); text(big, 110, y, 110, { weight: 700, color: c, alpha: a }); text(says, 760, y - 12, 42, { weight: 600, alpha: a }); });
  text("We look at them only once.", 110, 980, 46, { weight: 700, color: SAND, alpha: at(t, 5.1, 0.6) });
}
// ---- after the doors: the result, one number at a time (data/analysis/final_test/locked.txt)
function result(t) {
  water(t, 0.8); const each = 5, n = Math.min(3, Math.floor(t / each)), q = t - n * each;
  text("Seventeen people it had never seen", 110, 120, 54, { weight: 700, alpha: at(t, 0.1) });
  const says = [["87%", "of the time, it picks the game with help", "One game with help, one without. On the 32 we knew: 88%. A coin: 50%. We had asked for 78% or more.", FISH],
    ["7 of 7", "sets of games with help ended up at the very top", "A set: 10 to 25 games of one person. The top: at most 3 of more than 250 honest players look stranger.", FISH],
    ["1 of 8", "sets of honest games ended up there too", "We had allowed one. Two would have been a fail.", CORAL]];
  if (n === 1 || n === 2) text(n === 1 ? "7 people had enough games with help to judge them." : "8 people had enough honest games.", W / 2, 250, 44, { align: "center", weight: 600, alpha: at(q, 0.05, 0.3) });
  if (n < 3) { const [big, line, small, c] = says[n]; text(big, W / 2, 610, 380, { align: "center", weight: 700, color: c, alpha: at(q, 0.4, 0.8) }); text(line, W / 2, 760, 50, { align: "center", weight: 600, alpha: at(q, 1.1, 0.7) }); text(small, W / 2, 826, 31, { align: "center", color: SOFT, alpha: at(q, 1.9) }); }
  else { says.forEach(([big, line, , c], i) => { text(big, 640, 340 + i * 160, 110, { align: "right", weight: 700, color: c, alpha: at(q, 0.2 + i * 0.3) }); text(line, 710, 326 + i * 160, 40, { alpha: at(q, 0.2 + i * 0.3) }); }); text("Passed. With nothing to spare on the honest side.", W / 2, 860, 54, { align: "center", weight: 700, color: SAND, alpha: at(q, 1.6) }); text("17 people who were asked to cheat. Not a proof against everyone.", W / 2, 940, 36, { align: "center", color: SOFT, alpha: at(q, 3) }); }
  text("125 games with help, 151 without. With so few players, the 87% could also be 80 or 93.", 110, 1040, 22, { color: SOFT, alpha: at(t, 1) });
}
// ---- where we were wrong: one real game each, chosen by rule (documentary_wrong.py)
function mistake(d, title, line, facts, end) { return t => {
  water(t, 0.5); text(title, 110, 120, 60, { weight: 700, alpha: at(t, 0.1) }); text(line, 110, 174, 32, { color: SOFT, alpha: at(t, 0.6) });
  board(d.fen, 110, 230, 560, { move: d.played, k: at(t, 2), alpha: at(t, 1), color: d.helped[d.at] ? CORAL : FISH }); text(`a player ${about(d.rating)}`, 110, 830, 26, { color: SOFT, alpha: at(t, 1.2) });
  text(d.says, 110, 884, 36, { weight: 700, alpha: at(t, 2.2) }); text(`${Math.round(d.person)}% of people at this level would play it`, 110, 930, 30, { weight: 600, color: FISH, alpha: at(t, 2.6) });
  const x = 760, w = 1050, s = w / d.evidence.length, y = 470, a = at(t, 4.6);
  d.helped.forEach((h, i) => { if (h) { X.globalAlpha = 0.22 * at(t, 6.4); X.fillStyle = SAND; X.fillRect(x + i * s, 270, s, 370); } }); X.globalAlpha = a; X.fillStyle = DIM; X.fillRect(x, y, w, 2); X.globalAlpha = 1;
  bars(d.evidence, x, y, w, 34, a, at(t, 4.8, 1.6)); text("up: like a computer", x, 254, 26, { color: CORAL, alpha: a }); text("down: like a person", x + w, 676, 26, { color: FISH, align: "right", alpha: a });
  if (d.helped.some(h => h)) text("shaded: really had help", x, 676, 26, { color: SAND, alpha: at(t, 6.6) });
  facts.forEach((f, i) => text(f, x, 772 + i * 54, 36, { weight: 600, alpha: at(t, 6.8 + i * 0.6, 0.5) })); text(end, x, 930, 38, { weight: 700, color: SAND, alpha: at(t, 9.4) });
  text("Real game from the final test, ChessFraud (CC BY 4.0). Chosen by a rule fixed before: the program’s largest mistake of this kind.", 110, 1040, 22, { color: SOFT, alpha: at(t, 1) });
}; }
const missed = mistake(DATA.cases.missed, "The help we did not see", "Of all the games with help, this one looked the most normal.", ["27 moves with help.", "19 of them are what most people would play anyway."], "Help with moves anybody finds leaves no trace."),
  honestGame = mistake(DATA.cases.accused, "The honest game that looked like help", "No help was recorded in this game. Not in a single move.", ["40 of 49 moves: the computer’s first choice.", "Not one of our honest players looks stranger."], "Sometimes, people are just good. Imagine it was yours.");
function honestPlayer(t) {
  water(t, 0.5); const d = DATA.cases.set; text("Honest games, at the very top", 110, 120, 60, { weight: 700, alpha: at(t, 0.1) }); text(`A volunteer ${about(d.rating)}. 19 games, all without help.`, 110, 174, 32, { color: SOFT, alpha: at(t, 0.6) });
  d.games.forEach((e, i) => { const x = 110 + (i % 5) * 344, y = 300 + Math.floor(i / 5) * 160, a = at(t, 1 + i * 0.1, 0.4), hot = d.strange[i] ? at(t, 4.8) : 0; X.globalAlpha = a; X.fillStyle = "#123b47"; X.fillRect(x, y - 68, 324, 142); if (hot) { X.globalAlpha = hot; X.strokeStyle = SAND; X.lineWidth = 5; X.strokeRect(x, y - 68, 324, 142); } X.globalAlpha = 1; const wide = Math.min(296, e.length * 40); bars(e, x + 162 - wide / 2, y, wide, 12, a); });
  text("16 look normal. 3 do not.", 110, 920, 42, { weight: 700, alpha: at(t, 5) }); text("Three strange games are enough to lift the whole player to the top.", 110, 976, 36, { weight: 600, color: SAND, alpha: at(t, 7.4) });
  text("Real games from the final test, ChessFraud (CC BY 4.0).", 110, 1040, 22, { color: SOFT, alpha: at(t, 1) });
}
// ---- the last lines, and the credits
function ending(t) {
  water(t); text("So you can catch a chess cheater with a laptop?", W / 2, 330, 62, { align: "center", weight: 700, alpha: at(t, 0.2) }); text("Sometimes. The loud ones.", W / 2, 450, 52, { align: "center", weight: 600, color: CORAL, alpha: at(t, 2.2) });
  text("The program can tell you where to look.", W / 2, 640, 46, { align: "center", weight: 600, alpha: at(t, 4.4) }); text("It can’t tell you who cheated.", W / 2, 720, 46, { align: "center", weight: 600, color: SAND, alpha: at(t, 6.6) });
  for (let i = 0; i < 9; i++) fish(330 + i * 160 + 14 * Math.sin(NOW * 0.5 + i), 900 + 24 * Math.sin(NOW * 0.8 + i * 1.9), 80, i === 6 ? CORAL : FISH, { t: NOW, id: i, alpha: at(t, 0.6 + i * 0.1) });
}
const CREDITS = [["Games with help", "ChessFraud, Linich et al., KDD 2026, CC BY 4.0. Selected and analysed by us."], ["", "doi.org/10.1145/3770855.3817587, creativecommons.org/licenses/by/4.0"], ["Volunteers", "49 people who agreed to take part. Thank you."], ["Honest games", "Lichess open database, CC0"],
  ["Human models", "Allie, © 2026 Yiming Zhang, MIT. Maia-3, CSSLab, University of Toronto, AGPL-3.0."], ["Engine", "Stockfish, GPL-3.0, stockfishchess.org"], ["Tournament games", "Lumbra’s Gigabase, Michael Jansen, CC BY-NC 4.0"],
  ["Chess pieces", "Colin M.L. Burnett (Cburnett), BSD licence"], ["Code", "written with Claude, an AI"], ["", "Not made with or approved by Chess.com or Lichess."]];
function credits(t) { water(t, 0.8); text("Credits", 110, 150, 72, { weight: 700, alpha: at(t, 0.1) }); CREDITS.forEach(([who, what], i) => { const y = 260 + i * 84, a = at(t, 0.5 + i * 0.25); text(who, 110, y, 30, { weight: 600, color: SAND, alpha: a }); text(what, 430, y, 30, { alpha: a }); }); }

// ---- 11. chapter 4: four times we nearly believed ourselves, and the honest player who pays for it
function traps(t) {
  water(t, 0.4); if (t < 0) { text("The first results were too good.", W / 2, 540, 84, { align: "center", weight: 700, alpha: at(t, -1.9, 0.6) * (1 - at(t, -0.3, 0.25)) }); return; }       // before "One"
  const each = 7, n = Math.min(4, Math.floor(t / each)), q = t - n * each;
  const [title, line, last] = [["Robots among the humans", "Some of our honest players were computer programs.", "Check who is normal, before you look for strange."], ["A stupid pretend cheater", "It played moves no person would think of.", "A fantastic result is a reason to doubt yourself."],
    ["The same computer on both sides", "Like writing the exam and grading yourself.", "Later, with another engine: 3 to 4 points less on average."], ["The best players are better than we thought", "Both human models expected too little of them, from 2400 up.", "Uncorrected, honest masters would have looked suspicious."],
    ["A strong player on a new account", "Honest. Just much better than the number says.", "After 50 games, about half of them looked like cheaters."]][n];
  text(n < 4 ? `Trap ${n + 1}` : "And this one stays", 150, 120, 34, { color: SAND, weight: 600, alpha: at(q, 0.1) }); text(title, 150, 190, 62, { weight: 700, alpha: at(q, 0.2) }); if (n === 1) text("An honest game, with some computer moves mixed in.", 150, 244, 34, { color: SOFT, alpha: at(q, 0.6, 0.5) * (1 - at(q, 2, 0.15)) }); text(line, 150, 244, 34, { color: SOFT, alpha: n === 1 ? at(q, 2.15, 0.6) : at(q, 0.8) }); text(last, 150, 980, 40, { weight: 600, color: SAND, alpha: at(q, n === 2 ? 3.4 : 4.6) });
  if (n === 0) for (let j = 0; j < 15; j++) {
    const x = 330 + (j % 5) * 315 + 12 * Math.sin(NOW + j), y = 400 + Math.floor(j / 5) * 190 + 8 * Math.sin(NOW * 1.3 + j * 2), toy = j === 7 || j === 3 || j === 11, k = toy ? at(q, 2.6, 0.6) : 0; fish(x, y, 170, toy && k > 0.5 ? DIM : FISH, { t: toy && k > 0.5 ? 0 : NOW, id: j, alpha: at(q, 0.4 + j * 0.06) });
    if (k > 0) { X.save(); X.globalAlpha = k; X.translate(x + 2, y - 14); X.fillStyle = SAND; X.fillRect(-4, -46, 8, 48); X.translate(0, -58); X.scale(Math.cos(NOW * 5), 1); X.strokeStyle = SAND; X.lineWidth = 8; for (const d of [-15, 15]) { X.beginPath(); X.arc(d, 0, 13, 0, 7); X.stroke(); } X.restore(); X.globalAlpha = 1; } }
  if (n === 1 || n === 2) { const old = at(q, 1.2, 0.5) * (1 - at(q, 3.0, 0.4)), now = at(q, 3.4, 0.5);                                           // one number at a time
    text(n === 1 ? "98%" : "95%", W / 2, 660, 330, { align: "center", weight: 700, alpha: old }); text(n === 1 ? "caught, with the stupid one" : "caught, with the same analysis on both sides", W / 2, 760, 40, { align: "center", color: SOFT, alpha: old });
    text(n === 1 ? "29–49%" : "25%", W / 2, 660, 330, { align: "center", weight: 700, color: CORAL, alpha: now }); text(n === 1 ? "when it behaves like the volunteers" : "caught, with a slightly different analysis", W / 2, 760, 40, { align: "center", color: SOFT, alpha: now }); }
  if (n === 3) [["Allie", 5], ["Maia-3", 9]].forEach(([who, more], j) => { const y = 430 + j * 230, k = at(q, 1.4 + j * 0.8, 0.9); text(who, 150, y, 40, { weight: 600, alpha: k }); X.globalAlpha = k; X.fillStyle = DIM; X.fillRect(150, y + 24, 1200 * k, 60); X.fillStyle = CORAL; X.fillRect(150 + 1200 * k, y + 24, 1200 * more / 100 * at(q, 2.8), 60); X.globalAlpha = 1; text("best moves the model expected", 174, y + 66, 32, { alpha: k }); text(`+${more}% really found`, 1350 + 12 * more + 24, y + 68, 44, { weight: 700, color: CORAL, alpha: at(q, 3) }); });
  if (n === 4) { fish(760, 590, 700, FISH, { t: NOW * 0.6, id: 2, alpha: at(q, 0.4) }); const a = at(q, 1.6); X.globalAlpha = a; X.fillStyle = SAND; X.fillRect(1330, 460, 340, 100); X.globalAlpha = 1; text("rating: 2000", 1500, 525, 42, { weight: 700, color: INK, align: "center", alpha: a }); text("plays like 2400", 1500, 625, 38, { weight: 600, color: SAND, align: "center", alpha: at(q, 2.6) }); }
}

// ---- 12. chapter 6: why there is no alarm line
function tinyError(t) {
  water(t, 0.3); text("A tiny error is not tiny", 150, 130, 62, { weight: 700, alpha: at(t, 0.1) }); text("Imagine a site with 29 million players, and a program that is wrong about 1 honest player in 10,000.", 150, 190, 33, { color: SOFT, alpha: at(t, 0.8) });
  const shown = Math.floor(2900 * at(t, 2.6, 5)); for (let i = 0; i < shown; i++) { X.fillStyle = i % 7 ? FISH : SOFT; X.beginPath(); X.arc(160 + (i % 100) * 16.1, 260 + Math.floor(i / 100) * 16.1, 5, 0, 7); X.fill(); }
  text("Every dot is an honest person.", 150, 850, 46, { weight: 600, alpha: at(t, 5) });
  X.globalAlpha = 0.84 * at(t, 8.05, 0.5); X.fillStyle = DEEP; X.fillRect(0, 0, W, H); X.globalAlpha = 1;                        // the dots stay, greyed out behind the number
  text("2,900", W / 2, 640, 380, { align: "center", weight: 700, color: CORAL, alpha: at(t, 8.2, 0.6) }); text("honest people, wrongly accused", W / 2, 800, 48, { align: "center", weight: 600, alpha: at(t, 9.2) }); text("An example, not a statement about any real site.", W / 2, 866, 32, { align: "center", color: SOFT, alpha: at(t, 9.7) });
}

return { fish, text, ready: Object.values(PIECES), scenes: { twoMoves, obviousIdea, humanModel, volunteers, detector, pulse, shoal: shoalScene, nets, fourPercent, depth, seventeen, traps, tinyError, tested, open: openQuestions, night, noVerdict, stillHere, notMade, rules, result, missed, honestGame, honestPlayer, ending, credits }, beats: { shown: SHOWN, after: AFTER } };
