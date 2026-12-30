"""Run a model on the Filings environments and score its answers."""
from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tqdm import tqdm

from scoring import compare_answers

RUNNERS = Path(__file__).resolve().parent / "runners"


def run_task(environment: Path, output_dir: Path, model: str, runner: str, api_key: str | None, api_base: str | None, timeout: int) -> None:
    """Run one agent in a temporary copy of its environment, so the data never changes."""
    answer = output_dir / f"{environment.name}.txt"
    trace = output_dir / f"{environment.name}.json"
    error = output_dir / f"{environment.name}.error"
    error.unlink(missing_ok=True)
    command = [sys.executable, "runner.py", "--system_prompt_file", "agent_system_prompt.txt",
               "--output", str(answer.absolute()), "--output_verbose", str(trace.absolute()), "--model_name", model]
    if api_base:
        command += ["--api_base", api_base]
    env = dict(os.environ)
    if api_key:
        env["FINOPS_API_KEY"] = api_key  # not on the command line, where other users could read it
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / environment.name
        # the agent must not find the reference answer or the reference plan next to its tools
        shutil.copytree(environment, work, ignore=shutil.ignore_patterns("initial_solution.*", "correct_plan*"))
        shutil.copy(RUNNERS / f"{runner}.py", work / "runner.py")
        try:
            result = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, timeout=timeout)
            if result.returncode:
                error.write_text(result.stderr[-4000:])
        except subprocess.TimeoutExpired:
            error.write_text(f"timeout after {timeout} s")


def evaluate(environments: list[Path], output_dir: Path, model: str, runner: str = "SA", api_key: str | None = None,
             api_base: str | None = None, num_workers: int = 8, timeout: int = 900) -> float:
    """Return the accuracy in percent. A task without an answer counts as incorrect."""
    output_dir.mkdir(parents=True, exist_ok=True)
    todo = [e for e in environments if not (output_dir / f"{e.name}.txt").exists()]
    print(f"{len(environments)} tasks, {len(environments) - len(todo)} already done")
    with concurrent.futures.ThreadPoolExecutor(num_workers) as pool:
        futures = [pool.submit(run_task, e, output_dir, model, runner, api_key, api_base, timeout) for e in todo]
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(futures)):
            future.result()

    results = []
    for environment in environments:
        path = output_dir / f"{environment.name}.txt"
        reference = (environment / "initial_solution.txt").read_text().strip()
        answer = path.read_text().split("</think>")[-1].strip() if path.exists() else None
        results.append({"id": environment.name, "answer": answer, "reference": reference,
                        "correct": bool(answer) and compare_answers(answer, reference)})
    (output_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"Without an answer: {sum(r['answer'] is None for r in results)}")
    return 100 * sum(r["correct"] for r in results) / max(1, len(results))
