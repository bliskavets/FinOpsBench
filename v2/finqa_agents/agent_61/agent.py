import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it with\n"
        "`pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_component_codes,
    get_component_name,
    get_component_balance_billion,
    get_component_share_percent,
    compute_total_portfolio,
    get_snapshot_total_via_sum,
    get_top_components_by_share,
)

###############################################################################
# Helper – wrap each low-level Python callable into a smolagents Tool.
###############################################################################


@_make_tool
def list_component_codes_tool() -> List[str]:
    """Return all component codes that build up the loan portfolio.

    Returns:
        List[str]: e.g. ``["AUTO", "CC", "HELOC", ...]``
    """
    return list_component_codes()


@_make_tool
def get_component_name_tool(component_code: str) -> str:
    """Translate a component *code* into its human-readable name.

    Args:
        component_code (str): The short code identifying a loan component
            (for example ``"HELOC"``).

    Returns:
        str: Descriptive name such as ``"Home-Equity Lines of Credit"``.
    """
    return get_component_name(component_code)


@_make_tool
def get_component_balance_billion_tool(snapshot_date: str, component_code: str) -> float:
    """Outstanding balance (in **billions**) for a component on a given date.

    Args:
        snapshot_date (str): Date in ISO format ``YYYY-MM-DD`` (e.g. ``"2014-12-31"``).
        component_code (str): Component code whose balance will be returned.

    Returns:
        float: Balance in billions of USD.
    """
    return get_component_balance_billion(snapshot_date, component_code)


@_make_tool
def get_component_share_percent_tool(snapshot_date: str, component_code: str) -> float:
    """Percentage share that a component represents of the total portfolio.

    Args:
        snapshot_date (str): Date in ISO format ``YYYY-MM-DD``.
        component_code (str): Component code to look up.

    Returns:
        float: Share percentage (0–100).
    """
    return get_component_share_percent(snapshot_date, component_code)


@_make_tool
def compute_total_portfolio_tool(balance_billion: float, share_percent: float) -> float:
    """Compute the total portfolio size from a component's balance & share.

    Args:
        balance_billion (float): Component balance in billions of USD.
        share_percent (float): Percentage (0–100) that *balance_billion* represents.

    Returns:
        float: Implied total portfolio size in billions of USD.
    """
    return compute_total_portfolio(balance_billion, share_percent)


@_make_tool
def get_snapshot_total_via_sum_tool(snapshot_date: str) -> float:
    """Return total portfolio size by summing all component balances.

    Args:
        snapshot_date (str): Date in ISO format ``YYYY-MM-DD``.

    Returns:
        float: Sum of balances across all components (in billions).
    """
    return get_snapshot_total_via_sum(snapshot_date)


@_make_tool
def get_top_components_by_share_tool(snapshot_date: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* components ranked by share percentage.

    Args:
        snapshot_date (str): Date in ISO format ``YYYY-MM-DD``.
        top_n (int, optional): How many components to return. Defaults to 3.

    Returns:
        List[Tuple[str, float]]: ``[(component_code, share_percent), ...]``.
    """
    return get_top_components_by_share(snapshot_date, top_n)


# ---------------------------------------------------------------------------
# Build a ToolCallingAgent wired to the finance tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` with all finance tools.

    Args:
        model_name (str): Chat model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): API key for the provider.
        api_base (str | None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to receive a system prompt.
    """

    tools = [
        list_component_codes_tool,
        get_component_name_tool,
        get_component_balance_billion_tool,
        get_component_share_percent_tool,
        compute_total_portfolio_tool,
        get_snapshot_total_via_sum_tool,
        get_top_components_by_share_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Capture reasoning for the verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # run_result.messages may contain Pydantic BaseModel objects → make JSON-serialisable
    serialisable_messages = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
    ]
    verbose_payload = {
        "answer": final_answer,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()