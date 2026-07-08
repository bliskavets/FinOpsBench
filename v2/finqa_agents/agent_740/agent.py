import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_child_segments,
    get_operating_income_by_segment,
    get_total_operating_income,
    calculate_percentage,
    convert_amount,
    get_exchange_rate,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – every function MUST have a return-type annotation
# ---------------------------------------------------------------------------


@_tool
def list_child_segments_tool(parent_segment: str) -> List[str]:
    """Return the direct child-segment names of *parent_segment*.

    Args:
        parent_segment: The name of the segment whose immediate children are
            requested (e.g., "asia-pacific").

    Returns:
        A list containing the names of the direct child segments. If the
        segment has no children, an empty list is returned.
    """
    return list_child_segments(parent_segment)


@_tool
def get_operating_income_by_segment_tool(segment: str, year: int, currency: str = "USD") -> float:
    """Fetch operating income (thousands) for a specific *segment* and *year*.

    Args:
        segment:  Segment name (case-insensitive, e.g., "asia-pacific").
        year:     Fiscal year (e.g., 2016).
        currency: Desired reporting currency. If different from the stored
                  currency, the value is FX-converted automatically.

    Returns:
        Operating income expressed in thousands of the requested currency.
    """
    return get_operating_income_by_segment(segment, year, currency)


@_tool
def get_total_operating_income_tool(year: int, currency: str = "USD") -> float:
    """Return company-wide total operating income for *year*.

    Args:
        year:     Fiscal year (e.g., 2016).
        currency: Currency in which the result should be expressed. Defaults
                  to "USD".

    Returns:
        Total operating income in thousands of the requested currency.
    """
    return get_total_operating_income(year, currency)


@_tool
def calculate_percentage_tool(part: float, whole: float, as_string: bool = True) -> Union[str, float]:
    """Convert two numbers into a percentage.

    Args:
        part:       Numerator value.
        whole:      Denominator value.
        as_string:  When *True* (default) returns a human-readable string such
                     as "16%".  When *False* returns the raw float.

    Returns:
        The percentage representation of *part* / *whole*.
    """
    return calculate_percentage(part, whole, as_string)


# ---------------------------  Distractor tools  ----------------------------


@_tool
def convert_amount_tool(amount: float, from_currency: str, to_currency: str, year: int) -> float:
    """Convert *amount* from *from_currency* to *to_currency* using stored FX data.

    NOTE: This is intentionally a decoy tool – not required for the optimal
    solution to the target question.

    Args:
        amount:         Monetary amount to convert.
        from_currency:  ISO currency code of the original amount.
        to_currency:    ISO currency code to convert into.
        year:           Fiscal year for which the FX rate should be applied.

    Returns:
        The *amount* converted into *to_currency*.
    """
    return convert_amount(amount, from_currency, to_currency, year)


@_tool
def get_exchange_rate_tool(year: int, currency: str) -> float:
    """Retrieve the USD exchange rate for *currency* in *year* (decoy tool).

    Args:
        year:     Fiscal year (e.g., 2016).
        currency: ISO currency code (e.g., "EUR").

    Returns:
        The conversion rate expressed as "1 *currency* = X USD".
    """
    return get_exchange_rate(year, currency)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: OpenAI-compatible chat-model name.
        api_key:    API key for the model provider (if required).
        api_base:   Alternative base URL for the model provider.

    Returns:
        A configured ToolCallingAgent instance with access to the finance tools.
    """

    tool_registry = [
        list_child_segments_tool,
        get_operating_income_by_segment_tool,
        get_total_operating_income_tool,
        calculate_percentage_tool,
        convert_amount_tool,    # intentional distractor
        get_exchange_rate_tool, # intentional distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the supplied system prompt and save outputs for grading."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Handle return type (string or ToolResult object)
    if isinstance(result, str):
        final_answer = result
        full_payload = {"output": final_answer}
    else:
        final_answer = str(result.output)
        full_payload = {"output": final_answer, "messages": str(result.messages)}

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(full_payload, indent=2))


if __name__ == "__main__":
    main()
