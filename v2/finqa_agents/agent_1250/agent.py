import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel      # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation environment supplies it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_categories,
    get_category_description,
    list_revenue_items_in_category,
    get_amount_of_revenue_item,
    get_item_percentage_in_category,
    convert_to_billions,
    get_aggregate_amount_in_category,
)

###############################################################################
# Wrap low-level helper functions into *Tool* objects so the agent can invoke
# them via the OpenAI /function-calling interface.  The wrapper docstrings must
# contain an "Args:" section for smolagents to auto-generate the JSON schema.
###############################################################################


@_make_tool
def list_financial_categories_tool() -> List[str]:
    """Return all financial category names recorded in the database."""
    return list_financial_categories()


@_make_tool
def get_category_description_tool(category_name: str) -> str:
    """Return the description text of a financial category.

    Args:
        category_name (str): Name of the desired financial category (e.g.,
            "Total Premiums & ASO Fees").

    Returns:
        str: Human-readable description of *category_name*.
    """
    return get_category_description(category_name)


@_make_tool
def list_revenue_items_in_category_tool(category_name: str) -> List[str]:
    """List every revenue item belonging to a category.

    Args:
        category_name (str): Financial category whose line items should be
            enumerated.

    Returns:
        List[str]: Sorted list of revenue-item descriptions.
    """
    return list_revenue_items_in_category(category_name)


@_make_tool
def get_amount_of_revenue_item_tool(description: str) -> Tuple[float, str]:
    """Retrieve the numeric amount and its unit for a revenue item.

    Args:
        description (str): Exact description of the revenue item as stored in
            the database (e.g., "Tricare Administrative Services Fees").

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is either
        "million" or "billion" (lower-case).
    """
    return get_amount_of_revenue_item(description)


@_make_tool
def get_item_percentage_in_category_tool(description: str, category_name: str) -> float:
    """Return what percentage a revenue item contributes to its category.

    Args:
        description (str): Description of the revenue item.
        category_name (str): Financial category under which the item is
            reported.

    Returns:
        float: Percentage figure (e.g., ``0.4`` for 0.4 %).
    """
    return get_item_percentage_in_category(description, category_name)


@_make_tool
def convert_to_billions_tool(amount: float, unit: str) -> float:
    """Convert an amount expressed in *unit* into billions of USD.

    Args:
        amount (float): Numeric amount to convert.
        unit (str): Measurement unit – either "million" or "billion"
            (case-insensitive).

    Returns:
        float: *amount* converted to billions.
    """
    return convert_to_billions(amount, unit)


@_make_tool
def get_aggregate_amount_in_category_tool(category_name: str) -> float:
    """Sum the raw amounts of every item in a category (in billions).

    Args:
        category_name (str): Name of the financial category to aggregate.

    Returns:
        float: Arithmetic sum (billions).  NOTE: This may *not* equal the
        officially disclosed total for the category.
    """
    return get_aggregate_amount_in_category(category_name)


# ---------------------------------------------------------------------------
# Helper to serialise ChatMessage objects coming from smolagents so that
# json.dumps doesn’t choke on them.
# ---------------------------------------------------------------------------

def _serialise_messages(messages: Optional[List[Any]]) -> Optional[List[dict]]:
    """Convert a list of ChatMessage-like objects into JSON-serialisable dicts."""
    if messages is None:
        return None
    processed: List[dict] = []
    for msg in messages:
        # smolagents typically uses pydantic-based ChatMessage objects that have
        # ``role`` and ``content`` attributes.  For safety, fall back to ``str``.
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        if role is None or content is None:
            processed.append({"raw": str(msg)})
        else:
            processed.append({"role": role, "content": content})
    return processed


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the financial-analysis toolbox.

    Args:
        model_name (str): OpenAI-style chat model identifier.
        api_key (str, optional): API key for the LLM provider.
        api_base (str, optional): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """

    tool_objects: List[Tool] = [
        list_financial_categories_tool,
        get_category_description_tool,
        list_revenue_items_in_category_tool,
        get_amount_of_revenue_item_tool,
        get_item_percentage_in_category_tool,
        convert_to_billions_tool,
        get_aggregate_amount_in_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # generous but bounded
        verbosity_level=20,    # capture intermediate reasoning for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent on the given system prompt and save its output."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI format).")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env-var fallback also works).")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL (if any).")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    run_result: Any = agent.run(system_prompt)

    # Depending on smolagents version, `run()` may return a plain string or an
    # object with an `.output` attribute.  Handle both cases gracefully.
    if hasattr(run_result, "output"):
        final_answer: str = str(run_result.output)
        messages_serialisable = _serialise_messages(getattr(run_result, "messages", None))
        verbose_payload: dict = {
            "output": run_result.output,
            "messages": messages_serialisable,
        }
    else:
        final_answer = str(run_result)
        verbose_payload = {"output": final_answer}

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()