import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_restricted_stock_figure,
    get_esp_policy_value,
    compute_percentage_of_amount,
    format_million_amount,
    list_restricted_stock_figure_types,
    list_policy_names,
    get_misc_financial_metric,
)

###############################################################################
#                           Tool wrappers (JSON schema friendly)             #
###############################################################################

@make_tool
def get_restricted_stock_figure_tool(year: int, figure_type: str) -> float:
    """Return a restricted-stock *figure* for a given fiscal year.

    Args:
        year: Fiscal year to query (e.g. 2008).
        figure_type: The category of figure required – for example
            "expense", "unrecognised", "vested_value", etc.

    Returns:
        The requested amount expressed in millions of U.S. dollars.
    """
    return get_restricted_stock_figure(year, figure_type)


@make_tool
def get_esp_policy_value_tool(policy_name: str) -> float:
    """Fetch a numeric value from the Employee Stock Purchase (ESP) policy table.

    Args:
        policy_name: Name of the ESP policy parameter to retrieve, such as
            "max_purchase_percentage".

    Returns:
        The policy value as a float.
    """
    return get_esp_policy_value(policy_name)


@make_tool
def compute_percentage_of_amount_tool(amount_million: float, percentage: float) -> float:
    """Calculate *percentage* % of *amount_million*.

    Args:
        amount_million: Base amount in millions of USD.
        percentage: Percentage to apply (e.g. 20 for 20 %).

    Returns:
        Resulting value in millions of USD, rounded to 4 decimals.
    """
    return compute_percentage_of_amount(amount_million, percentage)


@make_tool
def format_million_amount_tool(amount_million: float, precision: int = 2) -> str:
    """Format a monetary amount into a string such as "$ 1.14 million".

    Args:
        amount_million: Amount in millions of USD.
        precision: Number of decimal places (default is 2).

    Returns:
        Human-readable formatted string.
    """
    return format_million_amount(amount_million, precision)

###############################################################################
#                       Auxiliary / distraction wrappers                     #
###############################################################################

@make_tool
def list_restricted_stock_figure_types_tool(year: int = None) -> List[str]:
    """List the distinct *figure_type* values present in the data set.

    Args:
        year: Optional fiscal year to filter by. If omitted, figure types for
            all years are returned.

    Returns:
        A list of strings representing the available figure types.
    """
    return list_restricted_stock_figure_types(year)


@make_tool
def list_policy_names_tool() -> List[str]:
    """Return all ESP plan policy names stored in the database.

    Returns:
        List of policy-name strings.
    """
    return list_policy_names()


@make_tool
def get_misc_financial_metric_tool(year: int, metric_name: str) -> float:
    """Retrieve a miscellaneous financial metric (mostly a distractor).

    Args:
        year: Fiscal year to query.
        metric_name: Name of the metric (e.g. "roe").

    Returns:
        The metric value as a float.
    """
    return get_misc_financial_metric(year, metric_name)

###############################################################################
#                               Agent factory                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all registered tools.

    Args:
        model_name: Identifier of the chat-model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the provider (if required).
        api_base: Optional custom API base URL.

    Returns:
        A configured ToolCallingAgent ready for inference.
    """

    tools = [
        get_restricted_stock_figure_tool,
        get_esp_policy_value_tool,
        compute_percentage_of_amount_tool,
        format_million_amount_tool,
        list_restricted_stock_figure_types_tool,
        list_policy_names_tool,
        get_misc_financial_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # generous allowance for reasoning/tool calls
        verbosity_level=20,  # capture intermediate chain-of-thought & calls
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                      #
###############################################################################

def main() -> None:
    """Entry-point for command-line execution."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt supplied by the environment / evaluator
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # result.output contains the final answer

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs expected by the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
