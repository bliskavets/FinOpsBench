"""Add the paper and dataset links once they exist:

python scripts/set_links.py --arxiv 2601.01234 --hf user/FinOpsBench [--card ../hf_dataset/README.md]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TITLE = "FinOpsBench: A Benchmark for Evaluating Agentic LLMs on Financial Analysis Tasks with Tool Use"
p = argparse.ArgumentParser()
p.add_argument("--arxiv", default="")
p.add_argument("--hf", default="")
p.add_argument("--card", type=Path)
args = p.parse_args()
if args.arxiv and not re.fullmatch(r"\d{4}\.\d{5}", args.arxiv):
    sys.exit("The arXiv ID must look like 2601.01234")


def replace(path: Path, pairs: list) -> None:
    text = path.read_text()
    for old, new in pairs:
        if old not in text:
            sys.exit(f"{path}: not found, is the link already set? {old[:60]}")
        text = text.replace(old, new)
    path.write_text(text)


def badge(name: str, label: str, color: str, style: str) -> tuple:
    return f"![{name}](https://img.shields.io/badge/{label}-coming_soon-{color}?{style})", f"[![{name}](https://img.shields.io/badge/{label}-{color}?{style})]"


links_path = ROOT / "scripts/links.json"
links = json.loads(links_path.read_text())
if args.arxiv:
    url = f"https://arxiv.org/abs/{args.arxiv}"
    old, new = badge("Paper", "paper", "A42C25", "style=for-the-badge&logo=arxiv&logoColor=white")
    replace(ROOT / "README.md", [(old, f"{new}({url})"), (f'paper "{TITLE}" (coming soon).', f"paper [{TITLE}]({url})."), ("      year={2027}", f"      url={{{url}}},\n      year={{2027}}")])
    links["arxiv_id"] = args.arxiv
if args.hf:
    url = f"https://huggingface.co/datasets/{args.hf}"
    old, new = badge("HuggingFace", "dataset", "fcd022", "style=for-the-badge&logo=huggingface&logoColor=000")
    replace(ROOT / "README.md", [(old, f"{new}({url})"), ("The dataset will be available on Hugging Face soon. Until then, pass a local copy with `--data`.", f"The data is downloaded from [Hugging Face]({url}) on the first run.")])
    replace(ROOT / "run.py", [('HF_DATASET = ""  # set by scripts/set_links.py', f'HF_DATASET = "{args.hf}"')])
    links["hf_dataset"] = args.hf
if args.card:
    text = args.card.read_text()
    text = text.replace("ARXIV_ID", args.arxiv or "ARXIV_ID").replace('"bliskavets/FinOpsBench"', f'"{args.hf or "bliskavets/FinOpsBench"}"')
    args.card.write_text(text)
links_path.write_text(json.dumps(links, indent=2) + "\n")
subprocess.run([sys.executable, str(ROOT / "scripts/build_site.py")], check=True)
