# Decisions

Only what the owner has decided or agreed to, newest first. Results, plans and open work live elsewhere: [NEXT.md](NEXT.md).
**A decision is never edited away.** When it changes, add a new line and mark the old one "replaced by" with the date.

## Waiting for the owner (proposed, not decided)
- **When to build the pipeline** (proposed 2026-12-26): not the finished product yet. After the correction layer, a thin version for research: one command that takes one player's games and gives the saved tables and a continuous score, with the pieces we have. Each new piece is then added there and tested. An app or website for others would be a separate decision, after the final test on the locked players. Why: the correction layer and the labels can still change what goes in, but a common path keeps the pieces comparable.
- **How the continuous score is used** (proposed 2026-12-26): next to the score we always show how much information it rests on, so that few games do not look like an average player. The threshold is chosen on honest Lichess players, at 1% and 0.1% false positives, and fixed before the 17 locked players are opened.
- **How to be independent of the rating system** (proposed 2026-12-26): the score is in units of evidence (how much more likely with help than without), never in rating points. A site's rating is only a first guess of the player's level, translated to one common scale by a small part per site. Honest games from each site check that the score means the same there. Lichess is only the first site tested.
- **Limits of the page** (proposed 2026-12-26): it calls the pipeline and has no logic of its own; it runs only on this Mac; only the mirror could ever be public.
- **Test bench without the two sliders?** (the owner's doubt, 2026-12-26, to review with the mock-up on 2026-12-27): "helped moves per game" and "help starts at game" could make the tool depend on parameters. Proposed: the detector never receives them; the bench runs many kinds of help by itself, with the way help is used taken from ChessFraud, and shows what is noticed and what is missed.
- **A second score that counts only the 3 most critical moves of each game?** (proposed 2026-12-27): next to the main score, for cheaters who take one move at the right time. It sees them far better, but misses help in runs, flags strong honest players on a low account, and its line from 2400 up is not reliable yet. Proposed: first more honest players from 2400 up, then decide. With 15 games per player (2026-12-28) it passes our bar with Allie, not with Maia-3, so still not settled. [player-score.md](player-score.md)
- **World Rapid and Blitz Championships as very strong honest players** (the owner's idea, 2026-12-27; how to use it is proposed): a separate check of the false alarms at the very top, next to the online players, not instead of them. Played over the board under supervision, so honest play is almost certain. It is a new kind of game for the human models, so the check of the correction layer comes first. Blitz first, rapid second. The size of the download is still to be found out and needs its own yes.
- **How to use Titled Tuesday and other Chess.com prize events played with Proctor** (that we use them is decided, see Goal and scope; the details are proposed, 2026-12-27): the first choice for a second strong honest group, before the World Championships, because it is online blitz. According to [Chess.com](https://www.chess.com/blog/FairPlay/proctor-eliminates-most-cheating-in-prize-events), Proctor became mandatory for all players in prize events on 2 September 2025; Titled Tuesday and Freestyle Friday need it, Bullet Brawl does not ([list](https://www.chess.com/proctor)). Counted on 2026-12-27 (`titled_tuesday_size.py`): 69 Titled Tuesdays since then, at most 164,000 games, about 0.4 GB; 104 in the year before, at most 332,000 games, about 0.8 GB (sizes estimated at 2.4 kB per game). **The comparison before and after Proctor does not work as hoped:** on the same day the time control went from 3+1 to 5+0 and the two events a week became one ([announcement](https://www.chess.com/news/view/new-titled-tuesday-format-esports-world-cup-taketaketake), read as a search summary), so a difference could come from any of the three. Fetching per event works, with moves, clocks, ratings and results (`titled_tuesday_fetch_test.py`, one event of December 2026: 452 of 458 games in two rounds had clock times; 3.3 kB per game, 0.8 kB packed). All 69 events since Proctor: at most 164,000 games, 0.54 GB, packed 0.13 GB. The download is decided (see Data and tests). Proposed: analyse a chosen part, 100 to 200 players with many games each. Only games after that date, only normal chess, no accounts closed since. Chess.com ratings must be translated to Lichess ratings and the human models checked on these games. Possible later: the same event before and after the date, compared as groups, never as an accusation of a player. The size of the download is unknown and needs its own yes.
- **What is needed to finish** (proposed 2026-12-28, the owner wants to wrap up): the list in [NEXT.md](NEXT.md). Left out: World Championships, personal style, the page with four tools; the result then holds for blitz only, unless the rapid score is tested too (the check of the models on rapid is decided, 2026-12-28).
- **Download for the score test on rapid** (proposed 2026-12-28, after both human models passed there): 200 trusted players from the test half of the rapid check, 50 in each group from 800 to 2399, 10 rapid games of 2026 each. About 5 MB, from the size of the blitz games (65 MB for about 28,000 games). One request at a time to Lichess, only the names are sent. It would show whether the 1% line holds in rapid.
- **Shown level as a safeguard** (proposed 2026-12-27): it did not meet both goals with both models, so it does not replace the account's rating. Proposed: keep it next to the main score, and never point at a player whose good play a higher honest level explains. Whether this misses too many cheaters is measured before it goes in.

## Decided

### Goal and scope
| Date | Decision | Why |
|---|---|---|
| 2026-12-27 | **Chess.com is the second site.** First we check how what we have works on Chess.com games, starting with Titled Tuesday played with Proctor. Eventually the entire work should be repeatable for Chess.com. Every download still needs its own yes, with its size | the tool must not depend on one site or rating system; prize events with Proctor give strong online players who are very likely honest |
| 2026-12-27 | **The post about our work is shared only after the final test** on the 17 locked players. Until then [simple](post/simple.md) and [technical](post/technical.md) stay drafts, kept up to date | the main result rests on 30 open players, used for many tests |
| 2026-12-26 | **One page with four tools as tabs:** test bench (insert help into honest games, see when it is noticed), review desk (type a username, see the player's case, games and moves), group view (many players, with the high scores luck would give), mirror (a player's own critical moments, no suspicion score) | the question is what a person should look at next, and how much we could have noticed. rosen-score.vercel.app is inspiration, not a layout to copy |
| 2026-12-26 | **The tool should work independently of any one rating system;** a player's development over time matters more than the rating number | comparing players across rating systems is a known difficulty, to be solved and not built in |
| 2026-12-26 | Research good enough to publish or share, every number checkable | purpose of the project |
| 2026-12-26 | Two objectives: (1) main, a new detection method with human models and critical moments; (2) smaller, rebuild Chess.com's Strength Score as far as published facts allow | |
| 2026-12-26 | Blitz first, rapid second; classical only for Niemann | |
| 2026-12-25 | Online fast games first, classical later | |
| 2026-12-26 | Parked: the check "does the plan continue?" | ChessFraud has only 53 usable cases, enough only for very large effects |
| 2026-12-26 | Parked, not dropped: chat assistants, speedrun test, personal version per player, extra Maia-3 training | |

### How we judge
| Date | Decision | Why |
|---|---|---|
| 2026-12-27 | **CRITICAL, may change: the order of the moves stays in the player score.** An exception to the rule fixed before the test, made after seeing the result; any write-up must say so. **Look at it again** for very high rated players, for anyone who takes only one or two moves per game, and whenever real cheaters turn out to scatter their help. At the latest before the detector is frozen for the final test | light help in runs is noticed far more often (87% against 64%), scattered help slightly less (62% against 66%). The owner expects very strong players to need only one move at the right time: then there is no run to find, and order can only cost. Tested the same day with one and two moves per game, also from 2400 up: by the rule order does not lose, so it stays; it does cost 8 to 17 points against a less careful cheater with one critical move per game. [player-score.md](player-score.md) |
| 2026-12-27 | **One combined score per player is built now,** from what works: Allie's move evidence, the order of the moves in a game, thinking time, several games together. Tested on the open players and the honest Lichess players we already have. | the pieces must be judged together. Design, pass mark and result: [player-score.md](player-score.md) |
| 2026-12-27 | **Labels for marked accounts:** every marked account counts, sorted into groups by facts unrelated to move quality (such as how soon after the last games it was marked, if that can be found out, and many very quick losses). Results are reported per group and say "marked", never "cheater" | choosing only accounts that play like an engine would build our own signal into the label. Remaining limit: Lichess's marks partly come from its own accuracy and timing checks |
| 2026-12-26 | **The detector gives each player a continuous score.** The threshold is chosen only afterwards | keeps all the information; the threshold depends on how many false alarms we accept |
| 2026-12-26 | We judge the **player**, by combining games and, inside each game, the moves; the moments behind an answer are always shown | |
| 2026-12-26 | A high critical moment score is never evidence by itself | everyone meets hard moments |
| 2026-12-26 | A game is read as a series, with help on or off | help comes in runs |
| 2026-12-26 | Nothing about who cheats when is hard-coded; we look for several patterns and each stays only if it adds something | |
| 2026-12-26 | Every variable is saved, for every move | patterns may only show over many games |
| 2026-12-26 | The comparison with others is always kept; a player's own past may only add suspicion, never remove it | someone who always cheated looks normal next to their own past ([strength-jump.md](strength-jump.md)) |
| 2026-12-25 | Compare players with their own past **and** with others at their rating | the past alone fails for someone who always cheated or studies seriously |
| 2026-12-25 | *(the three answers replaced on 2026-12-26 by the continuous score, first line of this table; "no fixed number of games" stays)* No fixed number of games; three answers: suspicious, nothing unusual, not enough information | |
| 2026-12-25 | Account age decides whom to check first; it is never evidence | |

### Critical moments
| Date | Decision | Why |
|---|---|---|
| 2026-12-27 | **Playing style** may enter a player's history and drift over time. A drastic change adds a little suspicion only when the main evidence rises too; **style never flags anyone alone, and never clears anyone** | a coach, a new opening or a shared account can change it honestly; a selective cheater keeps his own style |
| 2026-12-27 | **Style, second look:** go deeper with more habits, and only with stronger players; low rated ones are dropped. Continues after the first test, whose rule was to stop | the first test had three simple habits and few games; strong players are where the owner and the chess pro expect a style ([playing-style.md](playing-style.md)) |
| 2026-12-27 | **Style, first test:** can 28 honest players be matched from their first five months to their last five by their choices alone? Trades, pawns, risk first; lower and higher ratings both. If not clearly better than guessing, we stop there | without a stable style, "drastic change" means nothing ([playing-style.md](playing-style.md)) |
| 2026-12-27 | **Judge a player at the level he shows, not at his account's rating:** which honest rating explains his moves best, and does anything remain that no honest rating explains? Built before part 3 of the composite | our best score flags about half of the real strong players on a low account ([critical-moments.md](critical-moments.md)) |
| 2026-12-27 | **Go deep on critical moments,** in the order of [critical-moments.md](critical-moments.md): the selective cheater, the contrast, a better definition, the shock | so far only one definition with one question was tested |
| 2026-12-26 | Every position gets a critical moment score: three parts scored apart, weights learned from data ([critical-moments.md](critical-moments.md)) | |
| 2026-12-22 | Two definitions, critical-E and critical-ES, compared on data before we choose | |
| 2026-12-22 | Near-equal engine moves share the credit | |
| 2026-12-22 | Time counts: the clock can change whether a position is critical, thinking time changes the evidence | |
| 2026-12-22 | "Unreliable" positions are a separate question, only about computing | |

### Data and tests
| Date | Decision | Why |
|---|---|---|
| 2026-12-28 | **Rapid is checked now, too:** do Allie and Maia-3 fit honest rapid players on Lichess? No download, games already here (`rapid_check.py`). The score test on rapid is a later step with its own yes, because it needs several games per player | rapid had been left out of the list to finish; that was a proposal, never the owner's decision (blitz first, rapid second) |
| 2026-12-28 | **All remaining steps are done one after the other** ([list](NEXT.md)): score test on titled players up to 3199, ordinary Chess.com players (model check, a correction if needed, score test), a cheater with lc0, marked Lichess accounts. Each has its reading fixed before the result. Not included, still the owner's: the final rules (step 6), and any new download, with its size. The 17 locked players are opened only after those rules are fixed | the owner wants to wrap up with a Lichess and a Chess.com system; asked for a proper estimate first |
| 2026-12-28 | **The installed lc0 may be run for a speed trial**, locked in: no internet, no personal files. The test itself is one of the steps agreed above and was announced as last in the queue | It is a compiled program that could not be read; the test shows whether help from another kind of engine is noticed too |
| 2026-12-27 | **All 69 Titled Tuesdays since Proctor became mandatory (2 September 2025) are downloaded** from Chess.com, about 0.13 GB. The events before that are left out for now. Order agreed for the night: first the Lichess honest set (5 games per player), then a small check of the human models on Titled Tuesday, one game per player, then more Lichess games. The full test of our score on Chess.com only if that check passes, **judged for each rating group alone,** because very strong grandmasters play there and an average would hide them. Players whose account was closed later are left out | strong players online, very likely honest, all with the same time control; before, both the time control and Proctor were different |
| 2026-12-27 | **Titled Tuesday players from 3200 up count as honest, almost certainly** (the owner, before any result of the check). So if a model or our score finds them suspicious, we look for the fault in our tool first | they would lose their reputation. Counted the same day (`titled_tuesday_closed.py`): 78 players, 69 of them grandmasters, 0 accounts closed later (0.0 to 4.6%). A title alone protects less: all 11 accounts closed for fair play in the 69 events had one, 7 of them below 2500 |
| 2026-12-28 | **First the 1% line is built from real honest players** instead of accounts mixed from many people's games, and tested on others. **Then the human models get their own correction for Chess.com** (its scope: replaced by the next line). One after the other, nothing to download | with 15 games per player the line does not hold with Maia-3 below 2400 ([player-score.md](player-score.md)); on Chess.com no rating group passed the check ([correction-layer.md](correction-layer.md)) |
| 2026-12-28 | **The correction learned on Titled Tuesday is only for strong titled players in 5-minute events like these,** not for all of Chess.com. It starts from the Lichess correction and changes it only as far as these games require. Ordinary Chess.com players of all levels are a separate, later step, with its own download and its own yes; until then our score judges none of them | the owner's doubt: these are tournaments of titled players. A correction trained on them could pass our test and still be wrong for a normal player |
| 2026-12-28 | **The Kaggle set of 981,618 Chess.com games from 2023 is downloaded** (578 MB, public domain) for the check on ordinary Chess.com players; then Chess.com is asked about the accounts of about 1,500 of them. Steps and stop rules: [chesscom-ordinary-plan.md](chesscom-ordinary-plan.md) | the owner's idea to look on Hugging Face and Kaggle; Chess.com's own player lists hold few trusted and no strong players |
| 2026-12-28 | **Newer games are fetched from Chess.com for ordinary players rated 2000 to 2399:** rated blitz from five months of 2026, trusted players only, about 120 of them | the Kaggle set has only 15 players there with enough games. Limit: their games are from 2026, those of the lower groups from 2020 to 2023 |
| 2026-12-28 | **Up to 1,000 more accounts of the Kaggle set are looked up at Chess.com,** 250 in each group from 400 to 1999. The set had 819: only 69 more from 1600 to 1999 | the first 250 gave 49 to 75 trusted players per group, 100 were planned |
| 2026-12-28 | **Newer rated blitz games of 2026 are fetched also for the 464 trusted Chess.com players rated 400 to 1999** | the Kaggle set leaves only 31 to 43 players per group once a game must be a year after joining ([why](chesscom-ordinary-plan.md)); all groups then hold rated games of the same months |
| 2026-12-27 | **The larger honest set is downloaded and analysed:** 300 trusted players, 100 of them from 2400 up, 20 blitz games from each of 5 months of 2026. Analysed in rounds of 5 games per player, as far as one night allows; results after few rounds are interim | checking a 1% false alarm rate needs many players more than many games ([player-score.md](player-score.md)) |
| 2026-12-26 | Real cheating first: ChessFraud | the only public set where the truth is known move by move |
| 2026-12-26 | ChessFraud split by player: 32 open, 17 locked. The locked ones are opened once, for the finished detector | |
| 2026-12-26 | Patterns are confirmed by rotating the open players in four fixed groups ([patterns.md](patterns.md)) | luck |
| 2026-12-26 | From ChessFraud we learn only when and how help is used; honest play is learned from Lichess | volunteers were allowed to cheat |
| 2026-12-26 | Between games: honest players first, with help inserted from a chosen date. Pilot approved: 30 trusted players, 100 blitz games each over 10 months ([between-games-plan.md](between-games-plan.md)) | the truth is known without marked accounts |
| 2026-12-26 | The marked accounts' games of May 2026 (995 MB) are compressed as `.zst` once the deep searches are done; the original goes only after the copy is shown to unpack to the same file | saves space; our Lichess reader already reads `.zst` |
| 2026-12-26 | The two Gigabase archives are kept | a larger honest group later |

### Models and engines
| Date | Decision | Why |
|---|---|---|
| 2026-12-27 | **Blitz from 2400 up can be judged:** Allie with its correction there, as it is below. Maia-3 corrected everywhere | on 220 unseen strong players both are right once corrected ([correction-layer.md](correction-layer.md)) |
| 2026-12-27 | **Allie is used without a correction for blitz up to 2399;** Maia-3 keeps its layer. The check stays mandatory for every new kind of game | on 812 unseen players the layer changes nothing for Allie ([correction-layer.md](correction-layer.md)) |
| 2026-12-27 | *(replaced by the line above, same day)* **From 2400 up in blitz the detector says "cannot judge"** until we have more honest strong players. The download needs its own yes, with its size | both models expect too little of them, and we have only 56 |
| 2026-12-26 | **Maia-3 always runs next to Allie,** on every set, and results are reported for both | a check that a result does not depend on one model; Maia-3 is fast, and was not trained on our honest games of November 2025 |
| 2026-12-26 | *(Maia-3's part replaced by the line above, same day)* **Allie is the main human model.** Maia-3 for sets too large for Allie, and as a cross-check on the pilot. "Ponder" is dropped | Allie predicts human moves best in all eight groups of fresh Lichess games, but is about 12 times slower ([allie-test.md](allie-test.md)) |
| 2026-12-26 | The chess pro uses Maia-3; Maia-1 is deleted, its results and scripts stay | predicts better in every rating group, and not limited to 1100-1900 ([chess-pro-test.md](chess-pro-test.md)) |
| 2026-12-26 | "Ponder" is deleted, its results and scripts stay; Maia-2 is kept | dropped; the download script can fetch it again |
| 2026-12-26 | Wait with Maia4All; nothing is downloaded for now | needs many older games of the same players |
| 2026-12-25 | *(main model replaced by Allie, 2026-12-26)* Maia-3 is the main human model, Otter the second opinion | best in rapid and blitz; Otter sees the clock ([otter-test.md](otter-test.md)) |
| 2026-12-25 | Our own human model is a correction layer (mandatory), not a new network; extra Maia-3 training and a personal version are optional | |
| 2026-12-22 | lc0 is the second engine | |
| 2026-12-26 | The Stockfish 15 program is deleted; its results and scripts stay | not used and never approved; its download script can rebuild it |
| 2026-12-26 | Stockfish 15 (2022) is dropped | it fits Chess.com's scores worse than our engine |

### Strength Score
| Date | Decision | Why |
|---|---|---|
| 2026-12-26 | At most three serious attempts, then write up and stop. The third is the last: the frozen formula on 11 other players | against tuning until it fits |
| 2026-12-26 | If the third gives reasonable results: conclude. If it works only for Niemann: discuss together. No new tuning | |
| 2026-12-26 | Only over-the-board tournament games count | that is what the published scores measure |

### How we work
| Date | Decision | Why |
|---|---|---|
| 2026-12-26 | Decisions are kept in this file, apart from the notes | they are too important to get lost |
| 2026-12-26 | Whatever comes in from outside is checked for what it does before use, in all projects; scripts we write are not downloads ([security.md](security.md)) | |
| 2026-12-26 | Maia-3, Maia-2 and Allie run locked in, without internet or personal files | |
| 2026-12-26 | No new heavy work until the three deep searches are done; the pilot analysis waits too | |
| 2026-12-26 | Search queue: masters, then honest blitz games, then the 11 players | the blitz games serve the main objective |
| 2026-12-21 | All code is saved as a script before it runs, and logged in [CODE-LOG.md](CODE-LOG.md) | every number can be traced |
