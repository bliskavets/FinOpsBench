import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – expected to be present in the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_equity_award_types as _list_equity_award_types,
    describe_equity_award_type as _describe_equity_award_type,
    get_award_ids_by_type as _get_award_ids_by_type,
    get_award_overview as _get_award_overview,
    list_price_types_for_award as _list_price_types_for_award,
    get_price_for_award as _get_price_for_award,
    compute_total_deemed_proceeds as _compute_total_deemed_proceeds,
    get_average_price_across_award_type as _get_average_price_across_award_type,
    get_total_units_for_award_name as _get_total_units_for_award_name,
)

###############################################################################
# Tool wrappers – each PUBLIC function must have fully-formed Google-style    #
# docstrings so that *smolagents* can generate JSON schemas automatically.     #
###############################################################################


@_tool
def list_equity_award_types() -> List[str]:
    """Return the distinct equity-award **codes** stored in the database.

    Returns:
        A list of award codes, e.g. ``["OPT", "PSU", "RSU"]``.
    """

    return _list_equity_award_types()


@_tool
def describe_equity_award_type(code: str) -> str:
    """Fetch the human-readable description for an equity-award *code*.

    Args:
        code: The award-type code to describe (e.g. ``"RSU"``).

    Returns:
        A short textual description of the award type.
    """

    return _describe_equity_award_type(code)


@_tool
def get_award_ids_by_type(code: str) -> List[int]:
    """Return *award_id* values that belong to the specified award *code*.

    Args:
        code: The award-type code (e.g. ``"RSU"``) whose internal IDs are
            requested.

    Returns:
        A list of integer IDs that reference individual grants of the given
        award type.
    """

    return _get_award_ids_by_type(code)


@_tool
def get_award_overview(award_id: int) -> Dict[str, Any]:
    """Return basic metadata for a single *award_id*.

    Args:
        award_id: The internal identifier of the award/grant.

    Returns:
        A dictionary containing at least ``grant_name``, ``grant_date`` and
        ``total_units`` (int).
    """

    return _get_award_overview(award_id)


@_tool
def list_price_types_for_award(award_id: int) -> List[str]:
    """List the kinds of prices stored for a particular *award_id*.

    Args:
        award_id: Internal award identifier.

    Returns:
        A list of price-type strings such as ``["grant_date_fair_value", "strike_price"]``.
    """

    return _list_price_types_for_award(award_id)


@_tool
def get_price_for_award(award_id: int, price_type: str) -> float:
    """Retrieve a numeric *price* for a given award and *price_type*.

    Args:
        award_id: Internal identifier of the award.
        price_type: The label of the price to fetch (e.g. ``"grant_date_fair_value"``).

    Returns:
        The requested price as a floating-point number.
    """

    return _get_price_for_award(award_id, price_type)


@_tool
def compute_total_deemed_proceeds(
    award_id: int, price_type: str = "grant_date_fair_value"
) -> float:
    """Convenience helper – *units* × *price* for an award.

    Args:
        award_id: Internal ID of the award.
        price_type: Which price to multiply by (default = ``"grant_date_fair_value"``).

    Returns:
        Total deemed proceeds expressed as a float.
    """

    return _compute_total_deemed_proceeds(award_id, price_type)


# ---------------------------------------------------------------------------
# Additional / potentially distracting helpers – not needed for the optimal
# reasoning path but still exposed to the agent.
# ---------------------------------------------------------------------------


@_tool
def get_average_price_across_award_type(
    code: str, price_type: str = "grant_date_fair_value"
) -> float:
    """Return the arithmetic mean of a *price_type* across all awards of *code*.

    Args:
        code: Award-type code whose average price should be computed.
        price_type: The price field to average (default ``"grant_date_fair_value"``).

    Returns:
        The average price as a float.
    """

    return _get_average_price_across_award_type(code, price_type)


@_tool
def get_total_units_for_award_name(grant_name_substr: str) -> int:
    """Sum *total_units* for awards whose name contains a substring.

    Args:
        grant_name_substr: Case-insensitive substring to search for within
            award/grant names.

    Returns:
        The aggregated number of units across all matching awards.
    """

    return _get_total_units_for_award_name(grant_name_substr)


###############################################################################
# Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name: The ID of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI-compatible API key (optional).
        api_base: Alternative base URL for the API (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        list_equity_award_types,
        describe_equity_award_type,
        get_award_ids_by_type,
        get_award_overview,
        list_price_types_for_award,
        get_price_for_award,
        compute_total_deemed_proceeds,
        get_average_price_across_award_type,
        get_total_units_for_award_name,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # rich reasoning trace for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use"
    )
    parser.add_argument("--api_key", default=None, help="LLM API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise the verbose trace – handle non-serialisable objects gracefully.
    try:
        messages_serialised = [m.model_dump() for m in result.messages]
    except Exception:
        messages_serialised = [str(m) for m in result.messages]

    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
