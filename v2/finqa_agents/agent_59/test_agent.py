import argparse
import json
import sys
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Helper – ensure the augmented SQLite database exists before anything tries
# to read from it.  We call the generator if it is missing so that execution
# of this script “just works” with zero manual preparation.
# ---------------------------------------------------------------------------

def _ensure_augmented_db() -> None:
    """Guarantee that the augmented synthetic DB file is present on disk."""
    db_path = Path(__file__).parent / "synthetic_finance.db"
    if db_path.exists():  # Happy path – DB already there.
        return

    from synthetic_db_generator_augmented import create_augmented_db  # local import

    create_augmented_db(str(db_path))


# ---------------------------------------------------------------------------
# Ground-truth answer computed via the reference implementation (deterministic)
# ---------------------------------------------------------------------------

def _compute_reference_answer() -> str:
    """Return the correct answer (e.g. "12%") using the trusted tool chain."""
    from tools_augmented import (
        get_minimum_commitment_amount_for_year,
        get_total_minimum_sponsorship_commitments,
        calculate_percentage_whole,
    )

    amt_2018 = get_minimum_commitment_amount_for_year("2018")
    total = get_total_minimum_sponsorship_commitments()
    return calculate_percentage_whole(amt_2018, total).strip()


# ---------------------------------------------------------------------------
# Execute the LLM agent that the student is meant to implement (agent.py)
# ---------------------------------------------------------------------------

def _run_agent(system_prompt_file: Path, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Run *agent.py* in-process and return its final answer as a string."""
    from agent import build_agent  # noqa: WPS433 – intentional runtime import

    system_prompt = system_prompt_file.read_text()
    agent_instance = build_agent(model_name=model_name, api_key=api_key, api_base=api_base)
    result = agent_instance.run(system_prompt)

    # When ToolCallingAgent is executed with `return_full_result=True`, the
    # return value is an EmbeddedResult object whose `.output` attribute holds
    # the textual final answer.  For robustness we fall back to treating the
    # return value as a bare string.
    return (result.output if hasattr(result, "output") else result).strip()


# ---------------------------------------------------------------------------
# CLI – kept flexible so that the script can be invoked *with no arguments*
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(
        description="Test the LLM agent's answer against the gold standard."
    )
    parser.add_argument(
        "--system_prompt_file",
        default=str(Path(__file__).parent / "agent_system_prompt.txt"),
        help="Path to agent_system_prompt.txt (default: agent_system_prompt.txt in repo root)",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="LLM chat-model identifier to use (default: gpt-3.5-turbo-0613)",
    )
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).parent / "test_result.txt"),
        help="File in which to write '1' (pass) or '0' (fail). Default: test_result.txt in repo root.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Make sure DB exists and compute reference answer.
    # ------------------------------------------------------------------
    _ensure_augmented_db()
    gold_answer = _compute_reference_answer()

    # ------------------------------------------------------------------
    # 2. Run student / LLM agent and capture its answer.  Any exception equals
    #    immediate failure (score 0) so that the evaluation harness can flag it.
    # ------------------------------------------------------------------
    try:
        agent_answer = _run_agent(
            system_prompt_file=Path(args.system_prompt_file),
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception as exc:  # pragma: no cover – any uncaught error → fail
        Path(args.output).write_text("0")
        # Emit diagnostics to aid debugging.
        diag_path = Path(args.output).with_suffix(".diag.json")
        diag_payload = {
            "error": str(exc),
            "gold_answer": gold_answer,
        }
        diag_path.write_text(json.dumps(diag_payload, indent=2))
        sys.exit(0)

    # ------------------------------------------------------------------
    # 3. Compare answers (case & whitespace insensitive) and output 1/0.
    # ------------------------------------------------------------------
    is_correct = agent_answer.strip().lower() == gold_answer.strip().lower()
    Path(args.output).write_text("1" if is_correct else "0")


if __name__ == "__main__":
    main()