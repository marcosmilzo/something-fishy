# Audit before publishing: are we doing anything bad?
*29 December 2026. A careful reading, not legal advice. Pages were read that day; our own files were searched for names, addresses, keys, links and borrowed code.*

**In short:** nothing has been published, and the repository is private. Most of the material is fine with the right credits. **The open problem is Chess.com's terms.** They touch two things we did: collecting games with a program, and rebuilding the Strength Score.

**Decided on 30 December:** Chess.com's games stay out of everything we publish. The Strength Score stays, from the public report only. A small risk remains there: see part 2.

## What to do before anything goes public

| | Material | Verdict | What to do |
|---|---|---|---|
| 1 | **Chess.com games and accounts, fetched by our scripts** | **not clear** | **left out** (decided) |
| 2 | **The rebuilt Strength Score** | **not clear** | stays (decided); say "similar numbers", never "their formula" |
| 3 | **Tournament games from Lumbra's Gigabase** (behind the Strength Score test) | non-commercial only | no ads or payment on that part, or ask the author; credit it |
| 4 | Real people | careful | keep to the rules below |
| 5 | Chess pieces by Colin M.L. Burnett | fine | credit and notice |
| 6 | Allie | fine | credit |
| 7 | Maia-3 | fine for showing results and a few lines of code | credit; do not pass on the model file |
| 8 | ChessFraud | fine | credit, licence, say that we changed it |
| 9 | Lichess games | fine | a credit is polite, not required |
| 10 | Stockfish | fine | credit |
| 11 | Papers, FIDE decision | fine | reference; the PDFs stay on the laptop |
| 12 | AI use | fine | say it openly, as the script does |

## 1. Chess.com games and accounts
**What we did.** Our scripts asked Chess.com's public data service for Titled Tuesday events, newer blitz games of ordinary players, and account status. One script read 71 public profile pages of closed accounts. We then used the games to fit and check a correction. **The assistant wrote these scripts and did not read the user agreement first. That was a mistake.**

