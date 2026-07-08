import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents imports (expected to be available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_venture_id_by_name,
    list_dividend_years_for_venture,
    get_dividend_local,
    convert_to_usd,
    calculate_percentage_growth,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a proper LLM-callable tool.  IMPORTANT: smolagents will
# attempt to build a JSON schema from the docstring, therefore every argument
# MUST be documented in an "Args:" section.  Failing to do so triggers the
# DocstringParsingException we saw previously.
# ---------------------------------------------------------------------------


@make_tool
def get_venture_id_by_name_tool(venture_name: str) -> int:  # noqa: D401
    """Return the internal numeric id for a venture.

    Args:
        venture_name: **Exact** name of the venture whose primary-key id is
            requested.
    Returns:
        The database id (integer) associated with *venture_name*.
    """
    return get_venture_id_by_name(venture_name)


@make_tool
def list_dividend_years_for_venture_tool(venture_id: int) -> List[int]:  # noqa: D401
    """List fiscal years for which a venture recorded a dividend.

    Args:
        venture_id: Numeric id of the venture obtained via
            ``get_venture_id_by_name_tool``.
    Returns:
        Sorted list of fiscal years (integers).
    """
    return list_dividend_years_for_venture(venture_id)


@make_tool
def get_dividend_local_tool(venture_id: int, fiscal_year: int) -> List:  # noqa: D401
    """Fetch a dividend amount expressed in the venture’s local currency.

    Args:
        venture_id: Numeric id of the venture.
        fiscal_year: 4-digit fiscal year (e.g., 2010).
    Returns:
        A two-element list ``[amount_local, currency_code]`` where
        ``amount_local`` is a *float* (millions) and ``currency_code`` is the
        ISO string (e.g., "CNY").
    """
    amount, currency = get_dividend_local(venture_id, fiscal_year)
    return [amount, currency]


@make_tool
def convert_to_usd_tool(amount_local: float, currency: str, fiscal_year: int) -> float:  # noqa: D401
    """Convert a local-currency amount to USD.

    Args:
        amount_local: Amount in the original currency (millions).
        currency: ISO currency code of the *amount_local* (e.g., "CNY").
        fiscal_year: Fiscal year whose average FX rate should be used.
    Returns:
        Equivalent amount in USD (millions, one-decimal precision).
    """
    return convert_to_usd(amount_local, currency, fiscal_year)


@make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Starting amount (base).
        new_value: Ending amount.
    Returns:
        Percentage growth rounded to one decimal place.
    """
    return calculate_percentage_growth(old_value, new_value)


# A harmless distraction tool ------------------------------------------------
@make_tool
def echo_tool(text: str) -> str:  # noqa: D401
    """Return the *text* exactly as provided (decoy utility).

    Args:
        text: Arbitrary string.
    Returns:
        The same string that was passed in.
    """
    return text


# ---------------------------------------------------------------------------
# Helper to construct a ready-to-run ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the LLM agent wired to our toolset."""

    tools = [
        get_venture_id_by_name_tool,
        list_dividend_years_for_venture_tool,
        get_dividend_local_tool,
        convert_to_usd_tool,
        calculate_percentage_growth_tool,
        echo_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Launch the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the full agent trace (messages & answer) will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # "run_result" is a FinalToolResult dataclass; its ``output`` holds the answer
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
