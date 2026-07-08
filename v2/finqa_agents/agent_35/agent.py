import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – postpone import until after dependency check
    find_entity_id,
    get_year_id,
    get_cumulative_return,
    compute_percentage_ratio,
    search_entities,
    list_entities_by_sector,
    get_sectors_for_entity,
    get_average_return_for_entity,
)

###############################################################################
#                          Tool wrappers (public)                            #
###############################################################################


@_make_tool
def find_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Return the internal identifier for *entity_name*.

    Args:
        entity_name (str): The official name of the entity (e.g. "state street corporation").
            Matching is case-insensitive but **must** be exact.

    Returns:
        int: Unique identifier of the entity in the database.
    """

    return find_entity_id(entity_name)


@_make_tool
def get_year_id_tool(year: int) -> int:  # noqa: D401
    """Convert a calendar year into its internal identifier.

    Args:
        year (int): Calendar year, e.g. ``2012``.

    Returns:
        int: Internal identifier used by the database.
    """

    return get_year_id(year)


@_make_tool
def get_cumulative_return_tool(entity_id: int, year_id: int) -> float:  # noqa: D401
    """Fetch the cumulative TSR for a given *entity_id* and *year_id*.

    Args:
        entity_id (int): Internal identifier of the entity.
        year_id   (int): Internal identifier of the calendar year.

    Returns:
        float: Cumulative total shareholder return (TSR) value.
    """

    return get_cumulative_return(entity_id, year_id)


@_make_tool
def compute_percentage_ratio_tool(part_value: float, base_value: float) -> str:  # noqa: D401
    """Compute ``(part_value / base_value * 100)`` and format with "%".

    Args:
        part_value (float): Numerator of the ratio.
        base_value (float): Denominator of the ratio.

    Returns:
        str: Percentage rounded to the nearest whole number, suffixed with a "%" sign.
    """

    return compute_percentage_ratio(part_value, base_value)


# ---------------------------------------------------------------------------
# Auxiliary / distractor tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------


@_make_tool
def search_entities_tool(name_fragment: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Search for entities whose names contain *name_fragment*.

    Args:
        name_fragment (str): Case-insensitive substring to search for.

    Returns:
        list[dict]: A list of ``{"id": int, "name": str}`` records ordered alphabetically.
    """

    return search_entities(name_fragment)


@_make_tool
def list_entities_by_sector_tool(sector_name: str) -> List[str]:  # noqa: D401
    """List entities that belong to *sector_name*.

    Args:
        sector_name (str): Sector name, e.g. "financials".

    Returns:
        list[str]: Entity names associated with the sector.
    """

    return list_entities_by_sector(sector_name)


@_make_tool
def get_sectors_for_entity_tool(entity_id: int) -> List[str]:  # noqa: D401
    """Return sectors linked to *entity_id*.

    Args:
        entity_id (int): Internal identifier of an entity.

    Returns:
        list[str]: Names of sectors to which the entity belongs.
    """

    return get_sectors_for_entity(entity_id)


@_make_tool
def get_average_return_for_entity_tool(entity_id: int) -> float:  # noqa: D401
    """Compute the average TSR across **all** years for *entity_id*.

    Args:
        entity_id (int): Internal identifier of an entity.

    Returns:
        float: Arithmetic mean of cumulative TSR values for the entity.
    """

    return get_average_return_for_entity(entity_id)


###############################################################################
#                           Agent construction                               #
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to all tools.

    Args:
        model_name (str, optional): Chat model identifier. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key. Defaults to ``None`` (will rely on env var).
        api_base (str, optional): Custom OpenAI base URL. Defaults to ``None``.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """

    tool_objects: List[Tool] = [
        find_entity_id_tool,
        get_year_id_tool,
        get_cumulative_return_tool,
        compute_percentage_ratio_tool,
        # —— auxiliary ——
        search_entities_tool,
        list_entities_by_sector_tool,
        get_sectors_for_entity_tool,
        get_average_return_for_entity_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # ample steps for chain-of-thought + tool calls
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
#                               CLI script                                   #
###############################################################################


def main() -> None:  # noqa: D401
    """Run the agent with the given system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the shareholder-return QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()