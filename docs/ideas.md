# Ideas for further work

What could be done next, collected on 2027-01-01 when the film was finished. Only the first is decided; none is started. The detector stays frozen: a change to it is a new version, and needs new test players, because the 17 locked ones have been used.

This page is the source. The open items on GitHub are made from it with `scripts/analysis/ideas_to_github.py`, one per heading. What was already tested and dropped is in [detector-design.md](detector-design.md#what-we-tested-and-left-out).

## Rapid games in the command
- **Question:** can the command also judge rapid games, Lichess 800 to 2399?
- **What we know:** decided, not built. Both human models fit there with a correction of their own, and the score works, but it catches less than in blitz ([player-score.md](player-score.md), [correction-layer.md](correction-layer.md)).
- **First step:** add the rapid correction to the command, with a clear note that it catches less.
- **Needs:** nothing new; the games are already here.

## A cheater whose rating has already risen
- **Question:** how much harder is a cheater to notice once help has raised the rating?
- **What we know:** not measured. Our made-up helpers keep their honest rating, so our results may look too good.
- **First step:** give the made-up helpers a raised rating, run the human models again and compare.
- **Needs:** computing time only.

## A fairer count for short games
- **Question:** can the comparison be equally fair to players with short games?
- **What we know:** the count still leans a little against them ([peer-review.md](peer-review.md), problem 1). We stopped there, to avoid fitting it to the same 279 players.
- **First step:** a new and larger group of honest players, used only for the count.
- **Needs:** more games of honest players, 100 each if possible. That would also help with light help over a long time, which needs more than 25 games to show.

## Help that stopped, or came only in the middle
- **Question:** can we notice help that lasted only for a stretch of games?
- **What we know:** the score assumes that help goes on until the newest game. Help that stopped halfway is mostly missed ([player-score.md](player-score.md)).
- **First step:** let the help also end at some game, and check what this costs in false alarms, since more possible stretches give luck more chances.
- **Needs:** nothing new for a first test.

## Do strong players cheat at critical moments?
- **Question:** does a strong player take help only when it counts, one move per game?
- **What we know:** one careful move per game is nearly invisible to us. ChessFraud shows no sign that stronger players choose more critical moments, but they are volunteers and that says little about masters ([critical-moments.md](critical-moments.md)).
- **First step:** ask which honest rating explains a player's ordinary moves best, then whether the critical moments fit that rating.
- **Needs:** games of strong players with known help for a real answer. We have not found any.

## Does the plan continue after a borrowed move?
- **Question:** does a player's level drop right after one deep move that was not theirs?
- **What we know:** parked, not dropped: only 53 usable cases in ChessFraud ([detector-design.md](detector-design.md)).
- **First step:** look for more real games where the helped moves are known.
- **Needs:** such games.

## One player's own style
- **Question:** is a player better compared with their own past than with others of the same rating?
- **What we know:** our simple habits (trades, attack and so on) recognise few players ([playing-style.md](playing-style.md)). Maia4All learns one player with 128 numbers, but its gain is small: in its authors' test, from 52.2% to 53.5% of moves found with 800 of the player's moves ([github-and-datasets.md](literature/github-and-datasets.md)).
- **First step:** try it on honest players with many games: does it recognise them?
- **Needs:** a download with a security check, and older games of the same players. Training Maia-3 further would put the result under its licence, AGPL-3.0.

## Help from a chatbot
- **Question:** do language models leave their own fingerprint, different from a chess engine's?
- **What we know:** only an idea ([llm-assistance.md](literature/llm-assistance.md)).
- **First step:** ask two or three of them for a move in about 1,000 stored positions, and measure how often they agree with Stockfish, with Maia and with each other. Never against real people.
- **Needs:** paid access to these models.

## Very strong honest players
- **Question:** how many false alarms are there among the very best?
- **What we know:** our corrections are weak from 2400 up, because there are few trusted players ([correction-layer.md](correction-layer.md)).
- **First step:** use the World Rapid and Blitz Championships, played under supervision. First check that the human models fit games over the board.
- **Needs:** a download; its size is not known yet.

## Do real cheaters behave like our helpers?
- **Question:** do real cheaters use help the way the volunteers and our made-up helpers do?
- **What we know:** unknown. It is the largest gap in all our detection results. Marked accounts cannot settle it: a mark can have other reasons, and may itself come from accuracy.
- **First step:** look for published cases where the player admitted it and said how.
- **Needs:** good cases. Results only as groups, never about a named account.

## A page with the four tools
- **Question:** would a simple page make the detector easier to use than a command?
- **What we know:** there is a [mock-up](mockup/index.html), with invented numbers.
- **First step:** a page that only calls the command and shows its answer, on this computer.
- **Needs:** a decision on what it may show. A public tool that scores other people's accounts can do harm.
