import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent                  # type: ignore
    from smolagents.models import OpenAIModel                 # type: ignore
    from smolagents.tools import tool as _make_tool           # type: ignore
except ImportError as exc:   # pragma: no cover – eval env should provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_financial_categories,
    get_category_code_by_description,
    get_fx_impact,
    compute_difference,
    get_average_fx_rate,
    convert_local_to_usd,
)

###############################################################################
# 1️⃣  Wrap low-level helpers into @tool-decorated callables                   #
###############################################################################

@_make_tool
def list_available_financial_categories_tool() -> List[str]:
    """Return every human-readable financial category that exists in the DB.

    Returns:
        List[str]: A list such as ["Revenue", "Net earnings", ...].
    """
    return list_available_financial_categories()


@_make_tool
def get_category_code_by_description_tool(description: str) -> str:  # noqa: D401
    """Translate *description* into its canonical category code.

    Args:
        description (str): Human-readable description such as "Revenue" or "Net earnings".

    Returns:
        str: Canonical code (e.g. "REV", "NET").
    """
    return get_category_code_by_description(description)


@_make_tool
def get_fx_impact_tool(
    year: int,
    category_code: str,
    direction: str | None = "unfavourable",
) -> int:
    """Fetch the FX impact in USD millions for the specified filters.

    Args:
        year (int): Fiscal year (e.g. 2015).
        category_code (str): Canonical category code (e.g. "REV").
        direction (str, optional): Either "favourable" or "unfavourable". Defaults to "unfavourable".

    Returns:
        int: Impact expressed in USD millions.
    """
    return get_fx_impact(year, category_code, direction or "unfavourable")


@_make_tool
def compute_difference_tool(value_a: int, value_b: int) -> int:  # noqa: D401
    """Compute *value_a − value_b*.

    Args:
        value_a (int): Minuend.
        value_b (int): Subtrahend.

    Returns:
        int: The arithmetic difference ``value_a - value_b``.
    """
    return compute_difference(value_a, value_b)


# ---------------------------  Decoy utilities  -----------------------------

@_make_tool
def get_average_fx_rate_tool(as_of_date: str, currency: str) -> Optional[float]:
    """Return the historical FX rate for *currency* on *as_of_date*.

    Args:
        as_of_date (str): Date in ISO format ``YYYY-MM-DD``.
        currency (str): ISO currency code (e.g. "EUR").

    Returns:
        float | None: Units of *currency* per 1 USD, or ``None`` when unavailable.
    """
    return get_average_fx_rate(as_of_date, currency)


@_make_tool
def convert_local_to_usd_tool(amount_local: float, as_of_date: str, currency: str) -> Optional[float]:
    """Convert a local-currency amount to USD using the stored FX rate.

    Args:
        amount_local (float): Amount denominated in the local currency.
        as_of_date (str): Date of the FX rate to use (``YYYY-MM-DD``).
        currency (str): ISO currency code corresponding to *amount_local*.

    Returns:
        float | None: Equivalent USD amount, or ``None`` if the FX rate is missing.
    """
    return convert_local_to_usd(amount_local, as_of_date, currency)

###############################################################################
# 2️⃣  Helper routine that instantiates the ToolCallingAgent                  #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Chat-model ID (e.g. ``gpt-3.5-turbo-0613``).
        api_key (str | None, optional): Provider API key.
        api_base (str | None, optional): Alternate base URL.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    tools = [
        list_available_financial_categories_tool,
        get_category_code_by_description_tool,
        get_fx_impact_tool,
        compute_difference_tool,
        get_average_fx_rate_tool,   # decoy
        convert_local_to_usd_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Provider base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = str(agent_result.output).strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose reasoning trace
    verbose_payload = {
        "output": agent_result.output,
        "messages": getattr(agent_result, "messages", None),
        "steps": getattr(agent_result, "steps", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()