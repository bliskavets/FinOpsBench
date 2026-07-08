import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (https://github.com/mithril-security/smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents is expected in eval env
    raise ImportError(
        "The 'smolagents' package must be installed in the execution runtime. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    get_company_ipo_id,
    get_ipo_net_proceeds_billion,
    find_redemption_ids,
    get_redemption_meta,
    get_redemption_cash_outflow_billion,
    sum_amounts,
    calculate_percentage,
    get_escrow_funding_amount_billion,
    get_misc_transaction_total,
)

# ===========================================================================
# Wrap each helper with @tool so that smolagents can expose it to the LLM.
# IMPORTANT:  smolagents parses the docstring to build a JSON schema for the
#             tool; therefore *every parameter* must be documented.
# ===========================================================================

@_make_tool
def get_company_ipo_id_tool(company: str) -> int:
    """Return the internal *ipo_id* for a company.

    Args:
        company: Full legal company name (e.g. "Visa Inc.").

    Returns:
        The integer primary-key `ipo_id` corresponding to *company*.
    """
    return get_company_ipo_id(company)


@_make_tool
def get_ipo_net_proceeds_billion_tool(ipo_id: int) -> float:
    """Fetch the net IPO proceeds for a given IPO.

    Args:
        ipo_id: Primary-key identifying the IPO in the database.

    Returns:
        Net proceeds expressed in **billions** of U.S. dollars (positive value).
    """
    return get_ipo_net_proceeds_billion(ipo_id)


@_make_tool
def find_redemption_ids_tool(
    ipo_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    share_class: Optional[str] = None,
    series: Optional[str] = None,
) -> List[int]:
    """List redemption_id values that satisfy the supplied filters.

    Args:
        ipo_id: The IPO to which redemptions must relate.
        start_date: ISO-8601 lower bound date ("YYYY-MM-DD"), inclusive.
        end_date: ISO-8601 upper bound date ("YYYY-MM-DD"), inclusive.
        share_class: Filter by share class (e.g. "B", "C").  *None* for no filter.
        series: Filter by series for class C shares (e.g. "I", "II"). *None* for no filter.

    Returns:
        A list of integer `redemption_id` values matching the criteria.
    """
    return find_redemption_ids(
        ipo_id,
        start_date=start_date,
        end_date=end_date,
        share_class=share_class,
        series=series,
    )


@_make_tool
def get_redemption_meta_tool(redemption_id: int) -> dict:
    """Retrieve metadata for a specific redemption.

    Args:
        redemption_id: Primary-key identifying the redemption event.

    Returns:
        A dictionary containing keys: `share_class`, `series`, `redemption_date`,
        and `cash_outflow_billion`.
    """
    return get_redemption_meta(redemption_id)


@_make_tool
def get_redemption_cash_outflow_billion_tool(redemption_id: int) -> float:
    """Return the cash outflow (billions USD) for a redemption.

    Args:
        redemption_id: Redemption identifier returned by other tools.

    Returns:
        The `cash_outflow_billion` value (may be negative).
    """
    return get_redemption_cash_outflow_billion(redemption_id)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of numeric amounts.

    Args:
        amounts: List of numeric values (floats).

    Returns:
        The summed value as float.
    """
    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Compute |part| / |whole| * 100 and format as a percentage string.

    Args:
        part: Numerator of the ratio (can be negative – absolute value is used).
        whole: Denominator of the ratio.
        precision: Number of decimal places to include in the result.

    Returns:
        Percentage string such as "70.2%".
    """
    return calculate_percentage(part, whole, precision)

# --------------------------- Optional / decoy tools ---------------------------

@_make_tool
def get_escrow_funding_amount_billion_tool(ipo_id: int) -> float:
    """Return the escrow-funding cash movement for a given IPO (noise).

    Args:
        ipo_id: IPO identifier.

    Returns:
        Escrow funding amount in billions USD.
    """
    return get_escrow_funding_amount_billion(ipo_id)


@_make_tool
def get_misc_transaction_total_tool(year: int) -> float:
    """Return the total of miscellaneous transactions recorded in *year*.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        Sum of `amount_billion` for misc transactions in that year.
    """
    return get_misc_transaction_total(year)


# ---------------------------------------------------------------------------
# Helper that assembles a ToolCallingAgent wired up with the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent.

    Args:
        model_name: The chat-model to use (default: gpt-3.5-turbo-0613).
        api_key: OpenAI API key.
        api_base: Alternative API base URL (optional).

    Returns:
        Configured ToolCallingAgent ready for `.run()`.
    """

    tools = [
        # Core tools for the optimal reasoning path
        get_company_ipo_id_tool,
        get_ipo_net_proceeds_billion_tool,
        find_redemption_ids_tool,
        get_redemption_meta_tool,
        get_redemption_cash_outflow_billion_tool,
        sum_amounts_tool,
        calculate_percentage_tool,
        # Decoy tools
        get_escrow_funding_amount_billion_tool,
        get_misc_transaction_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the system prompt and store the results on disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
