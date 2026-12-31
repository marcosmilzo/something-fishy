// The clips of the intro, in order: a long look at Hikaru first, then shorter and shorter down to flashes of one word,
// a moment of black, and Danny Rensch last.
// from, to: seconds in the YouTube video, taken from the caption time of each word. vol: 0-100.
// pause: seconds of black silence before the clip.
const CLIPS = [
  { who: 'Hikaru Nakamura', id: 'JKBUm3TX8j8', from: 41.5, to: 49.4, note: 'does not feel good about this' },
  { who: 'Hikaru Nakamura', id: 'JKBUm3TX8j8', from: 106.8, to: 114.3, note: 'counts: 3 seconds, still 3 seconds' },
  { who: 'Levy Rozman', id: 'sS5ZPnP4VEw', from: 1348, to: 1353, note: 'weird vibes' },
  { who: 'Eric Hansen, chessbrah', id: 'NJCO9aXeJcM', from: 79.6, to: 83.6, note: 'something is off' },
  { who: 'Magnus Carlsen', id: 'Mp819EZPVb0', from: 8.3, to: 11.7, note: 'if I cheated, nobody would know' },
  { who: 'Anna Cramling', id: 'l_ISPW_6oyA', from: 453.7, to: 456.6, note: 'very suspicious' },
  { who: 'Eric Rosen', id: 'XwAnhaOeLNg', from: 1387.0, to: 1389.2, note: 'the move times' },
  { who: 'Ian Nepomniachtchi', id: 'sW-i4CPCa_w', from: 113.9, to: 115.9, note: 'a huge problem' },
  { who: 'Fabiano Caruana', id: 'ADK1o1sZ0s0', from: 1983.4, to: 1985.2, note: 'at least two per Titled Tuesday' },
  { who: 'Levy with the Botez sisters', id: 'DzSNskpoqIk', from: 19.8, to: 21.3, note: 'not suspicious at all' },
  { who: 'Oleksandr Bortnyk', id: 'lqQbqQ0qEdw', from: 695.7, to: 697.0, note: 'huge problem' },
  { who: 'Dina Belenkaya', id: '3b7XYz1P0Bg', from: 1282.5, to: 1283.7, note: 'zero respect for it' },
  { who: 'Hikaru Nakamura', id: 'JKBUm3TX8j8', from: 132.2, to: 133.1, note: 'blatant' },
  { who: 'Eric Rosen', id: 'XwAnhaOeLNg', from: 1387.92, to: 1388.75, note: 'flash: suspicious' },
  { who: 'Anna Cramling', id: 'l_ISPW_6oyA', from: 455.28, to: 456.0, note: 'flash: suspicious' },
  { who: 'Ian Nepomniachtchi', id: 'sW-i4CPCa_w', from: 115.22, to: 115.85, note: 'flash: cheating' },
  { who: 'Eric Hansen, chessbrah', id: 'NJCO9aXeJcM', from: 79.62, to: 80.3, note: 'flash: no no no' },
  { who: 'Danny Rensch, Chess.com', id: 'o2hBrVsJ9_k', from: 0, to: 8.42, pause: 0.9, vol: 100, note: 'time to talk about cheating' },
];
