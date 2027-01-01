// Scenes of the documentary, part 2: the papers, the two known methods, the critical moment. Drawn by documentary_film.py; W, H, X and NOW come from there.
const DATA = /*DATA*/null;
const PALE = "#e0fff6", INK = "#08222b", FISH = "#a9d8cf", DIM = "#4f8088", CORAL = "#ff7a59", SAND = "#f3c677", WHITE = "#eef7f4", SOFT = "#9cc2bf", PANEL = "#123b47";
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), ease = v => { v = clamp(v); return v * v * (3 - 2 * v); }, at = (t, s, d = 1) => ease((t - s) / d), mix = (a, b, k) => a + (b - a) * k;
const SANS = '"Avenir Next", Avenir, "Segoe UI", sans-serif';
function text(s, x, y, size, { color = WHITE, weight = 500, align = "left", alpha = 1, face = SANS } = {}) { if (alpha <= 0) return 0; X.globalAlpha = alpha; X.fillStyle = color; X.textAlign = align; X.font = `${weight} ${size}px ${face}`; X.fillText(s, x, y); X.globalAlpha = 1; return X.measureText(s).width; }
function box(x, y, w, h, color, alpha = 1) { X.globalAlpha = alpha; X.fillStyle = color; X.fillRect(x, y, w, h); X.globalAlpha = 1; }
function water() { const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#12495a"); g.addColorStop(0.55, INK); g.addColorStop(1, "#04161c"); X.fillStyle = g; X.fillRect(-W, -H, 3 * W, 3 * H); }
const PIECES = {};
for (const [k, b] of Object.entries(DATA.pieces)) { const im = new Image(); im.src = "data:image/svg+xml;base64," + b; PIECES[k] = im; }
const spot = (q, black) => { const c = q.charCodeAt(0) - 97, r = 8 - +q[1]; return black ? [7 - c, 7 - r] : [c, r]; };
function board(fen, x, y, size, alpha = 1) {
  const s = size / 8, [rows, turn] = fen.split(" "), black = turn === "b"; X.globalAlpha = alpha;
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) { X.fillStyle = (r + c) % 2 ? "#3a6672" : "#7fa3a3"; X.fillRect(x + c * s, y + r * s, s, s); }
  rows.split("/").forEach((row, r) => { let c = 0; for (const ch of row) { if (+ch) { c += +ch; continue; } const a = black ? 7 - c : c, b = black ? 7 - r : r; X.drawImage(PIECES[ch], x + a * s, y + b * s, s, s); c++; } });
  X.globalAlpha = 1;
}
function arrow(move, black, x, y, size, color, alpha, wide = 1) {
  if (alpha <= 0.02) return; const s = size / 8, mid = q => { const [c, r] = spot(q, black); return [x + (c + 0.5) * s, y + (r + 0.5) * s]; }, a = mid(move), b = mid(move.slice(2)), len = Math.hypot(b[0] - a[0], b[1] - a[1]), e = s * mix(0.02, 0.042, Math.min(1, wide)), g = s * mix(0.2, 0.3, Math.min(1, wide)), f = g * 0.47;
  X.save(); X.globalAlpha = alpha; X.translate(...a); X.rotate(Math.atan2(b[1] - a[1], b[0] - a[0])); X.fillStyle = color === FISH ? PALE : color;
  X.beginPath(); X.moveTo(0.2 * s, -e); X.lineTo(len - g * 0.87, -e); X.lineTo(len - g, -f); X.lineTo(len, 0); X.lineTo(len - g, f); X.lineTo(len - g * 0.87, e); X.lineTo(0.2 * s, e); X.arc(0.2 * s, 0, e, Math.PI / 2, Math.PI * 1.5); X.fill(); X.restore();
}
function bar(name, p, x, y, w, color, alpha, k = 1) { text(name, x, y, 34, { alpha, color: color === CORAL ? CORAL : WHITE }); box(x, y + 18, w, 24, "#17424f", alpha); box(x, y + 18, Math.max(3, w * p / 100 * k), 24, color, alpha); text(p < 1 ? "under 1%" : `${Math.round(p)}%`, x + w, y, 34, { align: "right", weight: 600, color, alpha }); }
const NAMES = { N: "Knight", B: "Bishop", R: "Rook", Q: "Queen", K: "King" };
const words = san => { if (san.startsWith("O-O-O")) return "Castles long"; if (san.startsWith("O-O")) return "Castles"; const m = san.replace(/[+#]/g, ""); return `${NAMES[m[0]] || "Pawn"} ${m.includes("x") ? "takes on" : "to"} ${m.match(/[a-h][1-8]/g).pop()}`; };

// ---- 1. the two papers surface
function paper(x, y, tilt, alpha, t, start, p) {
  if (alpha <= 0) return; X.save(); X.translate(x, y); X.rotate(tilt); X.globalAlpha = alpha;
  X.fillStyle = "rgba(2,14,18,.45)"; X.fillRect(-318, -372, 660, 770); X.fillStyle = PANEL; X.fillRect(-330, -385, 660, 770);
  p.title.forEach((s, i) => text(s, 0, -290 + i * 46, 38, { color: WHITE, weight: 700, align: "center", face: SANS, alpha }));
  p.who.forEach((s, i) => text(s, 0, -178 + i * 30, 21, { color: SOFT, align: "center", face: SANS, alpha }));
  for (let c = 0; c < 2; c++) for (let i = 0; i < 15; i++) box(-280 + c * 290, -92 + i * 27, i % 7 === 6 ? 160 : 270, 7, "#2c5660", alpha);       // the text itself is only hinted at
  const k = at(t, start, 1); box(-330, 48, 660 * k, 176, p.color, alpha * 0.96);
  p.idea.forEach((s, i) => text(s, 0, 112 + i * 50, 36, { color: INK, weight: 700, align: "center", alpha: alpha * at(t, start + 0.6, 0.6) }));
  text(p.where, 0, 345, 23, { color: SOFT, align: "center", face: SANS, alpha }); X.restore(); X.globalAlpha = 1;
}
function papers(t) {
  water(); text("Two machines that learned to be human", W / 2, 116, 56, { align: "center", weight: 700, alpha: at(t, 0.1) });
  const a = at(t, 0.6, 1.6), b = at(t, 1.8, 1.6);
  paper(530, mix(1500, 600, a) + 7 * Math.sin(NOW * 0.9), -0.035 + 0.006 * Math.sin(NOW * 0.7), a, t, 4, { title: ["Human-Aligned Chess", "With a Bit of Search"], who: ["Zhang, Jacob, Lai, Fried, Ippolito"], idea: ["Allie reads a game", "the way we read a sentence"], where: "ICLR 2025", color: FISH });
  paper(1390, mix(1500, 600, b) + 7 * Math.sin(NOW * 0.8 + 2), 0.03 + 0.006 * Math.sin(NOW * 0.6 + 1), b, t, 6, { title: ["Chessformer: A Unified", "Architecture for Chess Modeling"], who: ["Monroe, Eilender, Chalmers, Tang, Anderson"], idea: ["Maia-3 looks at 64 squares", "and at how good you are"], where: "ICLR 2026", color: SAND });
  foot(ALLIE, 1024); foot(MAIA);
}

// ---- nerd corner: formulas on a panel in the colours of the water, code in a terminal, the reference at the foot
const MONO = 'Menlo, "SF Mono", Consolas, monospace';
function math(parts, x, y, size, alpha, shown = 99) {                              // [text, "i" italic | "" plain | "_" below | "^" above, group]
  for (const [w, how = "", group = 0] of parts) { const small = how === "_" || how === "^"; const dy = how === "_" ? size * 0.22 : how === "^" ? -size * 0.38 : 0;
    x += text(w, x, y + dy, small ? size * 0.62 : size, { face: SANS, weight: how === "" ? 500 : "italic 500", color: WHITE, alpha: alpha * (group <= shown ? 1 : 0.18) || 0.001 }); }
  return x;
}
function strip(x, y, w, h, alpha) { box(x, y, w, h, PANEL, alpha); box(x, y, 6, h, SAND, alpha); }
const about = r => `rated about ${Math.round(r / 50) * 50}`;
function terminal(x, y, w, title, lines, t, start, size = 21, speed = 55) {
  const a = at(t, start, 0.4), h = 58 + lines.length * size * 1.55; if (a <= 0) return;
  box(x, y, w, h, "#000000", a); box(x, y, w, 34, "#1c1c1c", a); ["#ff5f57", "#febc2e", "#28c840"].forEach((c, i) => { X.globalAlpha = a; X.fillStyle = c; X.beginPath(); X.arc(x + 20 + i * 21, y + 17, 6, 0, 7); X.fill(); X.globalAlpha = 1; });
  text(title, x + 92, y + 23, 16, { face: MONO, color: "#9a9a9a", alpha: a });
  let left = Math.floor((t - start - 0.4) * speed);
  lines.forEach((line, i) => { const said = line.slice(0, Math.max(0, left)), wide = text(said, x + 20, y + 40 + (i + 0.85) * size * 1.55, size, { face: MONO, color: line.trim().startsWith("#") ? "#7d8b8b" : "#e8f5ee", alpha: a }); if (left > 0 && left < line.length) box(x + 22 + wide, y + 40 + (i + 0.15) * size * 1.55, 11, size, "#e8f5ee", a); left -= line.length; });
}
const ALLIE = "Zhang, Y., Jacob, A. P., Lai, V., Fried, D., & Ippolito, D. (2025). Human-Aligned Chess With a Bit of Search. ICLR 2025. arXiv:2410.03893. https://doi.org/10.48550/arXiv.2410.03893";
const MAIA = "Monroe, D., Eilender, G., Chalmers, P., Tang, Z., & Anderson, A. (2026). Chessformer: A Unified Architecture for Chess Modeling. ICLR 2026. arXiv:2605.19091. https://doi.org/10.48550/arXiv.2605.19091";
function foot(line, y = 1056) { X.font = `500 20px ${SANS}`; const size = Math.min(20, 20 * 1660 / X.measureText(line).width); text(line, 130, y, size, { face: SANS, color: SOFT }); }

// ---- 2. Allie: guess the next word
function allie(t) {
  water(); const s = DATA.sentence, x = 130, B = [1270, 160, 520];
  text("Allie", x, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("A chatbot guesses the next word. Allie guesses the next move.", x + 210, 112, 36, { color: SOFT, alpha: at(t, 0.5) });
  let q = x; X.font = `500 42px ${SANS}`;
  ["The", "cat", "sat", "on", "the"].forEach((w, i) => { q += text(w, q, 204, 42, { face: SANS, color: WHITE, alpha: at(t, 1.2 + i * 0.25, 0.3) || 0.001 }) + 16; });
  text("mat?", q, 204, 42, { face: SANS, color: SAND, weight: 700, alpha: at(t, 3, 0.6) }); box(q, 216, 92, 4, SAND, at(t, 2.6, 0.3));
  const start = 4.2, each = 0.25; let cx = x, cy = 256;                             // the game as a sentence
  s.words.forEach((w, i) => { const a = at(t, start + i * each, 0.3), wide = 26 + w.length * 21; if (cx + wide > 1180) { cx = x; cy += 72; } box(cx, cy, wide, 58, i % 2 ? "#17424f" : "#c4ded8", a); text(w, cx + wide / 2, cy + 40, 31, { align: "center", weight: 600, color: i % 2 ? WHITE : INK, alpha: a }); cx += wide + 10; });
  const end = start + s.words.length * each, a = at(t, end + 0.2, 0.4); if (cx + 90 > 1180) { cx = x; cy += 72; }
  X.globalAlpha = a; X.strokeStyle = SAND; X.lineWidth = 5; X.strokeRect(cx + 3, cy + 3, 84, 52); X.globalAlpha = 1; text("?", cx + 45, cy + 41, 36, { align: "center", weight: 700, color: SAND, alpha: a });
  s.next.forEach(([san, , p], i) => bar(words(san), p, x, 462 + i * 80, 1050, FISH, at(t, end + 0.9 + i * 0.35, 0.5), at(t, end + 1.1 + i * 0.35, 1)));
  board(s.fen, ...B, at(t, end - 0.6)); text(`a player ${about(s.rating)}`, B[0], 722, 26, { color: SOFT, alpha: at(t, end - 0.4) }); s.next.forEach(([, m, p], i) => arrow(m, s.fen.split(" ")[1] === "b", ...B, FISH, at(t, end + 1.1 + i * 0.35) * 0.92, 0.35 + p / 45));
  const n = end + 3.6, step = t < n + 2 ? 1 : t < n + 3.6 ? 2 : 3, f = at(t, n, 0.6), m = (w, how, g) => [w, how, g];
  strip(x, 800, 930, 150, f);
  math([m("−log p", "i", 1), m("θ", "_", 1), m("(m", "i", 1), m("i", "_", 1), m(" | m", "i", 1), m("<i", "_", 1), m(")", "i", 1), m("  +  (t", "i", 2), m("θ", "_", 2), m("(m", "i", 2), m("<i", "_", 2), m(") − t", "i", 2), m("i", "_", 2), m(")", "i", 2), m("2", "^", 2), m("  +  (v", "i", 3), m("θ", "_", 3), m("(m", "i", 3), m("<i", "_", 3), m(") − v)", "i", 3), m("2", "^", 3)], x + 30, 866, 35, f, step);
  [["guess the move", 1, 40], ["guess the thinking time", 2, 330], ["guess the result", 3, 655]].forEach(([w, g, dx]) => text(w, x + dx, 922, 25, { color: SAND, weight: 700, alpha: f * (g <= step ? 1 : 0.001) }));
  terminal(1090, 796, 700, "allie/lichess/reference.py   MIT, © 2026 Yiming Zhang", ["# one look at the game, three answers", "lp, wdl, time = (z[..., s].log_softmax(-1)", "    for s in (MOVE, WDL, TIME))"], t, n + 4.4);
  text("The first Allie learned this from 91 million games between people.", x, 1000, 28, { color: SAND, alpha: at(t, end + 0.9, 0.5) }); text("2:00 left is not 0:05 left.", B[0], 770, 38, { weight: 700, color: SAND, alpha: at(t, n + 5.9, 0.6) }); foot(ALLIE);
}

// ---- 3. Maia-3: what a square looks at, and the level
function maia(t) {
  water(); const d = DATA.dial, L = DATA.look, x = 130, y = 170, z = 650, s = z / 8, black = d.fen.split(" ")[1] === "b", phase = at(t, 13, 0.8), one = at(t, 1.2) * (1 - phase), R = 870, wide = 920;
  text("Maia-3", x, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text(t < 13.4 ? "Before it guesses, every square asks: which others matter to me?" : "The same board, seen by a beginner or by a master.", x + 290, 112, 36, { color: SOFT, alpha: at(t, 0.5) * Math.max(0.02, Math.abs(1 - 2 * phase)) });
  board(d.fen, x, y, z, at(t, 0.5)); text("asked about a player rated 1600", x, 848, 22, { color: SOFT, alpha: one });
  if (one > 0) {                                                                   // the real attention, as light on the squares
    const n = L.from.length, turn = clamp((t - 1.8) / 10.4) * n, i = Math.min(n - 1, Math.floor(turn)), f = turn - i, k = one * ease(f / 0.12) * (i === n - 1 ? 1 : 1 - ease((f - 0.9) / 0.1)), who = L.from[i], most = Math.max(...Object.entries(who.weights).filter(([q]) => q !== who.square).map(([, w]) => w));
    for (const [q, w] of Object.entries(who.weights)) { const [c, r] = spot(q, black); if (q === who.square) continue; X.globalAlpha = k * 0.74 * (1 - Math.min(1, w / most)); X.fillStyle = "#04161c"; X.fillRect(x + c * s, y + r * s, s, s); X.globalAlpha = k * 0.55 * (w / most) ** 2; X.fillStyle = SAND; X.fillRect(x + c * s, y + r * s, s, s); }
    const [c, r] = spot(who.square, black); X.globalAlpha = k; X.strokeStyle = SAND; X.lineWidth = 7; X.strokeRect(x + c * s + 4, y + r * s + 4, s - 8, s - 8); X.globalAlpha = 1;
    text(`What matters to the ${who.piece}?`, R, 262, 54, { weight: 700, alpha: k || 0.001 });
    text("Bright squares matter most, dark ones hardly at all.", R, 322, 30, { color: SOFT, alpha: one }); text(`Maia-3’s own numbers, averaged over its ${L.layers} layers.`, R, 364, 30, { color: SOFT, alpha: one });
    const f1 = at(t, 4.5) * (1 - phase), hot = at(t, 6.5);
    strip(R, 440, wide, 210, f1);
    const q = math([["attention  =  softmax"], ["( "], ["Q K", "i"], ["⊤", "^"], [" / √d", "i"], ["  +  "]], R + 36, 528, 42, f1); box(q - 6, 490, 40, 52, CORAL, f1 * 0.45 * hot); math([["B", "i"], [" ) "], ["V", "i"]], q, 528, 42, f1);
    text("which squares fit together", R + 310, 612, 24, { color: SAND, weight: 700, alpha: f1 }); text("the paper’s idea", q - 60, 612, 24, { color: SAND, weight: 700, alpha: f1 * hot });
    text("B is worked out anew for every board: a file, a diagonal,", R, 712, 30, { color: SOFT, alpha: f1 * hot }); text("a knight’s jump can matter here and not there.", R, 754, 30, { color: SOFT, alpha: f1 * hot });
  }
  terminal(x, 862, 860, "maia3/models.py   CSSLab, AGPL-3.0", t < 13.4 ? ["# B: one number for every pair of squares, 64 x 64", 'b = torch.einsum("bhi,oi->bho", y, self.gab_weight)', "return b.view(B, self.num_heads, 64, 64)"] : ["# every square is told both ratings", "embs = torch.cat([tokens, self_elo_embs,", "                  oppo_elo_embs], dim=-1)"], t < 13.4 ? t : t - 13.4, t < 13.4 ? 7.5 : 1.2);
  if (phase > 0) {
    const n = d.ratings.length - 1, pos = n * ease((t - 17) / 9), i = Math.min(n - 1, Math.floor(pos)), f = pos - i, on = phase, cx = R + wide / 2, cy = 345, rad = 150, ang = k => Math.PI * (1 + k), rating = mix(d.ratings[i], d.ratings[i + 1], f);
    X.globalAlpha = on; X.lineWidth = 20; X.lineCap = "round"; X.strokeStyle = "#17424f"; X.beginPath(); X.arc(cx, cy, rad, Math.PI, 2 * Math.PI); X.stroke(); X.strokeStyle = SAND; X.beginPath(); X.arc(cx, cy, rad, Math.PI, ang(pos / n + 0.001)); X.stroke();
    X.lineWidth = 9; X.strokeStyle = WHITE; X.beginPath(); X.moveTo(cx, cy); X.lineTo(cx + 115 * Math.cos(ang(pos / n)), cy + 115 * Math.sin(ang(pos / n))); X.stroke(); X.globalAlpha = 1;
    text("beginner", cx - rad - 32, cy + 8, 28, { align: "right", color: SOFT, alpha: on }); text("master", cx + rad + 32, cy + 8, 28, { color: SOFT, alpha: on }); text(`rating ${Math.round(rating / 50) * 50}`, cx, cy + 62, 40, { align: "center", weight: 700, alpha: on });
    d.moves.forEach((m, k) => { const p = mix(m.p[i], m.p[i + 1], f), best = k === 0; bar(words(m.san) + (best ? "  (the computer’s move)" : ""), p, R, 480 + k * 82, wide, best ? CORAL : FISH, on); arrow(m.uci, black, x, y, z, best ? CORAL : FISH, on * 0.92 * clamp(p / 8 - 0.12), 0.35 + Math.min(p, 45) / 60); });
    const g = Math.round(100 * (5000 - rating) / 5000), f2 = at(t, 16, 0.6); strip(1020, 812, 770, 190, f2);
    math([["e", "i"], ["k", "_"], ["  =  γ e", "i"], ["weak", "_"], ["  +  (1 − γ) e", "i"], ["strong", "_"]], 1050, 864, 38, f2);
    math([["γ  =  (5000 − k) / 5000  =  " + g + "%", "i"]], 1050, 922, 34, f2);
    text(`k is the rating: ${g}% weakest level + ${100 - g}% strongest level`, 1050, 976, 24, { color: SAND, weight: 700, alpha: f2 });
  }
  foot(MAIA);
}

// ---- 4. why we needed them, and our own formula
function why(t) {
  water(); const r = DATA.rare, x = 130; text("They were built to play like us.", x, 116, 58, { weight: 700, alpha: at(t, 0.1) }); text("We use them backwards.", 1015, 116, 58, { weight: 700, color: SAND, alpha: at(t, 1.6) });
  board(r.fen, x, 180, 730, at(t, 0.6)); arrow(r.played, false, x, 180, 730, CORAL, at(t, 2.6), 1); text(`a player ${about(r.rating)}`, x, 948, 28, { color: SOFT, alpha: at(t, 0.8) });
  const card = (y, who, says, color, s) => { const a = at(t, s, 0.6); box(970, y, 820, 128, "#123b47", a); box(970, y, 10, 128, color, a); text(who, 1008, y + 48, 29, { color: SOFT, alpha: a }); text(says, 1008, y + 98, 42, { weight: 700, color, alpha: a }); };
  card(180, "The engine", "“The best move on the board.”", CORAL, 3.2); card(322, "Allie", "“Under 1% of players find it.”", FISH, 4.8); card(464, "Maia-3", "“Under 1%. I agree.”", FISH, 6.2);
  const f = at(t, 8); strip(970, 632, 820, 150, f); math([["evidence", "i"], ["  =  log "]], 1000, 722, 35, at(t, 10));
  text("chance with a computer’s help", 1500, 696, 30, { face: SANS, color: WHITE, align: "center", alpha: f }); box(1262, 709, 476, 3, WHITE, at(t, 10)); text("chance for a person of this level", 1500, 746, 30, { face: SANS, color: WHITE, align: "center", alpha: at(t, 9) });
  terminal(970, 812, 820, "fishy/models/human_evidence.py   ours", ["return np.log(helped / honest)"], t, 11, 26);
  text("A good move is not evidence. A good move that hardly anyone finds is a clue.", x, 1006, 32, { weight: 600, color: SAND, alpha: at(t, 13) });
  foot("Allie: Zhang et al. (2025), https://doi.org/10.48550/arXiv.2410.03893     Maia-3: Monroe et al. (2026), https://doi.org/10.48550/arXiv.2605.19091");
}

// ---- 5. the Strength Score: a recipe nobody published
// ---- 5. where the Strength Score comes from: the report, when and why
function report(t) {
  water(); text("It starts with a report", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) });
  const y = 400, a = at(t, 0.6); box(190, y, 1540, 4, DIM, a);
  [[190, "4 September 2022", "Hans Niemann beats", "Magnus Carlsen", 1.2], [760, "5 September", "Carlsen leaves the tournament,", "Chess.com closes Niemann’s account", 3.4], [1430, "4 October", "Chess.com publishes", "72 pages", 6.2]].forEach(([x, day, one, two, s], i) => {
    const k = at(t, s, 0.5); if (k <= 0) return; X.globalAlpha = k; X.fillStyle = i === 2 ? SAND : FISH; X.beginPath(); X.arc(x + 8, y + 2, 14, 0, 7); X.fill(); X.globalAlpha = 1;
    text(day, x, y - 50, 40, { weight: 700, color: i === 2 ? SAND : FISH, alpha: k }); text(one, x, y + 70, 32, { alpha: k }); text(two, x, y + 114, 32, { alpha: k }); });
  text("Why: to explain a decision everybody was asking about.", 190, 660, 40, { weight: 600, alpha: at(t, 8.2) });
  text("Online, according to Chess.com: “likely cheated” in more than 100 games. He had admitted less.", 190, 750, 32, { color: SOFT, alpha: at(t, 10.4) });
  text("Over the board: no concrete statistical evidence.", 190, 800, 32, { color: SOFT, alpha: at(t, 12.4) });
  text("And in between, a number with no recipe: the Strength Score.", 190, 910, 40, { weight: 600, color: SAND, alpha: at(t, 15) });
  foot(REPORT);
}

const REPORT = "Chess.com (4 October 2022), Hans Niemann Report, https://www.chess.com/blog/CHESScom/hans-niemann-report. Used to test a formula, not to judge any player.";
function recipe(t) {
  water(); text("A secret recipe", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("Chess.com gives play a Strength Score from 0 to 150. How, they do not say.", 130, 176, 34, { color: SOFT, alpha: at(t, 0.6) });
  const x = 190, y = 860, w = 700, h = 560, px = l => x + w * l / 12, py = c => y - h * c, a = at(t, 0.4), drawn = at(t, 3.8, 0.5) + 4 * at(t, 4.6, 0.6) + 5 * at(t, 5.3, 0.5) + 2 * at(t, 5.8, 0.4);       // from one named point to the next, and it waits on the point
  box(x, y, w, 3, DIM, a); box(x, y - h, 3, h, DIM, a); text("how much the move gives away", x + w, y + 44, 27, { align: "right", color: SOFT, alpha: a }); text("what it earns", x, y - h - 62, 27, { color: SOFT, alpha: a });
  X.strokeStyle = FISH; X.lineWidth = 7; X.globalAlpha = a; X.beginPath(); for (let l = 0; l < drawn; l += 0.05) X.lineTo(px(l), py(Math.exp(-l / 4))); if (drawn > 0) X.lineTo(px(drawn), py(Math.exp(-drawn / 4))); X.stroke(); X.globalAlpha = 1;
  [[0, "the best move: 100%", 2.6, 36, 50], [1, "almost as good: 78%", 4.1, 26, -8], [5, "a small mistake: 29%", 5, 18, -26], [10, "a bigger one: 8%", 5.7, -60, -34]].forEach(([l, says, s, dx, dy]) => { const k = at(t, s, 0.4), c = Math.exp(-l / 4); X.globalAlpha = k; X.fillStyle = SAND; X.beginPath(); X.arc(px(l), py(c), 12, 0, 7); X.fill(); X.globalAlpha = 1; text(says, px(l) + dx, py(c) + (l ? dy : -20), 32, { weight: 600, alpha: k }); });
  const R = 1000, f = at(t, 0.4); strip(R, 262, 790, 230, f);
  math([["credit  =  e", "i"], ["−loss / 4", "^"]], R + 40, 350, 50, f); math([["score", "i"], ["  =  −65.1 + 179.7 × average "], ["credit", "i"]], R + 40, 444, 40, f || 0.001);
  terminal(R, 540, 790, "strength_score_formula.py   ours", ["# what the move gives away, and what it earns", 'loss = np.maximum(0, best - wp(d["played_cp"].to_numpy()))', "credit=pl.Series(np.exp(-loss / K))", "b, a = np.polyfit(x, y, 1)"], t, 0.4, 20, 1e6);
  text("They published the results, never the recipe.", R, 830, 31, { weight: 600, color: SAND, alpha: at(t, 1.7, 0.6) }); text("So we tried about 20. No other one clearly beat this.", R, 880, 31, { weight: 600, color: SAND, alpha: at(t, 2.5) });
  foot(REPORT);
}

// ---- 7. and it holds for players it never saw
function holds(t) {
  water(); const S = DATA.score, x = 210, y = 940, z = 730, p = v => z * (v - 60) / 48, second = at(t, 6, 0.6); text("Does it work on players it never saw?", 130, 116, 64, { weight: 700, alpha: at(t, 0.1) });
  const a = at(t, 0.8); box(x, y, z, 3, DIM, a); box(x, y - z, 3, z, DIM, a); X.globalAlpha = 0.6 * a; X.strokeStyle = SOFT; X.lineWidth = 3; X.setLineDash([10, 10]); X.beginPath(); X.moveTo(x, y); X.lineTo(x + z, y - z); X.stroke(); X.setLineDash([]); X.globalAlpha = 1;
  text("Chess.com’s score", x + z, y + 42, 28, { align: "right", color: SOFT, alpha: a }); text("our score", x + 18, y - z + 22, 28, { color: SOFT, alpha: a });
  const dots = (list, start, color, alpha) => list.forEach(([u, v], i) => { const k = at(t, start + 2.2 * i / list.length, 0.5); if (k <= 0) return; X.globalAlpha = alpha * k; X.fillStyle = color; X.beginPath(); X.arc(x + p(u), y - p(v) - 60 * (1 - k), 8, 0, 7); X.fill(); X.globalAlpha = 1; });
  dots(S.first, 1.6, FISH, mix(0.95, 0.35, second)); dots(S.others, 6.6, SAND, 0.92);
  const R = 1080; text("74%", R, 330, 130, { weight: 700, color: FISH, alpha: at(t, 3.8) }); text("of the differences explained:", R + 300, 282, 30, { color: SOFT, alpha: at(t, 3.8) }); text("Hans Niemann, 74 tournaments", R + 300, 326, 32, { weight: 600, alpha: at(t, 3.8) });
  text("73%", R, 520, 130, { weight: 700, color: SAND, alpha: at(t, 9) }); text("with nothing changed:", R + 300, 472, 30, { color: SOFT, alpha: at(t, 9) }); text("Abdusattorov, Deac, Erigaisi, Esipenko, Firouzja, Gukesh,", R, 560, 22, { color: SOFT, alpha: at(t, 9.6) }); text("Keymer, Nihal Sarin, Praggnanandhaa, van Foreest, Xiong", R, 588, 22, { color: SOFT, alpha: at(t, 9.6) }); text("11 others, 154 tournaments", R + 300, 516, 32, { weight: 600, alpha: at(t, 9) });
  box(R, 624, 710, 3, DIM, at(t, 11)); text("Close, but maybe not their exact recipe.", R, 680, 34, { weight: 600, alpha: at(t, 11) });
  text("And alone, it is a weak detective:", R, 780, 34, { weight: 600, color: CORAL, alpha: at(t, 12.6) }); text("an easy position gives everyone a high score.", R, 828, 34, { weight: 600, color: CORAL, alpha: at(t, 13) });
  foot(REPORT);
}

// ---- 8. the professor FIDE asks: Regan's choice model, theirs in the formulas, our rebuilt version in the terminal
const REGAN = "Regan, K. W., & Biswas, T. (2013). Psychometric modeling of decision making via game play. IEEE Conference on Computational Intelligence in Games (CIG), 1–8. https://doi.org/10.1109/CIG.2013.6633653";
function regan(t) {
  water(); text("The professor", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("Built to find cheating. Ken Regan checks games for FIDE, the world chess federation.", 130, 176, 34, { color: SOFT, alpha: at(t, 0.6) });
  const f = at(t, 2.8), g = at(t, 5.6), L = 130; strip(L, 240, 800, 250, f);
  math([["p", "i"], ["i", "_"], ["  =  p", "i"], ["0", "_"], ["α", "^"], ["       α  =  exp( (δ", "i"], ["i", "_"], [" / s)", "i"], ["c", "^"], [" )", "i"]], L + 36, 322, 46, f);
  [["p", "chance of playing move i"], ["δ", "how much worse than the best move"], ["s, c", "how sharp and how steady the player is, from the rating"]].forEach(([a, b], i) => { text(a, L + 36, 382 + i * 38, 27, { face: SANS, weight: "italic 600", color: SAND, alpha: f }); text(b, L + 110, 382 + i * 38, 25, { color: WHITE, alpha: f }); });
  strip(L, 540, 800, 190, g); math([["z", "i"], ["  =  "]], L + 36, 648, 50, g || 0.001);
  text("best moves found − best moves expected", L + 470, 618, 32, { face: SANS, color: WHITE, align: "center", alpha: g }); box(L + 160, 636, 620, 3, WHITE, g); math([["1.15 × √ Σ p", ""], ["1", "_"], [" (1 − p", ""], ["1", "_"], [")", ""]], L + 320, 684, 34, g || 0.001);
  terminal(L, 780, 800, "regan.py   ours, from the paper; missing details guessed", ["# the chance of every move, then how far off", "p = np.where(real, np.exp(np.where(real, alpha, 0) * log_p0), 0)", '(pl.col("hit") - pl.col("p")).sum() / pl.col("pv").sum().sqrt()'], t, 8.6, 19, 110);
  const R = 1010; text("What FIDE got from the analysis", R, 282, 36, { weight: 700, color: FISH, alpha: at(t, 1.2) });
  text("Online: cheating in 32 to 55 of the games checked.", R, 336, 31, { alpha: at(t, 1.5) }); text("Over the board: no statistical evidence.", R, 380, 31, { alpha: at(t, 1.8) });
  text("By Regan’s own estimate, it needs about", R, 760, 36, { weight: 700, color: FISH, alpha: at(t, 15.2) }); text("3 helped moves a game,", R, 830, 56, { weight: 700, color: SAND, alpha: at(t, 15.6) }); text("for six to nine games, for a fair chance.", R, 882, 31, { alpha: at(t, 16) });
  box(R, 424, 780, 3, DIM, at(t, 11)); text("On our volunteers, one game at a time", R, 484, 36, { weight: 700, color: FISH, alpha: at(t, 11, 0.5) }); box(R, 704, 780, 3, DIM, at(t, 15.2));
  text("79%", R, 580, 90, { weight: 700, alpha: at(t, 11.6) }); text("our version of Regan’s idea", R + 250, 568, 31, { color: SOFT, alpha: at(t, 11.6) });
  text("90%", R, 674, 90, { weight: 700, color: SAND, alpha: at(t, 13.2) }); text("our detector", R + 250, 662, 31, { color: SOFT, alpha: at(t, 13.2) });
  foot("Regan’s analysis: FIDE Ethics & Disciplinary Commission, Case 2/2023, 10.5–10.13 and 12.7. Built for long games over the board. 79%: 395 blitz games; 90%: 364 of nearly the same games.", 1026); foot(REGAN);
}

// ---- one number among many: where the Strength Score sits, as far as published, and what a layer on top of the idea gives
function layer(t) {
  water(); text("One number among many", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("It is part of how Chess.com looks for cheating. The report says: alone, it does not decide.", 130, 176, 34, { color: SOFT, alpha: at(t, 0.6) });
  text("What they say they look at", 130, 272, 36, { weight: 700, color: FISH, alpha: at(t, 1.2) });
  ["The Strength Score: how close to the engine?", "The player’s own past, and similar players", "Critical moments", "Time used, against how hard the move is", "Leaving the window during the game", "People: experts look at unclear cases"].forEach((s, i) => { const a = at(t, 1.8 + i * 0.7, 0.5), y = 304 + i * 98; box(130, y, 780, 80, i ? "#123b47" : SAND, a); text(s, 160, y + 51, 31, { weight: i ? 500 : 700, color: i ? WHITE : INK, alpha: a }); });
  const R = 1010; text("What the idea is worth to others", R, 272, 36, { weight: 700, color: FISH, alpha: at(t, 7.4, 0.5) });
  text("Alone, an easy position gives everyone a high score.", R, 326, 30, { alpha: at(t, 9.8) }); text("So compare it: what do honest players earn", R, 390, 30, { alpha: at(t, 11.4) }); text("in the same kind of position?", R, 430, 30, { alpha: at(t, 11.4) });
  [["the score alone", 12, SOFT, 8], ["compared with the position", 44, SAND, 13]].forEach(([n, v, c, s], i) => { const y = 540 + i * 150, a = at(t, s, 0.5); text(n, R, y, 31, { alpha: a }); box(R, y + 18, 640, 46, "#17424f", a); box(R, y + 18, 640 * v / 100 * at(t, s, 1.2), 46, c, a); text(`${v}%`, R + 664, y + 58, 50, { weight: 700, color: c, alpha: a }); });
  text("pretend cheaters caught: a quarter of the moves, 10 games", R, 806, 26, { color: SOFT, alpha: at(t, 8) }); text("An extra layer, not a verdict.", R, 880, 38, { weight: 700, color: SAND, alpha: at(t, 15) });
  foot("Their list: report, pp. 7–11. Right: our own test on Lichess rapid games, help made up, line set for 1% of honest players (ranges 7–17% and 34–56%, or 35–54% with the other kind of helper).", 1026); foot(REPORT);
}

// ---- 9. what a critical moment is: one ordinary position and two critical ones, all real
function critical(t) {
  water(); text("The critical moment", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("How much would a typical player of this level lose here?", 130, 176, 34, { color: SOFT, alpha: at(t, 0.6) });
  [["obvious", "A clear pin", "The rook is stuck: the king is behind it.", 1.4], ["defend", "Only one move holds", "Most people would let it slip.", 6], ["punish", "A hidden chance", "Hardly anybody would see it.", 11.4]].forEach(([kind, name, says, s], i) => {
    const r = DATA.critical[kind], x = 130 + i * 575, a = at(t, s, 0.5), black = r.fen.split(" ")[1] === "b", c = i ? SAND : FISH; if (a <= 0) return;
    const pc = p => p < 1 ? "under 1%" : p > 99 ? "over 99%" : `${Math.round(p)}%`;
    text(name, x, 256, 38, { weight: 700, color: c, alpha: a }); board(r.fen, x, 284, 500, a);
    if (i) arrow(r.usual, black, x, 284, 500, FISH, at(t, s + 1.2), 0.8); arrow(r.best, black, x, 284, 500, CORAL, at(t, s + (i ? 2.6 : 1.2)), 0.8); if (!i) arrow("b5e2", black, x, 284, 500, SAND, at(t, s + 2), 0.8);
    text(`${black ? "Black" : "White"} to move, ${about(r.rating)}`, x, 822, 26, { color: SOFT, alpha: a });
    if (i) text(`usual move, ${pc(r.play)}: winning chance ${r.then}%`, x, 866, 26, { color: FISH, alpha: at(t, s + 1.2) });
    text(`best move, ${pc(r.find)}: winning chance ${r.win}%`, x, i ? 906 : 866, 26, { color: CORAL, weight: 600, alpha: at(t, s + (i ? 2.6 : 1.2)) });
    text(says, x, 962, 28, { alpha: at(t, s + (i ? 3.4 : 2)) });
  });
  foot("Real blitz positions from ChessFraud (CC BY 4.0), rated above 2000, picked because they are clear. Who plays what: mean of Allie and Maia-3. Winning chance: Stockfish.");
}

// ---- 10. why a strong player needs only one, and what our own tests say about looking there
function oneMove(t) {
  water(); text("One move can be enough", 130, 116, 72, { weight: 700, alpha: at(t, 0.1) }); text("A strong player finds the rest alone.", 130, 176, 34, { color: SOFT, alpha: at(t, 0.6) });
  text("What help buys in one game", 130, 272, 36, { weight: 700, color: FISH, alpha: at(t, 1.4) });
  [["1 move, at the most critical moment", 18.8, CORAL, 1.8], ["3 moves, at random moments", 17.9, FISH, 3.2], ["1 move, at a random moment", 6.3, FISH, 4.4]].forEach(([n, v, c, s], i) => { const a = at(t, s, 0.5), y = 336 + i * 104; text(n, 130, y, 30, { alpha: a }); box(130, y + 16, 700 * v / 20 * at(t, s, 1.2), 30, c, a); text(`+${Math.round(v)}`, 142 + 700 * v / 20, y + 42, 32, { weight: 700, color: c, alpha: at(t, s + 0.8) }); });
  text("points of winning chance, at most", 130, 646, 26, { color: SOFT, alpha: at(t, 1.8) });
  const R = 1000; text("So where should a detector look?", R, 272, 36, { weight: 700, color: FISH, alpha: at(t, 6.4) }); text("pretend cheaters noticed", R, 316, 27, { color: SOFT, alpha: at(t, 6.4) });
  text("all moves", R + 560, 372, 27, { align: "right", color: SOFT, alpha: at(t, 6.8) }); text("3 most critical", R + 790, 372, 27, { align: "right", color: SAND, alpha: at(t, 6.8) });
  [["2 careful moves, below 2400", 18, 60, 7.4], ["2 careful moves, from 2400 up", 22, 68, 8.8], ["help in rows, from 2400 up", 32, 13, 10.8]].forEach(([n, a, b, s], i) => { const y = 444 + i * 84, k = at(t, s, 0.5); text(n, R, y, 30, { alpha: k }); text(`${a}%`, R + 560, y, 46, { align: "right", weight: 700, color: a > b ? SAND : SOFT, alpha: k }); text(`${b}%`, R + 790, y, 46, { align: "right", weight: 700, color: b > a ? SAND : SOFT, alpha: k }); box(R, y + 26, 790, 2, DIM, 0.7 * k); });
  strip(130, 720, 760, 130, at(t, 5.4)); math([["stakes", "i"], ["  =  Σ  "], ["chance of a move", "i"], ["  ×  "], ["what it costs", "i"]], 160, 798, 33, at(t, 5.4) || 0.001);
  text("Not solved: from 2400 up it also flags 3 of 74 honest", R, 734, 30, { alpha: at(t, 12.6) }); text("players, not 1. And whoever picks the moment only", R, 774, 30, { alpha: at(t, 12.6) }); text("by feel is hidden again.", R, 814, 30, { alpha: at(t, 12.6) });
  text("Next step: look at both, side by side.", R, 886, 38, { weight: 700, color: SAND, alpha: at(t, 14.6) });
  foot("Pretend help in real games. Left: 28 players, 100 blitz games each. Right: more than 250 honest players, 74 of them from 2400 up, 15 games each, help in the newer half, line at 1%.", 1000);
  foot("Numbers: Allie. Maia-3 points the same way: 8 to 44%, 5 to 27%, 14 to 5%, and 0 of 74 honest players flagged.", 1030);
}

return { scenes: { papers, allie, maia, why, report, recipe, holds, layer, regan, critical, oneMove }, ready: Object.values(PIECES) };
