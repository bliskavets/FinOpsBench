import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_gaap_cash_from_operations,
    list_securitization_quarters,
    get_quarterly_securitization_amount,
    get_total_securitization_amount,
    compute_adjusted_cash_from_operations,
    compute_percentage,
    get_dividends_paid,
    get_capex,
    list_all_metrics,
)

# ---------------------------------------------------------------------------
# Wrap raw Python callables into smolagents.Tool objects
# ---------------------------------------------------------------------------
# NOTE:  The smolagents JSON-schema generator expects every parameter listed in
# the signature to be documented in the docstring.  We therefore follow the
# Google-style docstring convention ("Args:" section).


@_tool
def get_gaap_cash_from_operations_tool(year: int) -> float:  # noqa: D401
    """Return GAAP cash provided by operating activities for *year*.

    Args:
        year: Fiscal year (e.g., ``2010``).

    Returns:
        GAAP cash from operations, in millions of USD.
    """
    return get_gaap_cash_from_operations(year)


@_tool
def list_securitization_quarters_tool(year: int) -> List[str]:  # noqa: D401
    """List quarters that contain receivables-securitization data.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list such as ``["Q1", "Q2", "Q3", "Q4"]``.
    """
    return list_securitization_quarters(year)


@_tool
def get_quarterly_securitization_amount_tool(year: int, quarter: str) -> float:  # noqa: D401
    """Return the securitization-facility amount for the given *quarter*.

    Args:
        year: Fiscal year (e.g., 2010).
        quarter: Quarter label (``"Q1"`` … ``"Q4"``; case-insensitive).

    Returns:
        Amount in millions of USD for the specified quarter.
    """
    return get_quarterly_securitization_amount(year, quarter)


@_tool
def get_total_securitization_amount_tool(year: int) -> float:  # noqa: D401
    """Return the *annual* total drawn on the securitization facility.

    Args:
        year: Fiscal year.

    Returns:
        Total amount (sum of all quarters) in millions of USD.
    """
    return get_total_securitization_amount(year)


@_tool
def compute_adjusted_cash_from_operations_tool(year: int) -> float:  # noqa: D401
    """Compute GAAP operating cash plus securitization for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Adjusted cash provided by operations, in millions of USD.
    """
    return compute_adjusted_cash_from_operations(year)


@_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:  # noqa: D401
    """Compute *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Decimal precision for rounding (default ``1``).

    Returns:
        Percentage value rounded to *decimals* places.
    """
    return compute_percentage(part, whole, decimals)


# ---- Distractor / non-essential tools ------------------------------------
@_tool
def get_dividends_paid_tool(year: int) -> float:  # noqa: D401
    """Return dividends paid for *year* (noise data).

    Args:
        year: Fiscal year.

    Returns:
        Dividends paid in millions of USD, or ``None`` if not present.
    """
    return get_dividends_paid(year)  # type: ignore[return-value]


@_tool
def get_capex_tool(year: int) -> float:  # noqa: D401
    """Return capital expenditure for *year* (distractor).

    Args:
        year: Fiscal year.

    Returns:
        CAPEX value in millions of USD, or ``None`` if not present.
    """
    return get_capex(year)  # type: ignore[return-value]


@_tool
def list_all_metrics_tool(year: int) -> List[str]:  # noqa: D401
    """List miscellaneous metric names stored for *year*.

    Args:
        year: Fiscal year.

    Returns:
        List of metric identifiers found in the *miscellany_metrics* table.
    """
    return list_all_metrics(year)


# ---------------------------------------------------------------------------
# Helper: construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to the defined tools.

    Args:
        model_name: Underlying chat model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (if applicable).
        api_base: Custom API base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_list: List[Tool] = [
        get_gaap_cash_from_operations_tool,
        list_securitization_quarters_tool,
        get_quarterly_securitization_amount_tool,
        get_total_securitization_amount_tool,
        compute_adjusted_cash_from_operations_tool,
        compute_percentage_tool,
        # Distractors
        get_dividends_paid_tool,
        get_capex_tool,
        list_all_metrics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=0,  # suppress tool chatter in stdout
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var can also be used)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt that grounds the conversation
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist plain answer and verbose trace
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": run_result.messages,  # agent/tool interaction history
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
