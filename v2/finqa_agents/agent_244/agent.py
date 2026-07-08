import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool  # type: ignore
except ImportError as err:  # pragma: no cover – provided in evaluation image
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helpers (our **augmented** toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # local imports – part of this synthetic env
    get_containerboard_mills_count,
    get_corrugated_plants_count,
    get_corrugated_sheet_plants_count,
    list_corrugated_subcategories,
    add_numbers,
    get_total_mills_count,
    get_warehouses_count,
)

###############################################################################
#              Wrap Python functions so that *smolagents* can call them      #
###############################################################################


@tool
def get_containerboard_mills_count_tool() -> int:  # noqa: D401
    """Return the number of containerboard mills owned by the company."""

    return get_containerboard_mills_count()


@tool
def get_corrugated_plants_count_tool() -> int:  # noqa: D401
    """Return the number of corrugated **plants** owned by the company."""

    return get_corrugated_plants_count()


@tool
def get_corrugated_sheet_plants_count_tool() -> int:  # noqa: D401
    """Return the number of corrugated **sheet-plants** owned by the company."""

    return get_corrugated_sheet_plants_count()


@tool
def list_corrugated_subcategories_tool() -> list:  # noqa: D401
    """List every sub-category recorded under the *corrugated* category."""

    return list_corrugated_subcategories()


@tool
def add_numbers_tool(a: int, b: int) -> int:  # noqa: D401
    """Add two integers and return their sum.

    Args:
        a: First integer operand.
        b: Second integer operand.

    Returns:
        The arithmetic sum *a + b*.
    """
    return add_numbers(a, b)


# ----------------------------- Distractor tools -----------------------------


@tool
def get_total_mills_count_tool() -> int:  # noqa: D401
    """Return the total number of **all** mill types (containerboard plus others).

    This figure is *not* required to answer the target question and is kept as
    a deliberate distraction.
    """

    return get_total_mills_count()


@tool
def get_warehouses_count_tool() -> int:  # noqa: D401
    """Return the number of corrugated warehouses (irrelevant to the task)."""

    return get_warehouses_count()


###############################################################################
#                           Build a *smolagents* agent                        #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to our tool wrappers."""

    tools = [
        get_containerboard_mills_count_tool,
        get_corrugated_plants_count_tool,
        get_corrugated_sheet_plants_count_tool,
        list_corrugated_subcategories_tool,
        add_numbers_tool,
        # --- Distractors ----------------------------------------------------
        get_total_mills_count_tool,
        get_warehouses_count_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#                 Helper – JSON serialisation of message objects             #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert agent messages to JSON-serialisable structures."""

    serialised: List[Any] = []
    for msg in messages:
        if hasattr(msg, "model_dump") and callable(getattr(msg, "model_dump")):
            serialised.append(msg.model_dump())
        elif hasattr(msg, "dict") and callable(getattr(msg, "dict")):
            serialised.append(msg.dict())
        else:
            serialised.append(str(msg))
    return serialised


###############################################################################
#                               CLI entry-point                               #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-calling agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(result.output).strip())

    verbose_payload = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
