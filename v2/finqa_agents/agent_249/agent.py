import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_property_categories,
    get_property_category_id,
    count_properties_by_category_id,
    sum_integers,
    get_financial_summary,
    list_tenants_with_rating,
)

# ---------------------------------------------------------------------------
# Wrap low-level helpers with smolagents' @tool decorator so that the LLM can
# discover and call them.  Each docstring **must** describe every argument so
# the library can auto-generate a JSON schema.
# ---------------------------------------------------------------------------

@_make_tool
def list_property_categories_tool() -> List[Dict[str, Any]]:
    """Return the full list of property categories.

    Returns:
        A list where every element is a dict with keys ``id`` and ``name``.
    """
    return list_property_categories()


@_make_tool
def get_property_category_id_tool(category_name: str) -> Optional[int]:
    """Look up the internal ID of a property category.

    Args:
        category_name: The human-readable category name (case-insensitive).

    Returns:
        The integer primary-key ID for *category_name*, or ``None`` if the
        category does not exist.
    """
    return get_property_category_id(category_name)


@_make_tool
def count_properties_by_category_id_tool(category_id: int) -> int:
    """Count how many individual property assets belong to a category.

    Args:
        category_id: Numeric ID obtained from ``get_property_category_id_tool``.

    Returns:
        The number of property rows whose ``category_id`` matches the input.
    """
    return count_properties_by_category_id(category_id)


@_make_tool
def sum_integers_tool(values: List[int]) -> int:
    """Compute the arithmetic sum of a list of integers.

    Args:
        values: A list of integers to be added together.

    Returns:
        The sum of all integers in *values*.
    """
    return sum_integers(values)

###############################################################################
# Supplementary / distractor tools – exposed to the agent but not required
###############################################################################

@_make_tool
def get_financial_summary_tool(category_name: str, fiscal_year: int) -> Dict[str, Any]:
    """Retrieve the NOI for a category and fiscal year. (Distractor)

    Args:
        category_name: Human-readable property category name.
        fiscal_year: Four-digit fiscal year (e.g., 2017).

    Returns:
        A dictionary containing ``category_name``, ``fiscal_year`` and ``noi``.
    """
    return get_financial_summary(category_name, fiscal_year)


@_make_tool
def list_tenants_with_rating_tool(rating: str) -> List[str]:
    """List tenant names that share a credit rating. (Distractor)

    Args:
        rating: Credit-rating string such as ``"A"`` or ``"BBB"``.

    Returns:
        A list of tenant names with the specified *rating*.
    """
    return list_tenants_with_rating(rating)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our domain tools."""

    tool_objects: List[Tool] = [
        list_property_categories_tool,
        get_property_category_id_tool,
        count_properties_by_category_id_tool,
        sum_integers_tool,
        # Distractors
        get_financial_summary_tool,
        list_tenants_with_rating_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,        # safety guard against infinite loops
        verbosity_level=20,  # keep traces for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (imperative mood is fine here)
    """Run the LLM agent with the supplied system prompt and save the results."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using an alternative endpoint)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