**What the pages say**
- [User agreement](https://www.chess.com/legal/user-agreement) (updated 25 March 2026), 4.D: no automated or AI tools to collect content for developing a model or dataset; other such use needs written permission. 4.C and 2.D also forbid robots and data mining.
- The same agreement, 2.C: a user's public game record may be used by anyone for many purposes.
- [Public data service](https://www.chess.com/news/view/published-data-api): offered to the public, with a contact for questions (legal@chess.com).
- We found nothing that explains how these fit together.

**So:** the service exists to be used, but our purpose is close to what 4.D forbids. The profile pages were not even part of the service.

**From now on**
- No more automated collecting from Chess.com.
- Until there is an answer, the public version uses ChessFraud and Lichess. **The final test and the main results do not need Chess.com's games.**
- The Kaggle set is listed as public domain, but its games come from Chess.com too. Treat it the same way.

## 2. The Strength Score
We used the numbers printed in a public report and public tournament games. We did not touch their software. But 4.C forbids reverse engineering of the "Services", including an underlying idea or algorithm. Whether a published report counts is not stated.

If it is shown: say "a formula that gives similar numbers", never "their formula". Here, use the name Chess.com as plain text only, no logo, board colours or piece designs.

**The logo in chapter 0a** (owner, 2026-12-31): Chess.com offers its logos for use in content on its [brand page](https://www.chess.com/article/view/chess-com-brand-resources). [Its rules](https://support.chess.com/en/articles/8709017-what-kind-of-content-can-i-stream-or-post): do not change them, do not look sponsored or endorsed, not in content that promotes or explains how to cheat, free content only. We use the file unchanged and say what its own report says. Before publishing: add "Not made with or approved by Chess.com or Lichess" to the credits. Lichess's logo may only be used to refer to lichess.org, which is what we do.

## 3. Real people
- **Hans Niemann and Magnus Carlsen** are named in the chapter on known methods only, with facts from the report and FIDE's decision. "Likely cheated" is always said as Chess.com's finding. The missing evidence over the board is always said with it. Eleven other top players are named once, as the group the formula was tested on. Our own numbers never judge a player.
- **Ken Regan:** always say "our version of the method". It was made for long games.
- No account names are in the film's pages. Two titled players were named in one line of the notes about conflicting dates; the names were removed on 29 December. They remain in the Git history.
- **On the laptop** there are files with user names and account status, including accounts closed for fair play. They are not in the repository. They should be deleted once the project is finished; that is the owner's decision.
- The volunteers appear without names or pseudonyms. They agreed to take part and were paid.

## 4. Not checked
- Lichess's terms of service: the page refused our reader. We used the open database and the official interface, one request at a time.
- Section 7 of Chess.com's agreement was only read as a summary, and the Fair Play and Community policies not at all.
- The licence of the Maia-3 23M model file: its page points to the repository, whose code is AGPL-3.0.
- The pictures in the history (our own slides and logos) were not read by the search in part 5.
- The licence page was read for one chess piece. The set is described the same way in the [python-chess documentation](https://python-chess.readthedocs.io/en/latest/svg.html).

## 5. The history on GitHub, searched on 1 January 2027
`scripts/analysis/history_names.py`: 1,526 versions of files, 284 commit messages, the pull requests and issues, against about a million account names and 3,813 tournament players from our local data. A second search lists every full name in a line about cheating, read by the assistant.

- **No keys or passwords, no list of accounts, nobody called a cheater by us.** The names that are there are public figures: the players of the clips, Niemann's report and the group the Strength Score was tested on.
- **Only in old versions:** two players in a line about dates that differ in Chess.com's report. They were Niemann's opponents, not accused.
- **One account name of a top player** as a test address in `titled_tuesday_fetch_test.py`, still there.
- **Ten links to ordinary Lichess games** in `chess-pro-test/key.json`; they lead to the players' names. Nothing is said about them.
- **The owner's work address** is the author of two merge commits of 28 December (#1 and #3).
- **Chess.com:** six scripts that collect from it, and 49 files that mention Titled Tuesday or the ordinary accounts, some with results. A public repository would show them, against the decision of 30 December to keep those games out of what we publish.

**Proposed, not decided:** keep this repository private under another name, and publish a fresh copy without history under `something-fishy`, without the Chess.com part, the account name and the ten links.

## Credits to put on screen and in the description
> **Games with help:** ChessFraud, Linich et al., KDD 2026, https://doi.org/10.1145/3770855.3817587, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Selected and analysed by us.
> **Honest games:** Lichess open database, CC0.
> **Human models:** Allie, © 2026 Yiming Zhang, MIT. Maia-3, CSSLab, University of Toronto, code AGPL-3.0, https://github.com/CSSLab/maia3
> **Engine:** Stockfish, GPL-3.0, https://stockfishchess.org
> **Tournament games:** Lumbra's Gigabase, Michael Jansen, CC BY-NC 4.0 *(only if the Strength Score is shown)*
> **Chess pieces:** Colin M.L. Burnett (Cburnett), used under the BSD licence, https://commons.wikimedia.org/wiki/Category:SVG_chess_pieces
> **Code** written with Claude, an AI.

The pieces come under several licences and we may choose one. With BSD, copy its notice from the [file page](https://commons.wikimedia.org/wiki/File:Chess_plt45.svg) into the description.

[YouTube's rule](https://support.google.com/youtube/answer/14328491) asks for a label on realistic AI-made scenes. Drawings like ours and help with the script do not need it. A computer-made voice would need a new look.

## A question to Chess.com, if the owner wants to ask
*A draft, not sent. Address given on their data service page: legal@chess.com.*

> Hello, for a private, non-commercial project I used your public data service to collect public blitz games, and tested a statistical model for finding engine help on them. I also compared a simple formula with the Strength Scores printed in your public report of October 2022. Before I publish anything, I would like to ask: may I show summary results, without player names, in a video and a written post? I am happy to show you both first.
