import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_units,
    find_unit_id,
    get_percentage_by_unit_id,
    compute_ratio,
    get_channel_breakdown,
    get_total_percentage_for_year,
)

###############################################################################
#                                TOOL WRAPPERS                                #
###############################################################################
#   Each wrapper is decorated with @tool so that *smolagents* can expose it    #
#   to the LLM.  The doc-strings **must** follow Google-style conventions so   #
#   that the library can auto-generate JSON schemas for the arguments.         #
###############################################################################


@_make_tool
def list_all_units_tool() -> List[str]:
    """Return every strategic-merchandise unit name stored in the database."""

    return list_all_units()


@_make_tool
def find_unit_id_tool(unit_name: str) -> int:
    """Translate a human-readable unit name to the internal numeric *unit_id*.

    Args:
        unit_name: The strategic-merchandise unit, e.g. "grocery".

    Returns:
        The primary-key identifier used by the database for that unit.
    """

    return find_unit_id(unit_name)


@_make_tool
def get_percentage_by_unit_id_tool(unit_id: int, fiscal_year: int) -> float:
    """Fetch the net-sales percentage for a unit in a given fiscal year.

    Args:
        unit_id: Identifier obtained via ``find_unit_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2018).

    Returns:
        The percentage value, such as ``56.0``.
    """

    return get_percentage_by_unit_id(unit_id, fiscal_year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Return the ratio *numerator / denominator*.

    Args:
        numerator: Dividend in the ratio.
        denominator: Divisor in the ratio. Must be non-zero.

    Returns:
        The resulting ratio.
    """

    return compute_ratio(numerator, denominator)


# --------------------------- Supplementary / decoy ---------------------------

@_make_tool
def get_channel_breakdown_tool(unit_name: str, fiscal_year: int) -> Dict[str, float]:
    """Return in-store vs online split for a unit in a fiscal year (decoy).

    Args:
        unit_name: Strategic-merchandise unit name.
        fiscal_year: Four-digit fiscal year, e.g. 2018.

    Returns:
        Mapping ``{"in-store": float, "online": float}``.
    """

    return get_channel_breakdown(unit_name, fiscal_year)


@_make_tool
def get_total_percentage_for_year_tool(fiscal_year: int) -> float:
    """Return the sum of all unit percentages for a fiscal year (sanity / decoy).

    Args:
        fiscal_year: The fiscal year whose totals should be aggregated.

    Returns:
        The summed percentage across all strategic units for *fiscal_year*.
    """

    return get_total_percentage_for_year(fiscal_year)


###############################################################################
#                               AGENT FACTORY                                 #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name: Chat-model identifier, e.g. ``"gpt-3.5-turbo"``.
        api_key:    Optional API key for the backend provider.
        api_base:   Optional alternate base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tools = [
        list_all_units_tool,
        find_unit_id_tool,
        get_percentage_by_unit_id_tool,
        compute_ratio_tool,
        # decoys
        get_channel_breakdown_tool,
        get_total_percentage_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                 CLI ENTRY                                   #
###############################################################################

def main() -> None:  # noqa: D401 – CLI entry-point
    """Run the LLM agent on the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
