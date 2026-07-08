import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# SmolAgents dependencies (the evaluation environment is expected to provide
# them – otherwise an ImportError will be raised clearly).
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *our* augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rent_years,
    list_rent_types_for_year,
    get_rent_amount_thousand,
    get_total_rent_for_year_thousand,
    get_lease_total_thousand,
    convert_thousand_to_million,
    # The following three are *decoy* helpers – still exposed so that the
    # LLM can choose (or ignore) them.
    get_finance_lease_total_thousand,
    get_capital_lease_total_thousand,
    get_average_component_rent_thousand,
)

###############################################################################
# Tool wrappers – every underlying function is wrapped with the @tool decorator
# so that an LLM powered by *smolagents* can discover and invoke it.
###############################################################################

@_make_tool
def list_rent_years_tool() -> List[int]:
    """Return every fiscal year that has any rent expense entries recorded."""

    return list_rent_years()


@_make_tool
def list_rent_types_for_year_tool(year: int) -> List[str]:
    """List the different rent component categories for a given fiscal year.

    Args:
        year: Fiscal year end (e.g. ``2008``).

    Returns:
        A list of rent component names recorded for *year* (for example,
        ``["headquarters", "warehouse"]``).
    """

    return list_rent_types_for_year(year)


@_make_tool
def get_rent_amount_thousand_tool(year: int, rent_type: str) -> float:
    """Return a single rent component amount expressed in **thousands** of USD.

    Args:
        year: Fiscal year (e.g. ``2007``).
        rent_type: Component name returned by
            :pyfunc:`list_rent_types_for_year_tool` (e.g. ``"warehouse"``).

    Returns:
        Monetary amount in **thousands** of US dollars for the specified
        component and year.
    """

    return get_rent_amount_thousand(year, rent_type)


@_make_tool
def get_total_rent_for_year_thousand_tool(year: int) -> float:
    """Return the **total** rent for the supplied fiscal year in thousands.

    Args:
        year: Fiscal year (e.g. ``2006``).

    Returns:
        Sum of *all* rent components for *year* (units: thousands of USD).
    """

    return get_total_rent_for_year_thousand(year)


@_make_tool
def get_lease_total_thousand_tool(category: str = "operating") -> float:
    """Return the future-minimum lease payments for a given *category*.

    Args:
        category: Lease category name (defaults to ``"operating"``).  Other
            possibilities are ``"finance"`` and ``"capital"`` but these are
            typically irrelevant for the target question.

    Returns:
        Monetary amount in thousands of USD representing the future-minimum
        lease payments for *category*.
    """

    return get_lease_total_thousand(category)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert a value in thousands of USD → millions of USD.

    Args:
        amount_thousand: Monetary amount expressed in thousands of dollars.

    Returns:
        The same value expressed in *millions* of dollars.
    """

    return convert_thousand_to_million(amount_thousand)


# ---------------------------------------------------------------------------
# -------------------------  Decoy / noise tools  ---------------------------
# ---------------------------------------------------------------------------

@_make_tool
def get_finance_lease_total_thousand_tool() -> float:
    """Future-minimum lease payments for **finance** leases (decoy)."""

    return get_finance_lease_total_thousand()


@_make_tool
def get_capital_lease_total_thousand_tool() -> float:
    """Future-minimum lease payments for **capital** leases (decoy)."""

    return get_capital_lease_total_thousand()


@_make_tool
def get_average_component_rent_thousand_tool(year: int) -> float:
    """Average rent component size for *year* (provided as a distraction).

    Args:
        year: Fiscal year to inspect.

    Returns:
        Average value (in thousands) of each rent component in *year*.
    """

    return get_average_component_rent_thousand(year)

###############################################################################
# Agent construction helper
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent pre-wired with
    all domain-specific tools.

    Args:
        model_name: OpenAI chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:   OpenAI API key (if required in the execution environment).
        api_base:  Alternative base URL for the OpenAI API (optional).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        # Primary tools
        list_rent_years_tool,
        list_rent_types_for_year_tool,
        get_rent_amount_thousand_tool,
        get_total_rent_for_year_thousand_tool,
        get_lease_total_thousand_tool,
        convert_thousand_to_million_tool,
        # Decoys
        get_finance_lease_total_thousand_tool,
        get_capital_lease_total_thousand_tool,
        get_average_component_rent_thousand_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,  # Reasonably verbose so the evaluation harness can inspect steps
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional in some envs)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_content = {
        "final_output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_content, indent=2))


if __name__ == "__main__":
    main()
