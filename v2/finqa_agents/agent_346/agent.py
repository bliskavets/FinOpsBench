import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' python package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool implementations (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reserve_components,
    get_reserve_component,
    list_quarterly_net_losses,
    sum_numbers,
    add,
    subtract,
    divide,
    multiply,
    convert_millions_to_billions,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – every docstring must list *all* parameters so
# the library can auto-generate the JSON schema.  ✅
# ---------------------------------------------------------------------------


@_make_tool
def list_reserve_components_tool(year: int, reserve_type: str) -> List[float]:
    """Return component amounts (billions USD) for the specified year.

    Args:
        year: Fiscal year (e.g. ``2009``).
        reserve_type: Either ``"gross"`` or ``"net"``.

    Returns:
        A list of component amounts expressed in **billions of USD**.
    """
    return list_reserve_components(year, reserve_type)


@_make_tool
def get_reserve_component_tool(year: int, reserve_type: str, component: str) -> float:
    """Return a single reserve component (billions USD).

    Args:
        year: Fiscal year (e.g. ``2009``).
        reserve_type: ``"gross"`` or ``"net"``.
        component: Component name, such as ``"core"`` or ``"A&E"``.

    Returns:
        The requested component amount in **billions of USD**.
    """
    return get_reserve_component(year, reserve_type, component)


@_make_tool
def list_quarterly_net_losses_tool(year: int) -> List[float]:
    """Return the 4 quarterly net losses for a given fiscal year.

    Args:
        year: Fiscal year (e.g. ``2009``).

    Returns:
        List with four numbers – each the net losses & loss expenses incurred
        in **millions of USD** for the respective quarter (Q1-Q4).
    """
    return list_quarterly_net_losses(year)


# ----------------------------- arithmetic helpers ---------------------------


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Sum a list of numeric values.

    Args:
        numbers: A list of numbers.

    Returns:
        The arithmetic sum of the supplied numbers.
    """
    return sum_numbers(numbers)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Add two numbers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        ``a + b``
    """
    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Subtract one number from another.

    Args:
        a: Minuend (the number to subtract **from**).
        b: Subtrahend (the number that is subtracted).

    Returns:
        ``a - b``
    """
    return subtract(a, b)


@_make_tool
def divide_tool(numerator: float, denominator: float) -> float:
    """Divide two numbers.

    Args:
        numerator: The dividend.
        denominator: The divisor. Must be non-zero.

    Returns:
        ``numerator / denominator``
    """
    return divide(numerator, denominator)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        ``a * b``
    """
    return multiply(a, b)


@_make_tool
def convert_millions_to_billions_tool(value_million: float) -> float:
    """Convert an amount from millions to billions.

    Args:
        value_million: Amount expressed in **millions** of USD.

    Returns:
        Same amount expressed in **billions** of USD (i.e., divided by 1,000).
    """
    return convert_millions_to_billions(value_million)


# ---------------------------------------------------------------------------
# Helper : build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired with our financial tools.

    Args:
        model_name: Chat-model name to use (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:  OpenAI API key (optional).
        api_base: Custom API base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tools = [
        list_reserve_components_tool,
        get_reserve_component_tool,
        list_quarterly_net_losses_tool,
        sum_numbers_tool,
        add_tool,
        subtract_tool,
        divide_tool,
        multiply_tool,
        convert_millions_to_billions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # keep full reasoning trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility : serialise ChatMessage objects so they can be stored as JSON
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert smolagents ``ChatMessage`` objects into plain dicts.

    Args:
        messages: A list of chat-messages returned by the agent.

    Returns:
        A JSON-serialisable list of dictionaries.
    """
    out: List[Dict[str, str]] = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is not None and content is not None:
            out.append({"role": str(role), "content": str(content)})
        else:
            out.append({"message": str(m)})
    return out


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file with the agent's full reasoning trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist final answer
    Path(args.output).write_text(str(result.output).strip())

    # 4️⃣  Persist verbose reasoning
    verbose_payload: Dict[str, Any] = {"output": result.output}
    if hasattr(result, "messages") and result.messages is not None:  # type: ignore[attr-defined]
        verbose_payload["messages"] = _serialise_messages(result.messages)  # type: ignore[attr-defined]

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
