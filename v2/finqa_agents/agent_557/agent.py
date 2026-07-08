import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency (*smolagents*)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env provides it
    raise ImportError(
        "The `smolagents` package is required.  Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    list_period_labels,
    get_amount_for_period,
    get_total_contractual_obligations,
    calculate_percentage,
    get_average_amount_across_periods,  # deliberate distraction
)

###############################################################################
# Tool wrappers (decorated so the LLM can call them)                          #
###############################################################################


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every contractual-obligation category stored in the database."""

    return list_obligation_categories()


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return the set of *period* labels recognised by the data model."""

    return list_period_labels()


@_make_tool
def get_amount_for_period_tool(category: str, period_label: str) -> Union[float, None]:
    """Look up the amount (in millions) for *category* within *period_label*.

    Args:
        category: Contractual-obligation category whose amount is sought.
        period_label: Time-period label (e.g. "2009-2010", "total").

    Returns:
        The numeric amount (millions) if present, otherwise ``None``.
    """

    return get_amount_for_period(category, period_label)


@_make_tool
def get_total_contractual_obligations_tool(period_label: str = "total") -> float:
    """Return the grand-total contractual obligations for *period_label*.

    Args:
        period_label: Time-period label with default "total".

    Returns:
        Total contractual obligations recorded for the period (millions).
    """

    return get_total_contractual_obligations(period_label)


@_make_tool
def calculate_percentage_tool(
    numerator: float,
    denominator: float,
    round_to_int: bool = True,
) -> str:
    """Convert ``numerator / denominator`` into a percentage string.

    Args:
        numerator: Value that represents the part.
        denominator: Value that represents the whole.
        round_to_int: Whether to round to nearest integer before formatting.

    Returns:
        Percentage formatted as a string (e.g. "23%" if rounded).
    """

    return calculate_percentage(numerator, denominator, round_to_int=round_to_int)


# ---------------------------------------------------------------------------
# Optional / red-herring helper – not required for the optimal plan           #
# ---------------------------------------------------------------------------


@_make_tool
def get_average_amount_across_periods_tool(category: str) -> Union[float, None]:
    """Return the *average* amount for *category* across all periods.

    Args:
        category: Contractual-obligation category of interest.

    Returns:
        Average amount (millions) across periods, or ``None`` if not available.
    """

    return get_average_amount_across_periods(category)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired up to our wrappers."""

    tools = [
        list_obligation_categories_tool,
        list_period_labels_tool,
        get_amount_for_period_tool,
        get_total_contractual_obligations_tool,
        calculate_percentage_tool,
        get_average_amount_across_periods_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # request tool-call traces
        return_full_result=True,
    )


###############################################################################
# Helper for safe JSON serialisation of chat messages                         #
###############################################################################

def _serialise_message(msg: Any) -> Any:
    """Convert *msg* into something ``json.dumps`` can handle."""

    return str(msg)


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple procedural script
    """Run the LLM agent and save both the answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Serialise the full reasoning trace for debugging purposes
    serialised_messages = [_serialise_message(m) for m in run_result.messages]  # type: ignore[attr-defined]
    verbose_payload = {
        "final_answer": final_answer,
        "messages": serialised_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
