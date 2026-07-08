import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    get_amount_for_category,
    compute_percentage_change,
    get_all_movements_for_year,
    get_year_commentary,
    compute_absolute_change,
)

# ---------------------------------------------------------------------------
# 1.  Wrap every helper in an LLM-callable *tool*
# ---------------------------------------------------------------------------


@make_tool
def list_categories_tool() -> List[str]:
    """Return every textual label used for roll-forward line items.

    Returns:
        List[str]: All category descriptions (e.g. "balance at december 31").
    """
    return list_categories()


@make_tool
def get_amount_for_category_tool(year: int, category_description: str) -> int:  # noqa: D401
    """Retrieve the dollar amount for a category in a specific year.

    Args:
        year (int): Fiscal year of interest (e.g. 2018).
        category_description (str): Exact wording of the category as provided by
            ``list_categories_tool`` (for example, "balance at december 31").

    Returns:
        int: Amount, in millions of USD, booked for the line item.
    """
    return get_amount_for_category(year, category_description)


@make_tool
def compute_percentage_change_tool(start_value: Union[int, float], end_value: Union[int, float]) -> str:  # noqa: D401
    """Calculate the percentage change between two numeric values.

    Args:
        start_value (int | float): Starting value.
        end_value (int | float): Ending value.

    Returns:
        str: Percentage change rounded to the nearest whole percent (e.g. "33%").
    """
    return compute_percentage_change(start_value, end_value)


@make_tool
def get_all_movements_for_year_tool(year: int) -> Dict[str, int]:
    """Return a mapping of every movement / balance category for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        Dict[str, int]: Mapping ``{category_description: amount}``.
    """
    return get_all_movements_for_year(year)


@make_tool
def get_year_commentary_tool(year: int) -> str:  # noqa: D401
    """Retrieve narrative commentary for a given fiscal year (contextual noise).

    Args:
        year (int): Fiscal year.

    Returns:
        str: Commentary text (may be empty).
    """
    return get_year_commentary(year)


@make_tool
def compute_absolute_change_tool(start_value: Union[int, float], end_value: Union[int, float]) -> int:  # noqa: D401
    """Return the arithmetic difference ``end_value − start_value``.

    Args:
        start_value (int | float): Starting value.
        end_value   (int | float): Ending value.

    Returns:
        int: Simple difference in the same units as the inputs.
    """
    return compute_absolute_change(start_value, end_value)


# ---------------------------------------------------------------------------
# 2.  Helper – build ToolCallingAgent wired up with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key (str | None): API key for the provider.
        api_base (str | None): Optional non-standard API base URL.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_categories_tool,
        get_amount_for_category_tool,
        compute_percentage_change_tool,
        get_all_movements_for_year_tool,
        get_year_commentary_tool,
        compute_absolute_change_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,       # avoid runaway loops
        verbosity_level=20, # collect detailed trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 3.  Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the financial-analysis agent and persist its answer / trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file where reasoning & tool-call history will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    # Serialise reasoning steps – fall back to str if pydantic model_dump unavailable
    messages_serialised = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
    ]
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()