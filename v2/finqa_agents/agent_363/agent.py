import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (expected to be available in the eval env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_oci_components_for_year as _list_oci_components_for_year,
    get_component_oci_value as _get_component_oci_value,
    compute_total_oci_for_year as _compute_total_oci_for_year,
    compute_difference as _compute_difference,
    compute_percentage_change as _compute_percentage_change,
    list_revenue_regions as _list_revenue_regions,  # distractor
    get_revenue_for_region as _get_revenue_for_region,  # distractor
)

# ---------------------------------------------------------------------------
# Tool wrappers (exposed to the LLM).  Each docstring **must** list Args / Returns
# so that smolagents can auto-generate the JSON schema.
# ---------------------------------------------------------------------------


@make_tool
def list_oci_components_for_year_tool(fiscal_year: int) -> List[str]:
    """Return the names of all accumulated-OCI components recorded for a year.

    Args:
        fiscal_year: Fiscal year for which to list components (e.g., 2005).

    Returns:
        A list of component names such as ``['foreign_currency_translation', 'financial_derivatives']``.
    """

    return _list_oci_components_for_year(fiscal_year)


@make_tool
def get_component_oci_value_tool(fiscal_year: int, component: str) -> float:
    """Retrieve the accumulated-OCI amount for a single component.

    Args:
        fiscal_year: Fiscal year for the desired data (e.g., 2006).
        component:   Name of the OCI component (e.g., ``'financial_derivatives'``).

    Returns:
        The component's accumulated OCI value expressed in millions of USD.
    """

    return _get_component_oci_value(fiscal_year, component)


@make_tool
def compute_total_oci_for_year_tool(fiscal_year: int) -> float:
    """Sum all OCI components for a fiscal year.

    Args:
        fiscal_year: Fiscal year whose total OCI should be calculated.

    Returns:
        The total accumulated OCI (in millions of USD) for the year.
    """

    return _compute_total_oci_for_year(fiscal_year)


@make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute an arithmetic difference (``new_value − old_value``).

    Args:
        new_value: The more recent numeric value.
        old_value: The earlier numeric value to subtract.

    Returns:
        The raw numeric difference.
    """

    return _compute_difference(new_value, old_value)


@make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Return the percentage change from *old_value* to *new_value*.

    Args:
        old_value: The baseline value.
        new_value: The comparative (more recent) value.

    Returns:
        Percentage change rounded to a whole number and suffixed with ``%`` (e.g., ``"71%"``).
    """

    return _compute_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Distractor tools (not needed for the optimal plan, but available).
# ---------------------------------------------------------------------------


@make_tool
def list_revenue_regions_tool() -> List[str]:
    """List distinct geographic revenue regions present in the database.

    Returns:
        A list of region codes such as ``['APAC', 'EU', 'LATAM', 'NA']``.
    """

    return _list_revenue_regions()


@make_tool
def get_revenue_for_region_tool(fiscal_year: int, region: str) -> float:
    """Fetch revenue for a specific (year, region) combination.

    Args:
        fiscal_year: Fiscal year of interest (e.g., 2007).
        region:      Two-to-five letter region code (e.g., ``'EU'``).

    Returns:
        Revenue figure in millions of USD.
    """

    return _get_revenue_for_region(fiscal_year, region)


# ---------------------------------------------------------------------------
# Helper – serialise messages for verbose output
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert ChatMessage objects to a JSON-serialisable list of dicts."""

    serialised: List[Dict[str, str]] = []
    for msg in messages:
        if hasattr(msg, "model_dump"):
            serialised.append(msg.model_dump())  # type: ignore[attr-defined]
        else:
            serialised.append({"role": getattr(msg, "role", "unknown"), "content": str(msg)})
    return serialised


# ---------------------------------------------------------------------------
# Factory to build the ToolCallingAgent wired with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent configured with our tools."""

    tools = [
        list_oci_components_for_year_tool,
        get_component_oci_value_tool,
        compute_total_oci_for_year_tool,
        compute_difference_tool,
        compute_percentage_change_tool,
        # distractors
        list_revenue_regions_tool,
        get_revenue_for_region_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,  # concise CLI output; full trace persisted separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent and persist its final answer plus reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the Ball-Corp OCI analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "final_answer": agent_result.output,
        "messages": _serialise_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
