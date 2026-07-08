import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_types,
    get_lease_ids_by_type,
    get_lease_description,
    get_commitment_amount,
    get_commitment_amounts_for_years,
    compute_average,
    get_total_operating_commitment_by_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each function decorated with @_tool must have an exhaustive
# docstring describing **all** arguments.  The smolagents library relies on
# those docstrings to auto-generate a JSON schema for the function.
# ---------------------------------------------------------------------------


@_tool
def list_lease_types_tool() -> List[str]:
    """Return every lease-type name present in the synthetic database.

    Returns:
        List[str]: Sorted list of lease-type names (e.g. ``["operating_premises", ...]``).
    """

    return list_lease_types()


@_tool
def get_lease_ids_by_type_tool(lease_type_name: str) -> List[int]:
    """Return IDs of all leases belonging to a given lease type.

    Args:
        lease_type_name (str): Name of the lease type, for example ``"operating_premises"``.

    Returns:
        List[int]: Ordered list of lease IDs.
    """

    return get_lease_ids_by_type(lease_type_name)


@_tool
def get_lease_description_tool(lease_id: int) -> str:
    """Return the human-readable description for *lease_id*.

    Args:
        lease_id (int): Primary-key identifier of the lease.

    Returns:
        str: Textual description.
    """

    return get_lease_description(lease_id)


@_tool
def get_commitment_amount_tool(lease_id: int, fiscal_year: str) -> float:
    """Return the commitment amount (USD millions) for one lease & fiscal year.

    Args:
        lease_id (int): Identifier of the lease.
        fiscal_year (str): Fiscal year (e.g. ``"2014"`` or ``"thereafter"``).

    Returns:
        float: Commitment amount in millions of USD.
    """

    return get_commitment_amount(lease_id, fiscal_year)


@_tool
def get_commitment_amounts_for_years_tool(lease_id: int, years: List[str]) -> List[float]:
    """Return commitment amounts for multiple fiscal *years* for one lease.

    Args:
        lease_id (int): Lease identifier.
        years (List[str]): List of fiscal years.

    Returns:
        List[float]: Amounts (USD millions) in the same order as *years*.
    """

    return get_commitment_amounts_for_years(lease_id, years)


@_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute arithmetic mean of a list of numeric *numbers*.

    Args:
        numbers (List[float]): Sequence of numbers.

    Returns:
        float: Arithmetic mean.
    """

    return compute_average(numbers)


@_tool
def get_total_operating_commitment_by_year_tool(fiscal_year: str) -> float:
    """Return the aggregated operating-premises commitment across *all* operating leases for *fiscal_year*.

    Args:
        fiscal_year (str): Fiscal year (e.g. ``"2015"``).

    Returns:
        float: Total commitment (USD millions) for the year.
    """

    return get_total_operating_commitment_by_year(fiscal_year)


TOOLS = [
    list_lease_types_tool,
    get_lease_ids_by_type_tool,
    get_lease_description_tool,
    get_commitment_amount_tool,
    get_commitment_amounts_for_years_tool,
    compute_average_tool,
    get_total_operating_commitment_by_year_tool,  # distractor
]


# ---------------------------------------------------------------------------
# Helper – build configured ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our TOOLS list."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture detailed trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the leasing-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="File to store verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or via env var)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)  # -> RunResult (smolagents)

    # 3️⃣  Persist concise answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose trace (handle unknown attributes defensively)
    verbose_dict = {"output": run_result.output}
    # capture commonly present debugging fields if available
    for attr in ["messages", "steps", "raw_response", "tool_calls"]:
        if hasattr(run_result, attr):
            try:
                verbose_dict[attr] = getattr(run_result, attr)
            except Exception:
                pass

    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2, default=str))


if __name__ == "__main__":
    main()
