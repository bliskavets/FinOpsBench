import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_available_debt_classifications,
    list_issue_ids_by_classification,
    list_maturities_between_years,
)

# Financial question constants ---------------------------------------------
_START_YEAR_EXCLUSIVE = 2008   # years strictly after 2008 …
_END_YEAR_INCLUSIVE = 2013    # … through 2013 (five-year window)
_TARGET_CLASSIFICATION = "long_term"


# ---------------------------------------------------------------------------
# OFF-LINE deterministic fallback (no LLM needed) ---------------------------
# ---------------------------------------------------------------------------

def _offline_answer() -> str:
    """Return the correct answer deterministically (without an LLM).

    The logic mirrors *correct_plan_augmented.py* so that automated tests can
    execute this file without making external API calls.
    """
    classifications: List[str] = get_available_debt_classifications()
    if _TARGET_CLASSIFICATION not in classifications:
        raise RuntimeError(
            f"Required classification '{_TARGET_CLASSIFICATION}' not present; available: {classifications}"
        )

    total = 0
    for issue_id in list_issue_ids_by_classification(_TARGET_CLASSIFICATION):
        for _yr, amt in list_maturities_between_years(
            issue_id, _START_YEAR_EXCLUSIVE + 1, _END_YEAR_INCLUSIVE
        ):
            total += amt
    return str(total)


# ---------------------------------------------------------------------------
# Helper to build a smolagents ToolCallingAgent (only used for real LLM runs)
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a `smolagents.ToolCallingAgent` wired to the minimal
    set of tools required for this task.
    """
    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents.tools import tool as make_tool  # type: ignore
    except ImportError as err:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required for LLM execution. Install it via\n"
            "pip install smolagents"
        ) from err

    # ---------------------------------------------------------------------
    # Wrap each Python helper in a smolagents-compatible tool
    # ---------------------------------------------------------------------

    @make_tool
    def get_available_debt_classifications_tool() -> List[str]:
        """List every distinct debt classification present in the database.

        Returns:
            List[str]: Sorted list of unique classification strings (e.g. "long_term").
        """
        return get_available_debt_classifications()

    @make_tool
    def list_issue_ids_by_classification_tool(classification: str) -> List[int]:
        """Return all issue IDs that match *classification*.

        Args:
            classification (str): The desired classification label (for example, ``"long_term"``).

        Returns:
            List[int]: Ordered list of ``issue_id`` integers that belong to the requested classification.
        """
        return list_issue_ids_by_classification(classification)

    @make_tool
    def list_maturities_between_years_tool(
        issue_id: int, start_year: int, end_year: int
    ) -> List[Tuple[int, int]]:
        """Return maturity amounts for one issue over an inclusive year range.

        Args:
            issue_id (int): Numeric primary-key identifying the debt issue.
            start_year (int): First calendar year in the range (inclusive).
            end_year   (int): Last calendar year in the range (inclusive).

        Returns:
            List[Tuple[int, int]]: Sorted list of ``(year, amount_thousands)`` tuples.
        """
        return list_maturities_between_years(issue_id, start_year, end_year)

    # ---------------------------------------------------------------------
    # Underlying chat model -------------------------------------------------
    # ---------------------------------------------------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=[
            get_available_debt_classifications_tool,
            list_issue_ids_by_classification_tool,
            list_maturities_between_years_tool,
        ],
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent inside the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning trail")
    parser.add_argument(
        "--model_name",
        default="offline",
        help="Chat model to use (set to 'offline' for deterministic execution without an LLM)",
    )
    parser.add_argument("--api_key", default=None, help="API key (if required by the model provider)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider, if any")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Either run deterministically or spin-up an LLM agent
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        answer = _offline_answer()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "steps": [
                "Fetched classifications",
                "Selected long_term",
                "Aggregated maturities for 2009-2013",
            ],
        }
    else:
        from smolagents import ToolCallingAgent  # type: ignore  # noqa: F401

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        # Ensure we *always* treat the answer as a string
        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": [str(m) for m in result.messages],
        }

    # ---------------------------------------------------------------------
    # 2️⃣  Persist outputs so that the harness can grade the run
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
