import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.models import OpenAIModel  # type: ignore

try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – smolagents must be present in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (  # type: ignore
    list_available_categories,
    list_period_labels,
    get_category_id,
    get_period_id,
    get_payment_amount,
    get_sum_all_categories_for_period,
    calculate_decrease_amount,
    calculate_percentage_of_value,
    convert_millions_to_thousands,
)

###############################################################################
#  smolagents – wrap plain python functions as Tool objects                   #
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return every lease-payment category stored in the database."""

    return list_available_categories()


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels present in the database (e.g., ``"2008"``)."""

    return list_period_labels()


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Look up the *internal* database ID for a given lease-payment **category**.

    Args:
        category_name: Human-readable category name such as ``"Operating"`` or
            ``"Finance"``.

    Returns:
        The integer surrogate ID if the category exists, otherwise ``None``.
    """

    return get_category_id(category_name)


@_make_tool
def get_period_id_tool(period_label: str) -> Optional[int]:
    """Look up the *internal* database ID for a **period label**.

    Args:
        period_label: Label identifying the period, e.g. ``"2009"`` or
            ``"later years"``.

    Returns:
        Integer surrogate ID for the period or ``None`` when absent.
    """

    return get_period_id(period_label)


@_make_tool
def get_payment_amount_tool(period_id: int, category_id: int) -> Optional[float]:
    """Fetch the lease-payment amount (USD *millions*) for a (period, category).

    Args:
        period_id: Surrogate ID obtained via :pyfunc:`get_period_id_tool`.
        category_id: Surrogate ID obtained via :pyfunc:`get_category_id_tool`.

    Returns:
        Monetary figure in *millions* of dollars, or ``None`` if not found.
    """

    return get_payment_amount(period_id, category_id)


@_make_tool
def get_sum_all_categories_for_period_tool(period_id: int) -> Optional[float]:
    """Return the *aggregate* payments across **all** categories for a period.

    Args:
        period_id: Surrogate period ID (see :pyfunc:`get_period_id_tool`).

    Returns:
        Sum of payments (USD millions) or ``None`` when the period is missing.
    """

    return get_sum_all_categories_for_period(period_id)


@_make_tool
def calculate_decrease_amount_tool(initial_amount: float, subsequent_amount: float) -> float:
    """Compute the *absolute* decrease between two monetary amounts.

    Args:
        initial_amount: The starting figure.
        subsequent_amount: The later figure.

    Returns:
        ``initial_amount - subsequent_amount`` (can be negative if an increase).
    """

    return calculate_decrease_amount(initial_amount, subsequent_amount)


@_make_tool
def calculate_percentage_of_value_tool(part: float, whole: float) -> float:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        ``(part / whole) * 100``
    """

    return calculate_percentage_of_value(part, whole)


@_make_tool
def convert_millions_to_thousands_tool(amount_millions: float) -> float:
    """Convert a monetary value from *millions* to *thousands* of USD.

    Args:
        amount_millions: Amount expressed in millions of dollars.

    Returns:
        Same amount expressed in **thousands** of dollars.
    """

    return convert_millions_to_thousands(amount_millions)


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent                                     
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` equipped with our tools."""

    tool_objects: List[Tool] = [
        list_available_categories_tool,
        list_period_labels_tool,
        get_category_id_tool,
        get_period_id_tool,
        get_payment_amount_tool,
        get_sum_all_categories_for_period_tool,
        calculate_decrease_amount_tool,
        calculate_percentage_of_value_tool,
        convert_millions_to_thousands_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit intermediate messages for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility – make ChatMessage objects JSON-serialisable                       
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:  # noqa: ANN401 – generic Any ok here
    """Convert smolagents ChatMessage / OpenAI objects into plain dicts."""

    out: List[Dict[str, str]] = []
    for msg in messages:
        if isinstance(msg, dict):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
        else:  # assume an object with .role / .content
            role = getattr(msg, "role", "unknown")
            content = getattr(msg, "content", str(msg))
        out.append({"role": str(role), "content": str(content)})
    return out


# ---------------------------------------------------------------------------
# CLI entry-point                                                            
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover  – executed by evaluation harness
    """Launch the LLM agent and save both concise and verbose outputs."""

    parser = argparse.ArgumentParser(description="Invoke the finance tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_messages(agent_result.messages),
    }

    with open(args.output_verbose, "w", encoding="utf-8") as fp:
        json.dump(verbose_payload, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
