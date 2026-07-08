import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tooling (our *augmented* toolset) --------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_grants,
    find_grant_ids_by_date,
    find_grant_ids_by_keyword,
    get_grant_fair_value_million,
    list_components_for_grant,
    get_component_amount_million,
    difference,
    percentage,
    average_fair_value_of_noise_grants,
)

###############################################################################
# ----------------------------- TOOL WRAPPERS --------------------------------
###############################################################################
# NOTE:  Smolagents auto-generates the JSON schema for each tool from its
#        docstring.  Every positional argument *must* be documented.
###############################################################################


@_make_tool
def list_all_grants_tool() -> List[Dict[str, Any]]:
    """Return metadata for *every* equity grant stored in the database.

    Returns:
        List[Dict[str, Any]]: A list where each item has the keys
        ``grant_id``, ``grant_date``, ``description``, ``fair_value_million``
        and ``notes``.
    """
    return list_all_grants()


@_make_tool
def find_grant_ids_by_date_tool(date_iso: str) -> List[int]:
    """Return ``grant_id``(s) whose *grant_date* exactly matches ``date_iso``.

    Args:
        date_iso (str): A date string in ISO format (YYYY-MM-DD).

    Returns:
        List[int]: Matching grant identifiers (empty if no match).
    """
    return find_grant_ids_by_date(date_iso)


@_make_tool
def find_grant_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Search grant descriptions for ``keyword`` (case-insensitive).

    Args:
        keyword (str): Sub-string to look for inside the description column.

    Returns:
        List[int]: Grant IDs whose description contains the keyword.
    """
    return find_grant_ids_by_keyword(keyword)


@_make_tool
def get_grant_fair_value_million_tool(grant_id: int) -> float:
    """Return the total fair value for the given grant (USD millions).

    Args:
        grant_id (int): Primary-key identifying the grant.

    Returns:
        float: Total fair value in millions USD.
    """
    value = get_grant_fair_value_million(grant_id)
    if value is None:
        raise ValueError("No fair value found for the specified grant_id.")
    return value


@_make_tool
def list_components_for_grant_tool(grant_id: int) -> List[Dict[str, Any]]:
    """List every component that makes up a grant's fair value.

    Args:
        grant_id (int): Grant identifier.

    Returns:
        List[Dict[str, Any]]: Each dict has ``component_name`` and ``amount_million``.
    """
    return list_components_for_grant(grant_id)


@_make_tool
def get_component_amount_million_tool(grant_id: int, component_name: str) -> float:
    """Return the amount for one component within a grant.

    Args:
        grant_id (int): Identifier of the grant.
        component_name (str): Name of the component (e.g. ``post_merger_services``).

    Returns:
        float: Component amount in millions USD.
    """
    value = get_component_amount_million(grant_id, component_name)
    if value is None:
        raise ValueError("Component not found for the given grant_id.")
    return value


@_make_tool
def difference_tool(minuend: float, subtrahend: float) -> float:
    """Return ``minuend – subtrahend``.

    Args:
        minuend (float): Value to subtract *from*.
        subtrahend (float): Value to subtract.

    Returns:
        float: Arithmetic difference.
    """
    return difference(minuend, subtrahend)


@_make_tool
def percentage_tool(numerator: float, denominator: float) -> float:
    """Compute ``(numerator / denominator) × 100``.

    Args:
        numerator (float): Numerator.
        denominator (float): Denominator (non-zero).

    Returns:
        float: Percentage value.
    """
    return percentage(numerator, denominator)


@_make_tool
def average_fair_value_of_noise_grants_tool(before_year: int = 2012) -> float:
    """Return average fair value of noise grants issued before ``before_year``.

    Args:
        before_year (int, optional): Exclusive upper-bound year. Defaults to 2012.

    Returns:
        float: Average value (USD millions).
    """
    return average_fair_value_of_noise_grants(before_year)


###############################################################################
# ---------------------------  AGENT FACTORY  --------------------------------
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up with every defined tool."""

    tools = [
        list_all_grants_tool,
        find_grant_ids_by_date_tool,
        find_grant_ids_by_keyword_tool,
        get_grant_fair_value_million_tool,
        list_components_for_grant_tool,
        get_component_amount_million_tool,
        difference_tool,
        percentage_tool,
        average_fair_value_of_noise_grants_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# ----------------------------------- CLI ------------------------------------
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[str]:
    """Safely convert ChatMessage objects (or any other type) to strings
    so they can be written to JSON without raising ``TypeError``.
    """
    return [str(m) for m in messages]


def main() -> None:
    """Command-line entry-point: run the agent and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="Path to a JSON file with reasoning traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name (OpenAI chat)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if set in env)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent ---------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent -----------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
