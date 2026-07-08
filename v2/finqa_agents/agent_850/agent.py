import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Union

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_regulation_alias,
    get_regulation_impacts,
    pick_years,
    sum_millions,
    list_regulations_by_category,
    get_total_positive_impact,
)

# ---------------------------------------------------------------------------
# TOOL WRAPPERS – exposed to the LLM agent
# Each wrapper **must** have a docstring that documents every argument so that
# smolagents can derive a JSON schema for tool calling.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_regulation_alias_tool(alias: str) -> int:
    """Convert a human-readable *alias* to the internal regulation identifier.

    Args:
        alias: Any common short name or abbreviation for a regulation
            (e.g. "Dodd-Frank", "SOX").  Case-insensitive.

    Returns:
        The integer `regulation_id` that uniquely identifies the regulation
        inside the database.
    """
    return resolve_regulation_alias(alias)


@_make_tool
def get_regulation_impacts_tool(
    regulation_id: int, impact_type: str = "negative"
) -> List[List[int]]:
    """Fetch all yearly impact rows for *regulation_id*.

    Args:
        regulation_id: Internal identifier obtained via
            `resolve_regulation_alias_tool`.
        impact_type: Either "negative" or "positive". Defaults to
            "negative".

    Returns:
        A list of 2-element lists ``[[year, amount_millions], …]`` suitable
        for JSON serialisation.
    """
    rows = get_regulation_impacts(regulation_id, impact_type)
    return [[year, amt] for year, amt in rows]


@_make_tool
def pick_years_tool(impacts: List[List[int]], years: List[int]) -> List[int]:
    """Keep only the amounts whose *year* is listed in *years*.

    Args:
        impacts: The list returned by `get_regulation_impacts_tool`.
        years: Fiscal years of interest (e.g. ``[2011, 2012]``).

    Returns:
        A list of monetary magnitudes (in millions) corresponding to the
        specified years.
    """
    tuples: List[Tuple[int, int]] = [tuple(item) for item in impacts]
    return pick_years(tuples, years)


@_make_tool
def sum_millions_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: Numeric values (int or float) expressed in millions.

    Returns:
        The total, in millions of USD.
    """
    return sum_millions(values)


# -------------------- Supplementary (distractor) tools -------------------- #


@_make_tool
def list_regulations_by_category_tool(category: str) -> List[Dict[str, Any]]:
    """List regulations that fall under a given *category*.

    Args:
        category: High-level category label such as "Capital" or
            "Consumer-Protection".

    Returns:
        A list with one dict per regulation containing keys
        ``regulation_id``, ``formal_name`` and ``enactment_year``.
    """
    return list_regulations_by_category(category)


@_make_tool
def get_total_positive_impact_tool(regulation_id: int) -> int:
    """Return the cumulative *positive* revenue impact for a regulation.

    Args:
        regulation_id: Internal identifier as obtained from
            `resolve_regulation_alias_tool`.

    Returns:
        Sum of all *positive* yearly impacts stored in the database, in
        millions of USD.
    """
    return get_total_positive_impact(regulation_id)


# ---------------------------------------------------------------------------
# AGENT CONSTRUCTION
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent wired up with all our tools."""

    toolset = [
        resolve_regulation_alias_tool,
        get_regulation_impacts_tool,
        pick_years_tool,
        sum_millions_tool,
        # — distractors
        list_regulations_by_category_tool,
        get_total_positive_impact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Destination file for the NUMERIC answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Destination JSON file with the agent's full reasoning trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else (m.dict() if hasattr(m, "dict") else str(m))
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
