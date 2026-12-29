# Chess.com Fair Play (what is public, updated 2026-12-25)

The methods are confidential. This is what Chess.com itself has published; none of it can be checked independently.
Sources: [fair play page](https://www.chess.com/fair-play) (updated Aug 2026), [Fair Play blog](https://www.chess.com/blog/FairPlay),
[titled review process](https://www.chess.com/blog/FairPlay/titled-review-process-explained), [Proctor results](https://www.chess.com/blog/FairPlay/proctor-eliminates-most-cheating-in-prize-events),
[100,000 closures a month](https://www.chess.com/blog/FairPlay/breaking-down-100-000-closures-a-month), and the [2022 Niemann report](niemann-report.md), the most detailed one.

## How it works
1. **Automatic screening.** "Over 100 gameplay factors" plus behaviour and account data. New accounts are checked more often.
2. **Strength Score** (0–150): similarity to the engine's moves over several games, ignoring rating. Compared with the player's own past and with peers.
   About 100 is the most they have measured for a human over several games; pure engine play gives 125–150.
3. **Automatic ban** when the combination is "extremely improbable". 85% of closures in early 2025, **98% in Nov 2026**.
4. **Human review** for unclear cases. Titled players go to an eight-person committee and are closed only if the vote is **unanimous**.
5. **Selective cheating:** a new automatic ban aimed at people who cheat only in some games was announced in [May 2026](https://www.chess.com/blog/FairPlay/fair-play-update-may-2026). No details.
6. **Proctor**, mandatory in prize events since Sept 2025: two cameras, audio, desktop and running programs. They report one case of engine use on it from June to Dec 2025.

## Numbers
| Month | Accounts closed | Titled | Automatic |
|---|---:|---:|---:|
| [Jan 2026](https://www.chess.com/blog/FairPlay/fair-play-update-january-2026) | 152,000 (0.52% of active users) | 11 | |
| [May 2026](https://www.chess.com/blog/FairPlay/fair-play-update-may-2026) | 164,000 | 20 | |
| [Oct 2026](https://www.chess.com/blog/FairPlay/fair-play-update-october-2026) | 281,992 (nearly 60,000 from bot attacks) | 15 | 96.7% |
| [Nov 2026](https://www.chess.com/blog/FairPlay/fair-play-update-november-2026) | 435,910 (their record) | 17 | 98% |

July 2025: median of 52 games before closure; nearly 40% of closed accounts were at most two weeks old.

**No false positive rate is published.** They granted 0.2% of about 28,000 appeals in early 2025, but that only counts people who appealed, judged by the same team.

Outside reviews they cite: a Harvard statistician (2016) and US Chess (2020), on their [fair play page](https://www.chess.com/fair-play). We found no published results.
A new kind of help, chat assistants that watch the screen (the Lacy case, Dec 2026): [llm-assistance.md](llm-assistance.md).
Our criticisms and a reconstruction of the Strength Score: [chesscom-critique.md](../chesscom-critique.md).

## Implications for us *(decided 2026-12-25, see `docs/DECISIONS.md`)*
- New accounts are a large share of cheaters: use account age to decide whom to check first, never as evidence, and do not take honest players only from old accounts.
- No fixed number of games; "not enough information" is a valid answer.
- Compare a player with **their own past** and with others at their rating.
