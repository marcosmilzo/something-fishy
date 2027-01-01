# The intro: short clips, faster and faster
*31 December 2026. Replaces the first proposal of 30 December (seven clips, about 20 seconds). Nothing is downloaded, nobody is contacted.*

A long look at one player's reaction, then each clip shorter than the last, down to one word, then **a burst of eight more people who all say "cheating"**, about 0.5 to 0.8 seconds each (added 31 December, the owner's idea). A moment of black silence, then Danny Rensch with one short line, slowed down a little. Then black again, then the title. **Its place in the film:** after the holiday opening, right after "So what to work on?"; the voice comes in over the title, then the first board. 20 clips, about 45 seconds. Every player appears once and no scene is used twice.

| # | Who | Moment | Length | What |
|---|---|---|---|---|
| 1 | Hikaru Nakamura | [0:41](https://www.youtube.com/watch?v=JKBUm3TX8j8&t=41s) | 7.9 s | does not feel good about this |
| 2 | Aman Hambleton, chessbrah | [2:33](https://www.youtube.com/watch?v=ijhTiB986wY&t=153s) | 6.4 s | laughs at a strange move: no, no, no |
| 3 | Levy Rozman | [22:28](https://www.youtube.com/watch?v=sS5ZPnP4VEw&t=1348s) | 5.0 s | weird vibes |
| 4 | Magnus Carlsen | [0:08](https://www.youtube.com/watch?v=Mp819EZPVb0&t=8s) | 3.4 s | if I cheated, nobody would know |
| 5 | Anna Cramling | [7:33](https://www.youtube.com/watch?v=l_ISPW_6oyA&t=453s) | 2.9 s | very suspicious |
| 6 | Eric Hansen, chessbrah | [1:32](https://www.youtube.com/watch?v=VZU7536xib4&t=92s) | 2.3 s | something smells fishy |
| 7 | Oleksandr Bortnyk | [11:07](https://www.youtube.com/watch?v=VZU7536xib4&t=667s) | 1.9 s | what, just wow |
| 8 | Fabiano Caruana | [33:03](https://www.youtube.com/watch?v=ADK1o1sZ0s0&t=1983s) | 1.8 s | at least two per Titled Tuesday |
| 9 | Dina Belenkaya | [21:22](https://www.youtube.com/watch?v=3b7XYz1P0Bg&t=1282s) | 1.2 s | zero respect for it |
| 10 | Eric Rosen | [23:07](https://www.youtube.com/watch?v=XwAnhaOeLNg&t=1387s) | 0.8 s | one word: suspicious |
| 11 | Ian Nepomniachtchi | [1:55](https://www.youtube.com/watch?v=sW-i4CPCa_w&t=115s) | 0.6 s | one word: cheating |
| 12 | Charlie, penguinz0 | [6:53](https://www.youtube.com/watch?v=qg2CuHxmuh4&t=413s) | 0.8 s | burst: cheating |
| 13 | Ben Finegold | [2:04](https://www.youtube.com/watch?v=VrqKnaHcONc&t=124s) | 0.8 s | burst: cheating |
| 14 | Piers Morgan | [1:13](https://www.youtube.com/watch?v=gqVYln9IVwk&t=73s) | 0.8 s | burst: cheating. Cut close on the face: Hans Niemann is in the full picture |
| 15 | Anish Giri | [5:56](https://www.youtube.com/watch?v=aGyXmSCkJ5s&t=356s) | 0.7 s | burst: cheating |
| 16 | Lex Fridman | [0:06](https://www.youtube.com/watch?v=OtXjmFj4xXI&t=6s) | 0.7 s | burst: cheating |
| 17 | D.J. Demers | [1:24](https://www.youtube.com/watch?v=ShoKScHCPEE&t=84s) | 0.7 s | burst: cheating? |
| 18 | Joe Rogan | [9:51](https://www.youtube.com/watch?v=Zh7AeWGJ37E&t=591s) | 0.7 s | burst: cheating |
| 19 | Jynxzi | [5:14](https://www.youtube.com/watch?v=KvvnBSmf3oo&t=314s) | 0.5 s | burst: cheating |
| 20 | Danny Rensch, Chess.com | [0:00](https://www.youtube.com/watch?v=o2hBrVsJ9_k&t=0s) | 4.1 s | time to talk about cheating in chess (after 0.9 s of black, at 80% speed) |

**To watch it:** start the `documentary-replay` server and open `http://localhost:8018/documentary_intro.html`. Click or space = play, F = full screen, E = list of the clips. It begins with 9 seconds of black, in which the first players get ready. It plays from YouTube's own player, so it needs internet. Cuts are changed in [documentary_intro.clips.js](documentary_intro.clips.js).

**Checked:** the seconds come from the times of the words in YouTube's automatic captions (Levy Rozman's from the transcript lines), and the pictures were looked at. The full run was checked: every cut within about 0.1 s of the plan. Nobody has listened to the cuts yet.

## Know before using
- **Danny Rensch:** YouTube's title and buttons cover the whole clip, because it is short and starts at the very first second of the video.
- **Fan uploads:** Hikaru's, Eric Hansen's and Bortnyk's clips (ZugzwangEnjoyer) and Magnus's (MovereForYou, from the Joe Rogan podcast) are not from their own channels.
- **Opponents' names** can be read in some clips. Blurred in the film on 1 January 2027 (`documentary_clips_blur.swift`); the browser version still shows them.

- **The burst's seconds** were first taken from the captions and nearly all were wrong (the owner heard it): words began before the cut or lost their end. Now they come from the sound: the hiss of "ch", then the vowel, measured with `listen()` in `documentary_clips.browser.js`.
- **The burst:** several of these eight talk about the Niemann case in the full videos. Only the one word is heard, and Niemann is never on screen.

## Left out, on purpose
- **Wall Street Journal and Karl Jobst** (for the burst): they say the word over pictures, with no face to see.
- **Levy with the Botez sisters,** the owner's choice: a staged prank with smart glasses, no strange move in it.
- **Second clips of the same player,** the owner's choice: no material twice.
- **Daniel Naroditsky,** the owner agrees: died in October 2025 after a year of unproven accusations ([NPR](https://www.npr.org/2025/11/12/g-s1-97572/chess-federation-vladimir-kramnik-daniel-naroditsky-harassment-cheating-death)).
- **Hans Niemann:** in a fast cut about cheating, the face alone reads as an accusation. Better in the bonus part on the report.
- **Ian Nepomniachtchi calling something "fishy"** ([30:46](https://www.youtube.com/watch?v=sW-i4CPCa_w&t=1846s)): it is about how tournaments are organised, not about engine help. The clip in the list is about cheating.
- **Hikaru's "very suspicious game"** ([own channel](https://www.youtube.com/watch?v=k_biWMC3M8E)): the opponent seems to be a named young player.

**Not found:** a moment with GMGauri, or a real game where the Botez sisters meet a strange move.

## Permission
- [YouTube's terms](https://www.youtube.com/static?template=terms) do not allow downloading without written permission from YouTube and the owner of the video, unless the law allows it. [Fair use](https://support.google.com/youtube/answer/9783148?hl=en) has no "a few seconds are fine" rule.
- To ask, for a public version: everyone in the table, or the owner of the original where the clip is a fan upload.
- Without a yes: the same rhythm with our own boards and the pawn-fish, no faces.
