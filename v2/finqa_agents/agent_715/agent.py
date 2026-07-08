import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluator supplies package
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_personal_injury_expense_components,
    get_personal_injury_liability_components,
    thousands_to_millions,
    compute_ratio,
)

###############################################################################
# Internal helper (not exposed to LLM)                                        #
###############################################################################

def _total_amount_thousands(components: List[Tuple[str, float]]) -> float:
    """Return the sum of the *amount_thousands* column contained in
    ``components``.

    Args:
        components (list[tuple[str, float]]):
            A list whose items are ``(category_name, amount_thousands)``.

    Returns:
        float: Total amount in **thousands** of U.S. dollars.
    """
    return round(sum(amount for _cat, amount in components), 2)

###############################################################################
# Tool wrappers (these ARE visible to the language model)                     #
###############################################################################


@make_tool
def get_total_personal_injury_expense_thousands_tool(year: int) -> float:
    """Return the **total** personal-injury *expense* for ``year``.

    All monetary figures are stored in the database in **thousands** of USD.

    Args:
        year (int): Fiscal year for which the expense should be returned
            (e.g., ``2006``).

    Returns:
        float: Total personal-injury expense expressed in **thousands** of
        U.S. dollars.
    """
    comps = get_personal_injury_expense_components(year)
    return _total_amount_thousands(comps)


@make_tool
def get_total_personal_injury_liability_thousands_tool(year: int) -> float:
    """Return the **total** accrued personal-injury *liability* for ``year``.

    Args:
        year (int): Fiscal year of interest (e.g., ``2006``).

    Returns:
        float: Total accrued liability expressed in **thousands** of U.S.
        dollars.
    """
    comps = get_personal_injury_liability_components(year)
    return _total_amount_thousands(comps)


@make_tool
def thousands_to_millions_tool(amount_thousands: float, decimals: int = 3) -> float:
    """Convert an amount from **thousands** → **millions** of USD.

    Args:
        amount_thousands (float): Amount expressed in thousands of dollars.
        decimals (int, optional): Decimal places to round the result to.
            Defaults to ``3``.

    Returns:
        float: Equivalent amount expressed in millions of dollars.
    """
    return thousands_to_millions(amount_thousands, decimals)


@make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute ``numerator / denominator`` and round the outcome.

    Args:
        numerator (float): The numerator of the ratio.
        denominator (float): The denominator of the ratio (must be non-zero).
        decimals (int, optional): Number of decimal places for rounding.
            Defaults to ``2``.

    Returns:
        float: The rounded ratio.
    """
    return compute_ratio(numerator, denominator, decimals)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the financial tools.

    Args:
        model_name (str): Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key (str | None): Provider API key. If ``None``, the provider SDK
            will fall back to its default environment variable lookup.
        api_base (str | None): Alternate base URL for self-hosted deployments.

    Returns:
        ToolCallingAgent: Configured agent instance ready for ``run()``.
    """
    tools = [
        get_total_personal_injury_expense_thousands_tool,
        get_total_personal_injury_liability_thousands_tool,
        thousands_to_millions_tool,
        compute_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Run the agent with the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning & tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI).")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – can be set via env var).")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [
            (m.model_dump() if hasattr(m, "model_dump") else str(m)) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
