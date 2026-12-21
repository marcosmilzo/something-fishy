# Chess.com Fair Play (what is public)

Sources: [Cheating and Fair Play on Chess.com](https://www.chess.com/article/view/chess-com-fair-play-and-cheat-detection) (updated 25 Aug 2026; Q1 2025 figures), [news: 100k accounts closed per month](https://www.chess.com/news/view/100k-accounts-closed-anti-cheating-systems-improve) (15 Jul 2025), [FairPlay blog: breaking down 100,000 closures a month](https://www.chess.com/blog/FairPlay/breaking-down-100-000-closures-a-month) (15 Jul 2025).

- **Methods:** "over 100 gameplay factors" plus "statistical algorithms" to detect "overperformance". Also uses behavioural factors and account data. Detection specifics are "highly confidential".
- **Automation:** ~85% of closures happen without human review. Titled players get panel review with manual game review.
- **Scale:** Q1 2025: ~20M games/day analysed, ~314k closures (~105k/month), 34 titled players. ~28k appeals with 0.2% granted. Jul 2025: >100k closures/month, about 0.3% of monthly active users, 30-person team.
- **Speed and targets:** median 52 games before closure (down from 63 in Dec 2024); closures possible on fewer than 10 games. **~40% of closed accounts were ≤2 weeks old.**
- **False positives:** no rate published; they claim "a very small number of false positives".

## Implications for us
- New accounts are a big share of cheaters, so account age at game time is a useful feature, and our negatives shouldn't be biased toward old accounts only. We need to check how this interacts with our "long-standing unmarked" negative rule.
- Cheaters get caught after a few dozen games, so a per-player model needs to work from ~10–50 games.
- The appeal rate (0.2% granted) is not a false-positive rate, so don't cite it as one.
