"""What are the Hugging Face finds that look closest to our work? Prints each description, size and file types. Text only: downloads no model.

    uv run python scripts/analysis/huggingface_cards.py > data/analysis/huggingface_cards.txt
"""

import re
import time

import httpx

ITEMS = {
    "models": ["UofTCSSLab/Maia3-23M-ponder", "UofTCSSLab/Maia3-79M", "UofTCSSLab/Maia3-5M", "yimingzhang/allie-2.1", "adi1813/chess-human-predictor", "sruly/human-chess-mlx", "anonthedev/elotwin-maia3-lora",
               "gliucode/chess-elo-guesser", "chesslab/elo"],
    "datasets": ["rowan-dauria/cheatbench-chess", "lilvjosephtang/maia4all", "mcmcmcmc/maia3-training-data", "Srihari9221/Behavioural-Patterns-in-Online-Chess", "davidlitman/lichess-blunder-dataset", "yimingzhang/allie-2.2-data"],
    "spaces": ["Lamtay111/chesscheat", "Lamtay111/chesscheatingdetect", "Lamtay1111/CHess_cheat1", "baxshilloyevmurodbek/ai-vs-human-chess-tuzoqchess-pro"],
}
with httpx.Client(follow_redirects=True, timeout=30) as web:
    for kind, names in ITEMS.items():
        for name in names:
            info = web.get(f"https://huggingface.co/api/{kind}/{name}", params={"blobs": "true"})
            print(f"\n\n######## {kind}: {name}")
            if info.status_code != 200:
                print("not available:", info.status_code)
                continue
            x = info.json()
            files = sorted(((f.get("size") or 0, f["rfilename"]) for f in x.get("siblings", [])), reverse=True)
            print(f"updated {x.get('lastModified', '')[:10]} | downloads {x.get('downloads')} | licence {(x.get('cardData') or {}).get('license')} | {sum(s for s, _ in files) / 1e6:.0f} MB in {len(files)} files")
            print("largest:", ", ".join(f"{n} {s / 1e6:.1f} MB" for s, n in files[:6]))
            card = web.get(f"https://huggingface.co/{'' if kind == 'models' else kind + '/'}{name}/raw/main/README.md")
            text = re.sub(r"\A---.*?\n---\n", "", card.text, flags=re.DOTALL) if card.status_code == 200 else "no description"
            print(text[:3500])
            time.sleep(0.3)
