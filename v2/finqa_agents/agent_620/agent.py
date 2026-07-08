import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluator supplies smolagents
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *our* augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cash_flow_categories,
    get_cash_flow_amount,
    get_category_description,
    compute_total_cash_flow,
    sum_cash_flows,
    calculate_net_change_in_cash,
    get_yearly_adjustment_notes,
)

###############################################################################
# Wrapper objects – expose each Python function as an LLM-callable tool
###############################################################################


@make_tool
def list_cash_flow_categories_tool(core_only: bool = False) -> List[str]:
    """Return a list of cash-flow category codes.

    Args:
        core_only: When ``True`` only the *core* statement categories
            (operating / investing / financing) are included.  When ``False``
            the full list (including taxes, dividends, etc.) is returned.

    Returns:
        Alphabetically-sorted list of category codes (e.g. ``["financing", "investing", "operating"]``).
    """

    return list_cash_flow_categories(core_only=core_only)


@make_tool
def get_cash_flow_amount_tool(year: int, category_code: str) -> int:
    """Return the signed cash-flow amount for a single *year* / *category*.

    Args:
        year: Fiscal year of interest (e.g. ``2004``).
        category_code: Cash-flow category code obtained via
            :pyfunc:`list_cash_flow_categories_tool` (e.g. ``"operating"``).

    Returns:
        Signed amount in *USD millions* for the specified row.
    """

    return get_cash_flow_amount(year, category_code)


@make_tool
def get_category_description_tool(category_code: str) -> str:
    """Return a human-readable description for a cash-flow category code.

    Args:
        category_code: Code such as ``"investing"``.

    Returns:
        Descriptive label, for example ``"Net cash used for investing activities"``.
    """

    return get_category_description(category_code)


@make_tool
def compute_total_cash_flow_tool(year: int) -> int:
    """Sum *all* categories (core **and** secondary) for the given year.

    Args:
        year: Fiscal year (e.g. ``2004``).

    Returns:
        Aggregate signed cash-flow across every category (USD millions).
    """

    return compute_total_cash_flow(year)


@make_tool
def sum_cash_flows_tool(year: int, category_codes: List[str]) -> int:
    """Add together cash-flow amounts for an explicit subset of categories.

    Args:
        year: Fiscal year (e.g. ``2004``).
        category_codes: List of category codes to be summed (e.g.
            ``["operating", "investing"]``).

    Returns:
        Sum of the requested cash-flow rows (USD millions).
    """

    return sum_cash_flows(year, category_codes)


@make_tool
def calculate_net_change_in_cash_tool(year: int) -> int:
    """Shortcut that returns *net change in cash* for the specified year.

    The figure is computed as **operating + investing + financing**.

    Args:
        year: Fiscal year (e.g. ``2004``).

    Returns:
        Net change in cash (USD millions).
    """

    return calculate_net_change_in_cash(year)


@make_tool
def get_yearly_adjustment_notes_tool(year: int) -> List[Any]:
    """Fetch miscellaneous adjustment notes for a fiscal year.

    Args:
        year: Fiscal year (e.g. ``2004``).

    Returns:
        A list of tuples ``(note: str, impact: int)`` representing each
        adjustment and its signed impact (USD millions).
    """

    return get_yearly_adjustment_notes(year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier (default: ``gpt-3.5-turbo-0613``).
        api_key: OpenAI API key (if required by the runtime).
        api_base: Optional non-standard API endpoint.

    Returns:
        Configured :class:`~smolagents.ToolCallingAgent` instance.
    """

    tools = [
        list_cash_flow_categories_tool,
        get_cash_flow_amount_tool,
        get_category_description_tool,
        compute_total_cash_flow_tool,
        sum_cash_flows_tool,
        calculate_net_change_in_cash_tool,
        get_yearly_adjustment_notes_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # generous budget for exploration
        verbosity_level=20,  # high verbosity so evaluator can inspect calls
        return_full_result=True,
    )


###############################################################################
# CLI entry-point (as required by the problem specification)
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the cash-flow QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system prompt text file.",
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written."
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history.",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model name passed through to smolagents.",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": run_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
