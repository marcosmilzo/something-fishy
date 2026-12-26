# Paper PDFs

Full texts of the sources reviewed in `docs/literature/`. **PDFs here are gitignored**
(publisher copyright), so they live only on this machine; this README is committed.
Name files as shown below so the notes can refer to them.

## Have
| File | Paper |
|---|---|
| `regan-biswas-2013.pdf` | Regan & Biswas, "Psychometric Modeling of Decision Making Via Game Play", IEEE CIG 2013 |
| `regan-research-overview.pdf` | Regan, "Human Decision Making (At Chess) – Research Overview" |
| `regan-stlouis-2024.pdf` | Regan, "Cheating Detection and Player Estimation", St. Louis Chess Conference talk, Oct 2024 |
| `iavich-kevanishvili-2024.pdf` | Iavich & Kevanishvili, "Detecting Fair Play Violations in Chess Using Neural Networks", IVUS 2024 (CEUR-WS Vol-3885) |
| `chesscom-niemann-report-2022.pdf` | Chess.com, "Hans Niemann Report", Oct 2022, 72 pages. Notes: [niemann-report.md](../niemann-report.md) |
| `fide-edc-carlsen-niemann-2023.pdf` | FIDE Ethics & Disciplinary Commission, decision in case 2/2023 (Carlsen / Niemann) |
| `chessforensics-2026.pdf` | Mirandola, "ChessForensics: Bayesian Detection of Engine Assistance in Competitive Chess", Nov 2026. Notes: [chessforensics.md](../chessforensics.md) |

## Wanted (couldn't access)
| Save as | Paper | Where to look | Why it matters |
|---|---|---|---|
| `barnes-hernandez-castro-2015.pdf` | Barnes & Hernandez-Castro, "On the limits of engine analysis for cheating detection in chess", *Computers & Security* 48:58–73 (2015), DOI 10.1016/j.cose.2014.10.002 | ScienceDirect via a library; University of Kent repository (KAR) may have an author copy | Only critique with numbers: false positives in pre-engine games, engine reproducibility |
| `laarhoven-ponukumati-2022.pdf` | Laarhoven & Ponukumati, "Towards Transparent Cheat Detection in Online Chess: An Application of Human and Computer Decision-Making Preferences", Computers and Games 2022, LNCS 13865, pp. 163–180 | Springer (DOI 10.1007/978-3-031-34017-8_14); Laarhoven's homepage (thijs.com) | Closest prior work to our human-vs-engine preference approach |
| `regan-haworth-2011.pdf` | Regan & Haworth, "Intrinsic Chess Ratings", AAAI-11 (2011) | AAAI proceedings (ojs.aaai.org); Reading CentAUR item 19778 (blocks bots, open in a browser) | Original IPR paper; MM/AE methodology details |
| `nn-approach-chess-cheat-2025.pdf` | "A Neural Network Approach to Chess Cheat Detection" (Springer chapter, 2025) | Springer, DOI 10.1007/978-3-031-84263-4_12 | Possibly a fuller version of the Iavich & Kevanishvili work; check labels and metrics |
| `cnn-lstm-rating-estimation-2025.pdf` | "Chess Rating Estimation from Moves and Clock Times Using a CNN-LSTM" (Springer chapter, 2025) | Springer, DOI 10.1007/978-3-031-86585-5_1 | Rating from moves + clocks: a "performs above rating" signal |
| `patria-2021.pdf` | Patria et al. (2021), ML cheat detection (exact title unknown; cited by Oxera at 52–57% out-of-sample) | Google Scholar "Patria chess cheating 2021" | The one ML study reported as failing; useful negative result |
| `chessfraud-kdd2026.pdf` | Linich, Lepin et al., "ChessFraud: Exploring the Capabilities of Human-Aligned Models for Cheating Detection in Online Chess", KDD 2026 | ACM DL, DOI 10.1145/3770855.3817587 (likely open access) | **First priority.** Real ground-truth benchmark; baselines to beat. Notes so far: [chessfraud.md](../chessfraud.md) |

Lower priority (open access, can be fetched when needed): Maia (arXiv 2006.01855), Maia-2 (2409.20553),
Chessformer/Maia-3 (2605.19091), Otter (2608.05206), Keren (2601.05386).
