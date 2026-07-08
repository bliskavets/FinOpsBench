import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (tool implementations)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_factors_with_decrease,
    get_factor_amount,
    sum_numbers,
    get_factor_category,
)

# ---------------------------------------------------------------------------
# Tools exposed to the LLM – every argument MUST be documented in the
# docstring so that *smolagents* can auto-generate the JSON schema.
# ---------------------------------------------------------------------------

@make_tool
def list_factors_with_decrease_tool(period: str) -> List[Dict[str, Any]]:  # noqa: E501
    """Return the factors that show a decrease during *period*.

    Args:
        period: Accounting period label (for example, "2010-2011").

    Returns:
        A list of dictionaries.  Each dictionary contains:
            * ``id`` – unique identifier of the factor (``int``).
            * ``factor_name`` – human-readable name (``str``).
            * ``category_name`` – category the factor belongs to (``str``).
    """
    return list_factors_with_decrease(period)


@make_tool
def get_factor_amount_tool(
    factor_id: int,
    period: str,
    direction: str = "decrease",
) -> Optional[float]:  # noqa: E501
    """Fetch the disclosed monetary amount for a factor.

    Args:
        factor_id: Unique identifier of the factor (as returned by
            ``list_factors_with_decrease_tool``).
        period: Accounting period label (for example, "2010-2011").
        direction: Either "increase" or "decrease".  Defaults to "decrease".

    Returns:
        The amount (in millions of USD) or ``None`` when the figure is not
        disclosed.
    """
    return get_factor_amount(factor_id, period, direction)


@make_tool
def sum_numbers_tool(values: List[Optional[float]]) -> float:  # noqa: E501
    """Sum a list of numbers while skipping ``None`` entries.

    Args:
        values: Numeric values (millions of USD).  ``None`` entries are
            ignored.

    Returns:
        The total of all non-``None`` values.
    """
    return sum_numbers(values)


@make_tool
def get_factor_category_tool(factor_id: int) -> Optional[str]:  # noqa: E501
    """Return the category name for a factor.

    Args:
        factor_id: Unique identifier of the factor.

    Returns:
        The category name (e.g., "Fuel Costs") or ``None`` if the factor does
        not exist.
    """
    return get_factor_category(factor_id)


# ---------------------------------------------------------------------------
# Helper to instantiate the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our financial tools."""

    tool_objects = [
        list_factors_with_decrease_tool,
        get_factor_amount_tool,
        sum_numbers_tool,
        get_factor_category_tool,  # not strictly required but available
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the gross-revenue QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if using an alt provider)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & invoke LLM
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
