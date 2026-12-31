// The clips of the intro, in order: a long look at Hikaru first, then shorter and shorter down to one word,
// a moment of black, and Danny Rensch last. Every player appears once and no scene is used twice.
// from, to: seconds in the YouTube video, taken from the caption time of each word. vol: 0-100.
// pause: seconds of black silence before the clip. rate: speed, 1 = normal; only a clip that starts at second 0 can be slowed.
// A clip at second 0 cannot wait for YouTube's buttons to go away (about 5 seconds). So its player is made `big` times larger and shrunk again: the picture is the same,
// the button becomes a dot, and a soft blur covers the dot. `bright` undoes YouTube's dark shade; `warm`: seconds it plays unseen first, so that shade and button are complete and even at the cut.
// crop: [how many times larger, % cut off at the left, % cut off at the top], of the picture's size.
const CLIPS = [
  { who: 'Hikaru Nakamura', id: 'JKBUm3TX8j8', from: 41.5, to: 49.4, note: 'does not feel good about this' },
  { who: 'Aman Hambleton, chessbrah', id: 'ijhTiB986wY', from: 153.2, to: 159.6, note: 'laughs at a strange move: no, no, no' },
  { who: 'Levy Rozman', id: 'sS5ZPnP4VEw', from: 1348, to: 1353, note: 'weird vibes' },
  { who: 'Magnus Carlsen', id: 'Mp819EZPVb0', from: 8.3, to: 11.7, note: 'if I cheated, nobody would know' },
  { who: 'Anna Cramling', id: 'l_ISPW_6oyA', from: 453.7, to: 456.6, note: 'very suspicious' },
  { who: 'Eric Hansen, chessbrah', id: 'VZU7536xib4', from: 92.1, to: 94.4, note: 'something smells fishy' },
  { who: 'Oleksandr Bortnyk', id: 'VZU7536xib4', from: 667.9, to: 669.8, note: 'what, just wow' },
  { who: 'Fabiano Caruana', id: 'ADK1o1sZ0s0', from: 1983.4, to: 1985.2, note: 'at least two per Titled Tuesday' },
  { who: 'Dina Belenkaya', id: '3b7XYz1P0Bg', from: 1282.5, to: 1283.7, note: 'zero respect for it' },
  { who: 'Eric Rosen', id: 'XwAnhaOeLNg', from: 1387.92, to: 1388.75, note: 'one word: suspicious' },
  { who: 'Ian Nepomniachtchi', id: 'sW-i4CPCa_w', from: 115.22, to: 115.85, note: 'one word: cheating' },
  { who: 'Danny Rensch, Chess.com', id: 'o2hBrVsJ9_k', from: 0, to: 3.27, rate: 0.8, pause: 0.9, warm: 1.5, crop: [1.75, 37.5, 12.2], big: 6, bright: 1.5, vol: 100, note: 'time to talk about cheating in chess' },
];
