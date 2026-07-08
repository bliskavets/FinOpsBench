import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    filter_instruments_by_debt_type,
    list_unique_maturity_labels,
    identify_current_maturity_labels,
    get_maturity_amounts_for_instrument,
    get_aggregate_amount_for_debt_type_and_maturity,
    get_total_debt_for_debt_type,
    get_average_interest_rate,
    get_total_recourse_debt,
)

###############################################################################
# Tool wrappers – expose helper functions to the LLM in a schema-friendly way #
###############################################################################

@make_tool
def list_all_instruments_tool() -> List[tuple]:
    """List every debt instrument available.

    Returns:
        List[tuple]: Each entry is ``(id, name, debt_type)``.
    """
    return list_all_instruments()


@make_tool
def filter_instruments_by_debt_type_tool(debt_type: str) -> List[int]:
    """Filter instruments by debt type.

    Args:
        debt_type (str): Debt classification to filter on. Accepts
            ``"non-recourse"`` or ``"recourse"`` (case-insensitive).

    Returns:
        List[int]: IDs of instruments that match the requested ``debt_type``.
    """
    return filter_instruments_by_debt_type(debt_type)


@make_tool
def list_unique_maturity_labels_tool() -> List[str]:
    """Return all distinct maturity labels that appear in the dataset.

    Returns:
        List[str]: A list such as ``["2011", "2012", "thereafter", ...]``.
    """
    return list_unique_maturity_labels()


@make_tool
def identify_current_maturity_labels_tool(as_of_year: int) -> List[str]:
    """Identify which maturity labels are *current* for a fiscal year-end.

    Args:
        as_of_year (int): Fiscal year-end (e.g. 2010). Labels corresponding to
            ``as_of_year + 1`` are returned.

    Returns:
        List[str]: Labels considered current (typically a single year such as
            ``["2011"]``).
    """
    return identify_current_maturity_labels(as_of_year)


@make_tool
def get_maturity_amounts_for_instrument_tool(instrument_id: int) -> Dict[str, float]:
    """Retrieve maturity schedule for one instrument.

    Args:
        instrument_id (int): Primary-key ID of the instrument returned by the
            *list* / *filter* tools.

    Returns:
        Dict[str, float]: Mapping from ``maturity_label`` to ``amount_millions``.
    """
    return get_maturity_amounts_for_instrument(instrument_id)


@make_tool
def get_aggregate_amount_for_debt_type_and_maturity_tool(
    debt_type: str, maturity_label: str
) -> float:
    """Aggregate amount for a given debt type & maturity label.

    Args:
        debt_type (str): Either ``"non-recourse"`` or ``"recourse"``.
        maturity_label (str): Maturity bucket to query (e.g. ``"2011"``).

    Returns:
        float: Total amount (in millions of USD) across matching instruments.
    """
    return get_aggregate_amount_for_debt_type_and_maturity(debt_type, maturity_label)


@make_tool
def get_total_debt_for_debt_type_tool(debt_type: str) -> float:
    """Return the total outstanding amount for the specified debt type.

    Args:
        debt_type (str): Debt classification (``"non-recourse"`` or
            ``"recourse"``).

    Returns:
        float: Sum of all maturity buckets (in millions USD) for the
            given debt type.
    """
    return get_total_debt_for_debt_type(debt_type)

###############################################################################
# Optional / distraction tools – not necessary for the optimal solution       #
###############################################################################

@make_tool
def get_average_interest_rate_tool() -> float:
    """Return the weighted-average borrowing rate (for extra context).

    Returns:
        float: Weighted-average interest rate expressed as a percentage
            (e.g. ``3.24``).
    """
    return get_average_interest_rate()


@make_tool
def get_total_recourse_debt_tool() -> float:
    """Return total *recourse* debt outstanding (noise for the agent).

    Returns:
        float: Aggregate recourse debt (in millions USD).
    """
    return get_total_recourse_debt()

###############################################################################
# Build ToolCallingAgent                                                      #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the financial tools."""

    tools = [
        list_all_instruments_tool,
        filter_instruments_by_debt_type_tool,
        list_unique_maturity_labels_tool,
        identify_current_maturity_labels_tool,
        get_maturity_amounts_for_instrument_tool,
        get_aggregate_amount_for_debt_type_and_maturity_tool,
        get_total_debt_for_debt_type_tool,
        get_average_interest_rate_tool,
        get_total_recourse_debt_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,              # generous but finite
        verbosity_level=20,        # include reasoning chain in verbose output
        return_full_result=True,   # keep full trace for debugging
    )
    return agent

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's detailed trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if needed)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
