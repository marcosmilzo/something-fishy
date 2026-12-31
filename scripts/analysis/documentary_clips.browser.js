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
