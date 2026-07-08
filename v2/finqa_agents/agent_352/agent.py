import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation runtime will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_numbers,
    convert_thousands_to_dollars,
    get_category_id,
    get_rental_amount_thousands,
    get_year_id,
    list_all_rental_categories,
    list_available_years,
    get_fixed_base_rent_thousands,
)

# ---------------------------------------------------------------------------
# Wrap **each** Python helper in a smolagents-compatible Tool – the decorator
# automatically builds the JSON schema OpenAI needs for function-calling.  The
# decorator *requires* properly-formatted Google-style / NumPy-style docstrings
# listing **Args** and **Returns**; otherwise the library raises an error.
# ---------------------------------------------------------------------------


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Return the internal *year_id* that corresponds to *calendar_year*.

    Args:
        calendar_year: A four-digit calendar year, e.g. **2011**.

    Returns:
        The surrogate **year_id** (an integer) that the database uses to
        represent the supplied calendar year.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal *category_id* for a rental-income category.

    Args:
        category_name: The name of the rental category (case-insensitive),
            e.g. "percentage_rent_on_sales".

    Returns:
        The integer **category_id** associated with the name.
    """
    return get_category_id(category_name)


@_make_tool
def get_rental_amount_thousands_tool(year_id: int, category_id: int) -> int:
    """Fetch the rental amount (thousands of dollars) for *(year, category)*.

    Args:
        year_id: The surrogate identifier for the fiscal year (see
            ``get_year_id_tool``).
        category_id: The identifier for the rental-income category (see
            ``get_category_id_tool``).

    Returns:
        Rental amount expressed in **thousands of US dollars**.
    """
    return get_rental_amount_thousands(year_id, category_id)


@_make_tool
def convert_thousands_to_dollars_tool(amount_thousands: int) -> int:
    """Convert an amount from *thousands of dollars* to whole dollars.

    Args:
        amount_thousands: An amount in thousands (e.g. 8_482).

    Returns:
        The same amount in whole dollars (e.g. 8_482_000).
    """
    return convert_thousands_to_dollars(amount_thousands)


@_make_tool
def add_numbers_tool(a: int, b: int) -> int:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First number.
        b: Second number.

    Returns:
        The sum ``a + b``.
    """
    return add_numbers(a, b)


# ---------------------------------------------------------------------------
# Supplementary / exploratory tools – not strictly required for the solution
# ---------------------------------------------------------------------------


@_make_tool
def list_all_rental_categories_tool() -> List[str]:
    """List every rental category name present in the database.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """
    return list_all_rental_categories()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years that exist in the *fiscal_years* table.

    Returns:
        A list of four-digit calendar years (integers) sorted ascending.
    """
    return list_available_years()


@_make_tool
def get_fixed_base_rent_thousands_tool(year: int) -> int:
    """Distraction helper: fetch the fixed base rent amount for *year*.

    Args:
        year: Calendar year.

    Returns:
        Fixed-base rent in **thousands of dollars** for the supplied year.
    """
    return get_fixed_base_rent_thousands(year)


# ---------------------------------------------------------------------------
# Construct the ToolCallingAgent with all registered tools
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Chat-model name understood by the backend provider.
        api_key:    API key for the model provider (OpenAI-compatible).
        api_base:   Optional base URL override for OpenAI-compatible endpoints.

    Returns:
        A ready-to-use ``ToolCallingAgent`` wired to our domain tools.
    """

    tools = [
        get_year_id_tool,
        get_category_id_tool,
        get_rental_amount_thousands_tool,
        convert_thousands_to_dollars_tool,
        add_numbers_tool,
        list_all_rental_categories_tool,
        list_available_years_tool,
        get_fixed_base_rent_thousands_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,  # more than enough for a 2-hop task
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and save outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with tool calling and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning and tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the chat completion API.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (if non-standard).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialize the message objects (the underlying type exposes .dict())
    messages_serialized: List[Dict[str, Any]] = []
    for msg in run_result.messages:
        try:
            # Pydantic BaseModel – new versions use .model_dump()
            if hasattr(msg, "model_dump"):
                messages_serialized.append(msg.model_dump())
            else:
                messages_serialized.append(msg.dict())  # type: ignore[attr-defined]
        except Exception:
            messages_serialized.append({"content": str(msg)})

    verbose_payload: Dict[str, Any] = {"output": final_answer, "messages": messages_serialized}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
