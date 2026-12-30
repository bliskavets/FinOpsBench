"""Evaluate a model on FinOpsBench.

python run.py --part ledger  --model gpt-4.1
python run.py --part filings --model gpt-4.1
"""
import argparse
import asyncio
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "ledger"), str(ROOT / "filings")]

HF_DATASET = ""  # set by scripts/set_links.py
OPENROUTER = "https://openrouter.ai/api/v1"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--part", choices=["ledger", "filings"], required=True)
    p.add_argument("--model", required=True, help="model name; openrouter/<vendor>/<model> goes through OpenRouter")
    p.add_argument("--protocol", choices=["native", "react"], default="native", help="native tool calling or ReAct")
    p.add_argument("--api_base", help="any OpenAI-compatible endpoint, e.g. http://localhost:8000/v1 for vLLM")
    p.add_argument("--judge_model", default="o4-mini", help="Ledger only: model that compares the answers")
    p.add_argument("--judge_api_base", help="Ledger only: OpenAI-compatible endpoint for the judge")
    p.add_argument("--data", default=HF_DATASET, required=not HF_DATASET, help="Hugging Face dataset or a local copy of it")
    p.add_argument("--limit", type=int, default=0, help="run only the first N tasks (0 = all)")
    p.add_argument("--num_workers", type=int, default=8)
    p.add_argument("--output_dir", type=Path, default=ROOT / "logs")
    return p.parse_args()


def run_ledger(args: argparse.Namespace, name: str) -> float:
    from datasets import load_dataset
    from finops_ledger.evaluation.run_eval import Config, EvaluatedDatasetItem, evaluate
    from finops_ledger.types import Message

    rows = load_dataset(args.data, "ledger", split="test")
    rows = rows.select(range(min(args.limit or len(rows), len(rows))))
    items = [EvaluatedDatasetItem(user_role=r["user_role"], query=r["query"], schema_sql=r["schema_sql"], data_sql=r["data_sql"],
                                  expected_output=r["expected_output"],
                                  agent_dialog=[Message(role="assistant", content=r["reference_answer"])]) for r in rows]
    config = Config(eval_model=args.model, api_base=args.api_base, judge_model=args.judge_model, judge_api_base=args.judge_api_base,
                    use_react=args.protocol == "react", num_workers=args.num_workers)
    return asyncio.run(evaluate(items, config, args.output_dir / "ledger" / f"{name}.jsonl"))


def filings_environments(data: str) -> list[Path]:
    """Unpack filings/environments.zip once into data/environments."""
    target = ROOT / "data" / "environments"
    if not target.exists():
        archive = Path(data) / "filings" / "environments.zip"
        if not archive.exists():
            from huggingface_hub import hf_hub_download
            archive = hf_hub_download(data, "filings/environments.zip", repo_type="dataset")
        with zipfile.ZipFile(archive) as z:
            z.extractall(target.parent)
    return sorted((d for d in target.iterdir() if d.is_dir()), key=lambda d: int(d.name.split("_")[1]))


def run_filings(args: argparse.Namespace, name: str) -> float:
    from run_eval import evaluate

    model, api_base, api_key = args.model, args.api_base, os.environ.get("OPENAI_API_KEY")
    if model.startswith("openrouter/"):
        model, api_base = model.removeprefix("openrouter/"), api_base or OPENROUTER
        api_key = os.environ.get("OPENROUTER_API_KEY")
    environments = filings_environments(args.data)
    environments = environments[: args.limit or len(environments)]
    runner = "SA" if args.protocol == "native" else "LI_react"
    return evaluate(environments, args.output_dir / "filings" / name, model, runner, api_key, api_base, args.num_workers)


def main() -> None:
    args = parse_args()
    name = re.sub(r"[^\w.-]+", "_", args.model) + ("_react" if args.protocol == "react" else "")
    accuracy = (run_ledger if args.part == "ledger" else run_filings)(args, name)
    print(f"{args.model} on {args.part}: accuracy {accuracy:.1f}%")


if __name__ == "__main__":
    main()
