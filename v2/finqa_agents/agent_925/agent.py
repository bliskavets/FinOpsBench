import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific core functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_securities_by_classification,
    get_security_valuation,
    aggregate_valuations,
    percentage_change,
    list_all_classifications,
    get_security_ids_with_valuation_above,
)

###############################################################################
#                         ──  Tool wrappers  ──                               #
# smolagents requires explicit *type hints* on ALL parameters **and** the     #
# return value.  Lack of a return annotation previously caused a runtime      #
# `TypeHintParsingException`.  The functions below now include full typing.   #
###############################################################################


@_make_tool
def list_securities_by_classification_tool(classification: str) -> List[Tuple[int, str]]:
    """Return all securities that belong to *classification* (e.g., ``"HTM"``).

    Args:
        classification: Security classification such as "HTM", "AFS", etc.
    Returns:
        List of (security_id, security_name) tuples.
    """
    return list_securities_by_classification(classification)


@_make_tool
def get_security_valuation_tool(security_id: int, as_of_date: str, basis: str) -> float:
    """Return the valuation for a single security.

    Args:
        security_id: Numeric identifier of the security.
        as_of_date: Reporting date in ISO format (YYYY-MM-DD).
        basis: Measurement basis – either "cost" or "fair".
    Returns:
        Valuation amount (in millions of USD).
    """
    return get_security_valuation(security_id, as_of_date, basis)


@_make_tool
def aggregate_valuations_tool(amounts: List[float]) -> float:
    """Aggregate a list of valuation amounts.

    Args:
        amounts: List of numeric amounts in millions USD.
    Returns:
        Sum of amounts rounded to one decimal place.
    """
    return aggregate_valuations(amounts)


@_make_tool
def percentage_change_tool(original_value: float, new_value: float) -> float:
    """Calculate the percentage change from *original_value* to *new_value*.

    Args:
        original_value: Initial value.
        new_value: Value after change.
    Returns:
        Percentage change rounded to one decimal place.
    """
    return percentage_change(original_value, new_value)

###############################################################################
#   Supplementary / distraction tools – not needed for the optimal solution  #
###############################################################################


@_make_tool
def list_all_classifications_tool() -> List[str]:
    """List unique security classifications present in the DB."""
    return list_all_classifications()


@_make_tool
def get_security_ids_with_valuation_above_tool(threshold: float, basis: str = "fair") -> List[int]:
    """Return IDs of securities whose valuation exceeds *threshold*.

    Args:
        threshold: Threshold amount in millions USD.
        basis: Measurement basis to use ("cost" or "fair").
    Returns:
        List of security IDs.
    """
    return get_security_ids_with_valuation_above(threshold, basis)

###############################################################################
#                         ──  Agent construction  ──                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tools."""

    tool_objects = [
        list_securities_by_classification_tool,
        get_security_valuation_tool,
        aggregate_valuations_tool,
        percentage_change_tool,
        list_all_classifications_tool,
        get_security_ids_with_valuation_above_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                  CLI                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist primary answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose trace for debugging / grading
    def _msg(m):
        if hasattr(m, "to_dict"):
            return m.to_dict()
        if hasattr(m, "model_dump"):
            return m.model_dump()
        return str(m)

    verbose_payload = {
        "answer": final_answer,
        "messages": [_msg(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    # Ensure UTF-8 stdout (sometimes necessary in CI)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    main()