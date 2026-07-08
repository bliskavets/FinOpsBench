import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in eval image
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    get_category_id,
    get_year_id,
    list_accounting_methods,
    get_method_id,
    get_total_balance_million,
    convert_million_to_billion,
    round_up_to_tenth,
    get_balance_component,
    convert_unit,
)

###############################################################################
# 🛠  Tool wrappers – every argument **must** be documented so that            #
#      smolagents can derive a JSON schema automatically.                     #
###############################################################################

@make_tool
def list_all_categories_tool() -> List[str]:
    """Return all financing-category names present in the database.

    Returns:
        List[str]: A list of category names (e.g. "securities borrowed").
    """
    return list_all_categories()


@make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a category label into its surrogate key.

    Args:
        category_name (str): Human-readable category label exactly as stored
            in the database (case sensitive).

    Returns:
        int: Internal ID for *category_name* in the `categories` dimension.
    """
    return get_category_id(category_name)


@make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar year into its surrogate key.

    Args:
        year (int): Calendar year (e.g. 2010).

    Returns:
        int: Internal ID in the `years` dimension.
    """
    return get_year_id(year)


@make_tool
def list_accounting_methods_tool() -> Dict[str, str]:
    """Return the available accounting-method codes and their descriptions.

    Returns:
        Dict[str, str]: Mapping like {"FV": "Fair value option", ...}.
    """
    return list_accounting_methods()


@make_tool
def get_method_id_tool(method_code: str) -> int:
    """Return the surrogate key for an accounting-method code.

    Args:
        method_code (str): Short code such as "FV", "HC", etc.

    Returns:
        int: Internal ID in the `accounting_methods` dimension.
    """
    return get_method_id(method_code)


@make_tool
def get_total_balance_million_tool(year: int, category_name: str) -> float:
    """Return the total year-end balance for the given slice (unit: million).

    Args:
        year (int): Calendar year (e.g. 2010).
        category_name (str): Financing-category label.

    Returns:
        float: Amount in *millions* of USD.
    """
    return get_total_balance_million(year, category_name)


@make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert an amount from millions to billions of USD.

    Args:
        amount_million (float): Monetary amount expressed in millions.

    Returns:
        float: Same amount expressed in billions (divided by 1,000).
    """
    return convert_million_to_billion(amount_million)


@make_tool
def round_up_to_tenth_tool(amount_billion: float) -> float:
    """Round *up* to the next tenth of a billion.

    Args:
        amount_billion (float): Monetary amount in billions.

    Returns:
        float: Amount rounded **upwards** to one decimal place (0.1).
    """
    return round_up_to_tenth(amount_billion)


@make_tool
def get_balance_component_tool(year: int, category_name: str, method_code: str) -> Tuple[float, str]:
    """Return the accounting-method slice for a balance.

    Args:
        year (int): Calendar year.
        category_name (str): Financing-category label.
        method_code (str): Accounting-method code (e.g. "FV").

    Returns:
        Tuple[float, str]: (amount, unit) where *unit* is "million" or "billion".
    """
    return get_balance_component(year, category_name, method_code)


@make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert between the units "million" and "billion".

    Args:
        amount (float): Monetary amount.
        from_unit (str): Unit of *amount* ("million" or "billion").
        to_unit (str): Desired output unit ("million" or "billion").

    Returns:
        float: Converted amount in *to_unit*.
    """
    return convert_unit(amount, from_unit, to_unit)

###############################################################################
# 🌟 Build the agent                                                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the finance-data tools.

    Args:
        model_name (str, optional): Chat-model name (OpenAI compatible).
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Alternative API base if using a proxy.

    Returns:
        ToolCallingAgent: Configured agent ready to `run(prompt)`.
    """

    tool_objects = [
        list_all_categories_tool,
        get_category_id_tool,
        get_year_id_tool,
        list_accounting_methods_tool,
        get_method_id_tool,
        get_total_balance_million_tool,
        convert_million_to_billion_tool,
        round_up_to_tenth_tool,
        get_balance_component_tool,
        convert_unit_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous allowance for exploration
        verbosity_level=1,     # 0 = silent, >0 = debug prints
        return_full_result=True,
    )
    return agent

###############################################################################
# 🚀 CLI entry-point                                                           #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the JPM-Chase QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the text file containing the system prompt.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's final answer will be written.",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing full agent output incl. reasoning & tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (plain answer + verbose JSON)
    final_answer: str = agent_result.output.strip()

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages
        ],
    }

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()