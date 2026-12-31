// Question: which YouTube videos have top players talking about, or meeting, engine help online?
// Run by hand in the console of an open youtube.com page (nothing is downloaded or saved):
//   await searchClips("eric rosen cheater")   titles, channel, length, views and id of the first results
//   await transcript()                        on a video page: opens YouTube's own transcript and returns its lines
//   find(lines, /cheat|weird/i)               the lines around each hit
// Results: the clip table in docs/post/documentary_intro.md
async function searchClips(q) {
  const html = await (await fetch('/results?hl=en&search_query=' + encodeURIComponent(q))).text();
  const data = JSON.parse(html.split('var ytInitialData = ')[1].split(';</script>')[0]);
  const out = [];
  (function walk(o) {
    if (!o || typeof o !== 'object') return;
    if (o.videoRenderer) {
      const v = o.videoRenderer;
      out.push([v.videoId, v.title?.runs?.map(r => r.text).join(''), v.ownerText?.runs?.[0]?.text,
        v.lengthText?.simpleText, v.shortViewCountText?.simpleText].join(' | '));
      return;
    }
    Object.values(o).forEach(walk);
  })(data);
  return out.slice(0, 9);
}
const wait = ms => new Promise(r => setTimeout(r, ms));
async function transcript() {
  document.querySelector('video')?.pause();
  for (let i = 0; i < 20 && !document.querySelector('ytd-video-description-transcript-section-renderer button'); i++) {
    document.querySelector('#expand')?.click(); await wait(500);
  }
  document.querySelector('ytd-video-description-transcript-section-renderer button')?.click();
  const sel = 'ytd-transcript-segment-renderer, transcript-segment-view-model';
  for (let i = 0; i < 24 && !document.querySelector(sel); i++) await wait(500);
  return [...document.querySelectorAll(sel)].map(s => s.innerText.replace(/\s+/g, ' ').trim());
}
const find = (lines, re, n = 1) => {
  const keep = new Set();
  lines.forEach((l, i) => { if (re.test(l)) for (let k = i - n; k <= i + n; k++) keep.add(k); });
  return [...keep].sort((a, b) => a - b).map(i => lines[i]).filter(Boolean);
};
// On a video page: the captions with the second at which each word starts, between two seconds.
//   await words(76, 84)
async function words(from, to) {
  const id = new URL(location.href).searchParams.get('v');   // an advert has captions too
  const url = () => performance.getEntriesByType('resource').map(r => r.name).filter(n => /api\/timedtext/.test(n) && n.includes('v=' + id)).pop();
  for (let i = 0; i < 70 && !url(); i++) {
    const advert = document.querySelector('.ad-showing');
    if (!advert && i % 6 === 0) document.querySelector('.ytp-subtitles-button')?.click();
    await wait(500);
  }
  if (!url()) return 'no captions seen';
  const data = await (await fetch(url())).json();
  return data.events.flatMap(e => (e.segs || []).map(s => [(e.tStartMs + (s.tOffsetMs || 0)) / 1000, s.utf8.trim()]))
    .filter(([t, w]) => w && t >= from && t <= to).map(([t, w]) => t.toFixed(1) + ' ' + w).join(' | ');
}
// On a video page: every moment where a word is said, with its second, how long until the next word, and the words around it. Muted; adverts are left to finish.
//   await said(/cheat/i)
async function said(re, most = 28, patience = 56) {
  const id = new URL(location.href).searchParams.get('v'), v = () => document.querySelector('video');
  const url = () => performance.getEntriesByType('resource').map(r => r.name).filter(n => /api\/timedtext/.test(n) && n.includes('v=' + id)).pop();
  for (let i = 0; i < patience && !url(); i++) {
    if (v()) { v().muted = true; if (v().paused) v().play().catch(() => 0); }
    if (!document.querySelector('.ad-showing') && i % 6 === 0) document.querySelector('.ytp-subtitles-button')?.click();
    await wait(500);
  }
  if (!url()) return id + (document.querySelector('.ad-showing') ? ': still an advert, run it again' : ': no captions seen');
  v()?.pause();
  const data = await (await fetch(url())).json();
  const w = data.events.flatMap(e => (e.segs || []).map(s => [(e.tStartMs + (s.tOffsetMs || 0)) / 1000, s.utf8.trim()])).filter(x => x[1]);
  const text = a => a.map(x => x[1]).join(' ');
  return id + ': ' + w.map((x, i) => re.test(x[1]) && `${x[0].toFixed(2)} ${text(w.slice(Math.max(0, i - 3), i))} [${x[1]} ${w[i + 1] ? (w[i + 1][0] - x[0]).toFixed(2) : ''}] ${text(w.slice(i + 1, i + 3))}`).filter(Boolean).slice(0, most).join(' | ');
}
// Where in the SOUND is a word? The captions' seconds can be off. Run on https://www.youtube.com/embed/ID, after one click on the page.
// Reads the loudness while the video plays, sends it nowhere (silent, nothing saved): one digit (0-9) per 0.03 s, for the hiss ("ch", "s", "t": above 2,500 Hz) and for the voice (150-1,000 Hz).
//   await listen(115.2)                       from 1.5 s before to 1.5 s after
let ear;
async function listen(t, before = 1.5, after = 1.5, step = 0.03) {
  const v = document.querySelector('video');
  if (!ear) {
    const c = new AudioContext(), src = c.createMediaElementSource(v), band = (type, f, from) => { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; from.connect(b); return b; };
    const hiss = band('highpass', 2500, band('highpass', 2500, src)), tone = band('lowpass', 1000, band('highpass', 150, src)), both = c.createChannelMerger(2), p = c.createScriptProcessor(512, 2, 1);
    for (const [n, i] of [[hiss, 0], [tone, 1]]) { const one = c.createGain(); one.channelCount = 1; one.channelCountMode = 'explicit'; n.connect(one); one.connect(both, 0, i); }
    both.connect(p); p.connect(c.destination); ear = { c, rows: [] };      // p gives out silence: it only listens
    const rms = a => Math.sqrt(a.reduce((s, x) => s + x * x, 0) / a.length);
    p.onaudioprocess = e => { if (!v.paused) ear.rows.push([e.playbackTime, v.currentTime, rms(e.inputBuffer.getChannelData(0)), rms(e.inputBuffer.getChannelData(1))]); };
  }
  await ear.c.resume(); v.muted = false; v.volume = 1; v.playbackRate = 1; v.currentTime = t - before - 1; await v.play(); ear.rows.length = 0;
  for (let i = 0; i < 400 && v.currentTime < t + after + 0.3; i++) await new Promise(r => setTimeout(r, 25));
  v.pause();
  const rows = ear.rows.slice(20), gaps = rows.map(r => r[1] - r[0]).sort((a, b) => a - b), shift = gaps[gaps.length >> 1], n = Math.round((before + after) / step), out = [[], []];
  for (const k of [0, 1]) for (let i = 0; i < n; i++) { const a = t - before + i * step, r = rows.filter(x => x[0] + shift >= a && x[0] + shift < a + step); out[k].push(r.length ? r.reduce((s, x) => s + x[2 + k], 0) / r.length : 0); }
  const digits = a => { const m = Math.max(...a); return a.map(x => m ? Math.max(0, Math.min(9, Math.round(9 + 20 * Math.log10(x / m + 1e-6) / 4))) : 0).join('').replace(/(.{10})/g, '$1 '); };       // 4 dB per digit
  return `${ear.c.state} rows ${rows.length} spread ${(gaps.at(-5) - gaps[4]).toFixed(3)} from ${(t - before).toFixed(2)}, 0.30 s per block\nhiss ${digits(out[0])}\ntone ${digits(out[1])}`;
}
