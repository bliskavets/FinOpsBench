import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before executing this script."  # noqa: E501
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lease_period_labels_starting_after,
    lookup_period_id,
    get_lease_component_amount,
    get_total_component_amount,
    get_total_future_base_rent,
    get_base_rent_after_year,
    list_lending_commitments,
    get_tax_escalation_for_period,
)

###############################################################################
# Wrap *each* helper with a `@tool` decorator so the agent can invoke it.
# smolagents requires that the docstring list *every* argument under an
# "Args:" (Google-style) section so that it can build a JSON schema.
###############################################################################


@_make_tool
def get_lease_period_labels_starting_after_tool(year: int) -> List[str]:
    """Return the labels of every lease period whose *start year* is strictly
    greater than the supplied calendar year.

    Args:
        year: Calendar year used as the threshold. Only periods beginning **after**
              this year are returned.

    Returns:
        A list of period labels (e.g., ["2023 - thereafter"]).
    """
    return get_lease_period_labels_starting_after(year)


@_make_tool
def lookup_period_id_tool(period_label: str) -> int:
    """Translate a human-readable period label into its internal numeric ID.

    Args:
        period_label: The textual label that identifies the period (e.g., "2020").

    Returns:
        The integer *period_id* primary key associated with the label.
    """
    return lookup_period_id(period_label)


@_make_tool
def get_lease_component_amount_tool(period_id: int, component_type: str = "base_rent") -> float:
    """Return the dollar amount (in millions) for a specific lease-payment component.

    Args:
        period_id: The internal numeric identifier of the lease period (obtained
                   via ``lookup_period_id_tool``).
        component_type: The component category to fetch. Defaults to ``"base_rent"``.

    Returns:
        The amount in millions of USD for the requested component and period.
    """
    return get_lease_component_amount(period_id, component_type)


@_make_tool
def get_total_component_amount_tool(component_type: str = "base_rent") -> float:
    """Aggregate a component across *all* periods and return the total amount.

    Args:
        component_type: The component category to sum (e.g., ``"base_rent"``).

    Returns:
        The summed amount in millions of USD.
    """
    return get_total_component_amount(component_type)


@_make_tool
def get_total_future_base_rent_tool() -> float:
    """Return the grand-total future minimum rental payments (base rent only).

    Returns:
        Total future base-rent obligations expressed in millions of USD.
    """
    return get_total_future_base_rent()


@_make_tool
def get_base_rent_after_year_tool(year: int) -> float:
    """Sum the base-rent dollars (in millions) for all periods starting after *year*.

    Args:
        year: Calendar year threshold. Only periods beginning **after** this
              year are included in the sum.

    Returns:
        The total base-rent amount in millions of USD for the qualifying periods.
    """
    return get_base_rent_after_year(year)


# ---------------------------------------------------------------------------
# Distractor / noise tools (not needed for the optimal solution path)
# ---------------------------------------------------------------------------


@_make_tool
def list_lending_commitments_tool() -> List[Tuple]:
    """Return raw rows from the *lending_commitments* table (irrelevant to task).

    Returns:
        A list of tuples representing each row in the table.
    """
    return list_lending_commitments()


@_make_tool
def get_tax_escalation_for_period_tool(period_label: str) -> Optional[float]:
    """Retrieve the tax-escalation amount (in millions) for a given period.

    Args:
        period_label: Human-readable lease-period label (e.g., "2020").

    Returns:
        The escalation amount in millions, or ``None`` if not present.
    """
    return get_tax_escalation_for_period(period_label)


###############################################################################
# Helper: build the ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` wired to the
    financial-domain toolset.

    Args:
        model_name: The underlying LLM name/id to use.
        api_key:    API key for the LLM provider (e.g., OpenAI).
        api_base:   Optional alternative base URL (Azure, local gateway, etc.).

    Returns:
        A fully-configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        get_lease_period_labels_starting_after_tool,
        lookup_period_id_tool,
        get_lease_component_amount_tool,
        get_total_component_amount_tool,
        get_total_future_base_rent_tool,
        get_base_rent_after_year_tool,
        # Distractor tools
        list_lending_commitments_tool,
        get_tax_escalation_for_period_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # capture reasoning steps
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the lease-payments QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Optional override for the API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to strings for JSON serialisation
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()