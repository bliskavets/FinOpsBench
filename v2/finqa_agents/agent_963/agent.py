import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smol-agents imports --------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env will provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions from our *augmented* toolbox ---------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_year_id,
    get_maturity_amount_for_yearsegment,
    get_segments_for_year,
    list_all_year_labels,
    list_loan_facilities,
    get_total_capacity,
    get_interest_rate,
)

# ---------------------------------------------------------------------------
# Helper – wrap each toolbox function in a smol-agents Tool ------------------
# ---------------------------------------------------------------------------


@_tool
def find_year_id_tool(year_label: str) -> Optional[int]:
    """Translate a year label into its internal numeric identifier.

    Args:
        year_label: Human-readable label such as "2019" or "2024 and thereafter".

    Returns:
        The numeric identifier (`int`) used by the database for the given year
        label, or `None` if the label does not exist.
    """
    return find_year_id(year_label)


@_tool
def get_maturity_amount_for_yearsegment_tool(year_id: int, segment: str = "scheduled") -> Optional[int]:
    """Fetch the maturity amount (in thousands) for a year & segment.

    Args:
        year_id: The internal numeric identifier obtained via
            :pyfunc:`find_year_id_tool`.
        segment: The maturity schedule segment – e.g. "scheduled",
            "projected", or "stress_test". Defaults to "scheduled".

    Returns:
        The amount in *thousands* of USD, or `None` if no record matches.
    """
    return get_maturity_amount_for_yearsegment(year_id, segment)


@_tool
def get_segments_for_year_tool(year_id: int) -> List[str]:
    """List every maturity-schedule segment recorded for the given year.

    Args:
        year_id: Internal numeric identifier of a year.

    Returns:
        A list of segment names (e.g. ["scheduled", "projected", …]).
    """
    return get_segments_for_year(year_id)


@_tool
def list_all_year_labels_tool() -> List[str]:
    """Return all year labels stored in the debt-years dimension table.

    Returns:
        A list of year labels ordered by insertion (e.g. ["2018", "2019", …]).
    """
    return list_all_year_labels()


@_tool
def list_loan_facilities_tool() -> List[str]:
    """Return the names of every loan facility recorded in the database.

    Returns:
        A list of facility names (strings).
    """
    return list_loan_facilities()


@_tool
def get_total_capacity_tool(facility_name: str) -> Optional[int]:
    """Return the total borrowing capacity for the specified facility.

    Args:
        facility_name: Exact facility name (e.g. "Revolving Credit Facility").

    Returns:
        Capacity in *thousands* of USD, or `None` if the facility is unknown.
    """
    return get_total_capacity(facility_name)


@_tool
def get_interest_rate_tool(facility_name: str, as_of_date: str) -> Optional[float]:
    """Return the recorded interest rate for a facility on a given date.

    Args:
        facility_name: Name of the loan facility.
        as_of_date: Date string in the format ``YYYY-MM-DD``.

    Returns:
        Interest rate as a percentage (float) or `None` if unavailable.
    """
    return get_interest_rate(facility_name, as_of_date)


# Collect tool objects in a list for easy passing to the agent --------------
_TOOL_OBJECTS: List[Tool] = [
    find_year_id_tool,
    get_maturity_amount_for_yearsegment_tool,
    get_segments_for_year_tool,
    list_all_year_labels_tool,
    list_loan_facilities_tool,
    get_total_capacity_tool,
    get_interest_rate_tool,
]

# ---------------------------------------------------------------------------
# Agent factory -------------------------------------------------------------
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=llm,
        max_steps=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
