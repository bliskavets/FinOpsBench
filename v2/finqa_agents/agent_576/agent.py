import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific functions we expose as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_period_labels,
    get_period_id,
    list_payment_components,
    get_component_id,
    get_amount,
    sum_all_components_for_period,  # ◀ distracting helper – still exposed
    get_random_archived_amount,     # ◀ distracting helper – still exposed
)

# ---------------------------------------------------------------------------
# smolagents imports (available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – evaluation environment will provide it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    )

###############################################################################
# Tool wrappers – docstrings MUST follow Google-style so smolagents can        #
#                auto-generate JSON schema without errors.                     #
###############################################################################

@_make_tool
def list_available_period_labels_tool() -> List[str]:
    """Return every period label contained in the database."""

    return list_available_period_labels()


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Translate a human-readable period label to its internal numeric ID.

    Args:
        label (str): Period label such as "2010" or "total".

    Returns:
        int: Numeric identifier representing the period inside the database.
    """

    return get_period_id(label)


@_make_tool
def list_payment_components_tool() -> List[str]:
    """List all commitment component names tracked in the system."""

    return list_payment_components()


@_make_tool
def get_component_id_tool(name: str) -> int:
    """Convert a component *name* into its internal numeric ID.

    Args:
        name (str): Component name (e.g., "operating_leases").

    Returns:
        int: Numeric identifier for the component.
    """

    return get_component_id(name)


@_make_tool
def get_amount_tool(period_id: int, component_id: int) -> int:
    """Retrieve the USD amount for a (period, component) pair.

    Args:
        period_id (int): Numeric period ID obtained via ``get_period_id_tool``.
        component_id (int): Numeric component ID obtained via ``get_component_id_tool``.

    Returns:
        int: Dollar amount (whole USD).
    """

    return get_amount(period_id, component_id)


# --------------------------- supplementary / decoy ---------------------------

@_make_tool
def sum_all_components_for_period_tool(label: str) -> int:
    """Return the arithmetic sum of *all* components for the given period.

    Args:
        label (str): Period label.

    Returns:
        int: Sum of every component amount for that period.
    """

    return sum_all_components_for_period(label)


@_make_tool
def get_random_archived_amount_tool() -> int:
    """Return an irrelevant archived amount (intentional distraction).

    Returns:
        int: Some archived dollar amount – not useful for the task at hand.
    """

    return get_random_archived_amount()


###############################################################################
# Helper to build the ToolCallingAgent                                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` wired to the tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_available_period_labels_tool,
        get_period_id_tool,
        list_payment_components_tool,
        get_component_id_tool,
        get_amount_tool,
        # 🪤 decoys – still available
        sum_all_components_for_period_tool,
        get_random_archived_amount_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if using an alternative endpoint)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract final answer and verbose trace
    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    verbose_payload = {
        "output": final_answer,
        "messages": str(result.messages) if hasattr(result, "messages") else "",
    }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
