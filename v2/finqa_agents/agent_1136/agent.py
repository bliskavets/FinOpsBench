import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – smolagents must be installed by the judge
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level logic implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cta_components_for_year as _list_cta_components_for_year,
    get_quarterly_amounts as _get_quarterly_amounts,
    get_yearly_component_total as _get_yearly_component_total,
    absolute_value as _absolute_value,
    compare_absolute as _compare_absolute,
    bool_to_yes_no as _bool_to_yes_no,
    total_stock_cash_spent as _total_stock_cash_spent,
)

################################################################################
#                         Wrappers exposed as *TOOLS*                          #
################################################################################


@make_tool
def list_cta_components_for_year(year: int) -> List[str]:
    """Return the distinct CTA *component codes* that exist in the dataset for
    a given fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        A list of strings such as ``[\"translation_adj\", \"tax_effect\", ...]``.
    """
    return _list_cta_components_for_year(year)


@make_tool
def get_quarterly_amounts(year: int, component_code: str) -> List[int]:
    """Return the quarterly amounts for one CTA component in a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).
        component_code: Code returned by :pyfunc:`list_cta_components_for_year`,
            such as ``"translation_adj"`` or ``"tax_effect"``.

    Returns:
        A list with up to four integers (one per quarter, in *thousands*).
    """
    return _get_quarterly_amounts(year, component_code)


@make_tool
def get_yearly_component_total(year: int, component_code: str) -> int:
    """Return the aggregated *yearly* amount for a CTA component.

    Args:
        year: Four-digit fiscal year.
        component_code: CTA component code whose total should be calculated.

    Returns:
        Signed integer total (in thousands).
    """
    return _get_yearly_component_total(year, component_code)


@make_tool
def absolute_value(number: int) -> int:
    """Return ``abs(number)``.

    Args:
        number: Integer whose absolute value is requested.

    Returns:
        The non-negative absolute value of *number*.
    """
    return _absolute_value(number)


@make_tool
def compare_absolute(first: int, second: int) -> bool:
    """Compare the *absolute magnitudes* of two integers.

    Args:
        first: First integer.
        second: Second integer.

    Returns:
        ``True`` if ``|first|`` is **strictly greater** than ``|second|``,
        otherwise ``False``.
    """
    return _compare_absolute(first, second)


@make_tool
def bool_to_yes_no(flag: bool) -> str:
    """Convert a boolean value to the string literal ``"yes"`` or ``"no"``.

    Args:
        flag: Boolean to convert.

    Returns:
        ``"yes"`` when *flag* is ``True``; otherwise ``"no"``.
    """
    return _bool_to_yes_no(flag)


# --------------------------  Distraction tool  ------------------------------
@make_tool
def total_stock_cash_spent(year: int) -> int:
    """Return the cash spent on share repurchases in a fiscal year.

    This information is unrelated to the target question but is exposed to
    increase the agent's action space.

    Args:
        year: Fiscal year.

    Returns:
        Total cash spent (in thousands of USD).
    """
    return _total_stock_cash_spent(year)

################################################################################
#                           AGENT CONSTRUCTION                                 #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a :class:`smolagents.ToolCallingAgent` wired to the CTA tools.

    Args:
        model_name: Chat-completion model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    Provider API key (if required).
        api_base:   Optional custom API base URL.

    Returns:
        Configured :class:`ToolCallingAgent` instance.
    """

    tool_objects = [
        list_cta_components_for_year,
        get_quarterly_amounts,
        get_yearly_component_total,
        absolute_value,
        compare_absolute,
        bool_to_yes_no,
        total_stock_cash_spent,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Keep reasoning chain for debugging
        return_full_result=True,
    )
    return agent

################################################################################
#                                   CLI                                        #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the CTA comparison agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning steps & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the LLM backend")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build the agent and run it
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ``result.output`` – the assistant's final answer (expected "yes" / "no")
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
