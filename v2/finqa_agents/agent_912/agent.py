import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    list_components,
    list_component_balances_for_period,
    get_component_balance,
    compute_percentage_change,
    compute_absolute_change,
)

###############################################################################
# Tool wrappers – expose the helpers to the LLM with doc-strings that comply  #
# with smolagents' docstring-to-JSON-schema parser (Args:/Returns: sections).  #
###############################################################################


@_tool
def list_period_labels_tool() -> List[str]:
    """Return all *period labels* that exist in the database.

    Returns:
        List[str]: Human-readable labels such as "balance at September 30 2011".
    """

    return list_period_labels()


@_tool
def list_components_tool() -> List[str]:
    """Return the component names used in the tax-benefit table.

    Returns:
        List[str]: For example ["Gross", "State portion", ...].
    """

    return list_components()


@_tool
def list_component_balances_for_period_tool(period_label: str) -> List[Dict[str, int]]:  # noqa: D401,E501
    """Return balances for every component in *period_label*.

    Args:
        period_label (str): Human-readable period label, e.g. "balance at September 30 2011".

    Returns:
        List[Dict[str, int]]: Each dict has keys ``component`` (str) and ``amount`` (int, thousands USD).
    """

    return list_component_balances_for_period(period_label)


@_tool
def get_component_balance_tool(period_label: str, component_name: str) -> int:
    """Return the amount for a specific (period, component) pair.

    Args:
        period_label (str): Period label (case-insensitive).
        component_name (str): Component name (case-insensitive).

    Returns:
        int: Balance in **thousands of USD**.
    """

    return get_component_balance(period_label, component_name)


@_tool
def compute_percentage_change_tool(old_amount: int, new_amount: int, rounding: str = "nearest") -> str:  # noqa: E501
    """Compute the percentage change between two amounts.

    Args:
        old_amount (int): Base amount (thousands USD).
        new_amount (int): New amount (thousands USD).
        rounding (str, optional): ``"nearest"`` (default), ``"floor"``, or ``"ceiling"``.

    Returns:
        str: Percentage change rendered like "63%".
    """

    return compute_percentage_change(old_amount, new_amount, rounding)


@_tool
def compute_absolute_change_tool(old_amount: int, new_amount: int) -> int:
    """Return *new_amount − old_amount*.

    Args:
        old_amount (int): Original amount (thousands USD).
        new_amount (int): New amount (thousands USD).

    Returns:
        int: Absolute change (thousands USD).
    """

    return compute_absolute_change(old_amount, new_amount)


###############################################################################
# Factory – create the ToolCallingAgent wired to our wrappers
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent with the full tool arsenal."""

    tool_objects = [
        list_period_labels_tool,
        list_components_tool,
        list_component_balances_for_period_tool,
        get_component_balance_tool,
        compute_percentage_change_tool,
        compute_absolute_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,      # optimal plan needs 5; allow some headroom
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – used by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise full reasoning trace in a JSON-friendly format
    trace = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()