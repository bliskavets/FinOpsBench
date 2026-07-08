import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_products,
    get_product_sector,
    get_product_id,
    get_metric_id,
    get_yearly_metric_value,
    calculate_percent_decrease,
    get_random_financial_quote,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_all_products_tool() -> list:  # noqa: D401
    """Return a list with the names of all products stored in the database."""

    return list_all_products()


@_make_tool
def get_product_sector_tool(product_name: str) -> str:  # noqa: D401
    """Return the business sector for a product.

    Args:
        product_name: The exact name of the product as stored in the database.

    Returns:
        The name of the sector the product belongs to.
    """

    return get_product_sector(product_name)


@_make_tool
def get_product_id_tool(product_name: str) -> int:  # noqa: D401
    """Translate a product name into its internal numeric identifier.

    Args:
        product_name: The exact name of the product as stored in the database.

    Returns:
        The numeric id that uniquely identifies the product.
    """

    return get_product_id(product_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Translate a metric name into its internal numeric identifier.

    Args:
        metric_name: Metric name such as ``"sales"`` or ``"operating_profit"``.

    Returns:
        The numeric id representing the metric inside the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_yearly_metric_value_tool(product_id: int, metric_id: int, year: int) -> float:  # noqa: D401,E501
    """Fetch the numeric value for a metric of a product in a given year.

    Args:
        product_id: Numeric id of the product (see ``get_product_id_tool``).
        metric_id:  Numeric id of the metric  (see ``get_metric_id_tool``).
        year:       Four-digit calendar year (e.g., 2009).

    Returns:
        The stored numeric value for the requested triple.
    """

    return get_yearly_metric_value(product_id, metric_id, year)


@_make_tool
def calculate_percent_decrease_tool(previous_value: float, current_value: float) -> str:  # noqa: D401,E501
    """Calculate the percentage decrease from *previous_value* to *current_value*.

    Args:
        previous_value: The earlier (baseline) numeric value.
        current_value:  The later numeric value to compare against the baseline.

    Returns:
        Percentage decrease rounded to the nearest whole number, formatted like
        ``"21%"``.
    """

    return calculate_percent_decrease(previous_value, current_value)


# ---------------------------------------------------------------------------
# Distraction / decoy tool – not required for solving the task
# ---------------------------------------------------------------------------


@_make_tool
def get_random_financial_quote_tool() -> str:  # noqa: D401
    """Return a random inspirational quote about finance (purely decorative)."""

    return get_random_financial_quote()


###############################################################################
# Helper to build the ToolCallingAgent instance wired with our tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return the configured *smolagents* ToolCallingAgent."""

    tool_objects = [
        list_all_products_tool,
        get_product_sector_tool,
        get_product_id_tool,
        get_metric_id_tool,
        get_yearly_metric_value_tool,
        calculate_percent_decrease_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


###############################################################################
# Main – CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full reasoning / tool call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-style)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()