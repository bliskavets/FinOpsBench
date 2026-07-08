import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – will be present in eval env
    raise SystemExit(
        "The 'smolagents' package is required at runtime. Install with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our *augmented* tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_compensation_category_id,
    get_fiscal_year_id,
    fetch_expense_amount,
    list_years_for_category,
    compute_percentage,
    list_business_segments,
    get_segment_allocation_percent,
)

###############################################################################
# 1️⃣  Wrap low-level helpers in *smolagents* Tool objects                     #
###############################################################################

@_make_tool
def get_compensation_category_id_tool(name: str) -> int:
    """Return the primary-key ID for a compensation *category*.

    Args:
        name: Human-readable category label (for example, "restricted stock").

    Returns:
        Integer primary-key identifier of the requested category.
    """
    return get_compensation_category_id(name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal database ID for a given fiscal *year*.

    Args:
        year: Four-digit calendar year (example: 2005).

    Returns:
        Primary-key ID of the fiscal year inside the database.
    """
    return get_fiscal_year_id(year)


@_make_tool
def fetch_expense_amount_tool(category_id: int, fiscal_year_id: int) -> float:
    """Fetch the expense amount for the specified *category* and *year*.

    Args:
        category_id: Primary-key ID of the compensation category (see
            ``get_compensation_category_id_tool``).
        fiscal_year_id: Primary-key ID of the fiscal year (see
            ``get_fiscal_year_id_tool``).

    Returns:
        Expense amount expressed in **thousands** of US dollars.
    """
    return fetch_expense_amount(category_id, fiscal_year_id)


@_make_tool
def list_years_for_category_tool(category_id: int) -> List[int]:
    """List all fiscal years that contain data for the given *category*.

    Args:
        category_id: Primary-key ID of the compensation category.

    Returns:
        Chronologically-sorted list of fiscal years (e.g., ``[2004, 2005, 2006]``).
    """
    return list_years_for_category(category_id)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute and format ``(part / whole) × 100``.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of decimal places in the formatted percentage. Defaults to ``1``.

    Returns:
        Percentage string with a trailing "%" sign (e.g., ``"39.5%"``).
    """
    return compute_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Distractor tools – available but *not* required to solve the main question
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments (noise function)."""
    return list_business_segments()


@_make_tool
def get_segment_allocation_percent_tool(expense_fact_id: int, segment_name: str) -> float:
    """Return allocation percentage of an expense to a business segment.

    Args:
        expense_fact_id: Primary-key ID from the ``expense_fact`` table.
        segment_name: Name of the business segment.

    Returns:
        Allocation expressed as a decimal fraction (e.g., ``0.25`` for 25 %).
    """
    return get_segment_allocation_percent(expense_fact_id, segment_name)

###############################################################################
# 2️⃣  Build the Tool-Calling LLM agent                                       #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a :class:`~smolagents.ToolCallingAgent` wired to our tools.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the chosen model provider.
        api_base: Optional custom base URL (e.g., for Azure deployments).

    Returns:
        A fully-configured agent instance ready to be ``.run()``-ed with a prompt.
    """

    tools: List[Tool] = [
        get_compensation_category_id_tool,
        get_fiscal_year_id_tool,
        fetch_expense_amount_tool,
        list_years_for_category_tool,
        compute_percentage_tool,
        # Distractors ------------------------------------------------------
        list_business_segments_tool,
        get_segment_allocation_percent_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # generous budget
        verbosity_level=20,  # include chain-of-thought & tool calls in verbose log
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and persist its output."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Load system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # 2. Build and execute the agent
    # ------------------------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # Prepare verbose payload (make sure it is JSON-serialisable)
    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": [str(m) for m in agent_result.messages],
    }

    # ------------------------------------------------------------------
    # 3. Persist artefacts
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
