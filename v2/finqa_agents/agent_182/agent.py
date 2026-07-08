import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents (must be available in the eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Import the domain-specific raw Python functions that back each tool
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_in_scope_period_labels,
    find_period_label,
    get_nol_amount,
    calculate_percentage,
    list_supported_jurisdictions,
    get_total_nol_for_jurisdiction,
    get_tax_policy_changes,
    describe_jurisdiction,
)

###############################################################################
# Wrap every raw function with the @tool decorator so that an LLM can call it
###############################################################################


@_tool
def list_in_scope_period_labels_tool() -> List[str]:
    """Return the textual labels (e.g. "2009 to 2013") for every NOL
    expiration period that is flagged **in-scope** within the company’s
    20-year carry-forward window.

    Returns:
        A list of period-range labels sorted chronologically.
    """
    return list_in_scope_period_labels()


@_tool
def find_period_label_tool(start_year: int, end_year: int) -> str:
    """Return the period-range label that exactly spans *start_year* through
    *end_year*.

    Args:
        start_year: The first calendar year in the desired range (e.g., 2009).
        end_year:   The final calendar year in the desired range (e.g., 2013).

    Returns:
        The human-readable label for the matching period (e.g., "2009 to 2013").
    """
    return find_period_label(start_year, end_year)


@_tool
def get_nol_amount_tool(period_label: str, jurisdiction: str = "federal") -> int:
    """Fetch the net operating loss (NOL) amount for a *jurisdiction* within a
    specified period.

    Args:
        period_label: The textual label that identifies the period (e.g.,
            "2009 to 2013").
        jurisdiction: The tax jurisdiction to query. Defaults to "federal".

    Returns:
        The NOL amount **in thousands of U.S. dollars** for the requested
        period / jurisdiction combination.
    """
    return get_nol_amount(period_label, jurisdiction)


@_tool
def calculate_percentage_tool(part: int, whole: int, ndigits: int = 2) -> str:
    """Convert a ratio to a percentage-formatted string.

    Args:
        part:   Numerator of the ratio.
        whole:  Denominator of the ratio. Must be non-zero.
        ndigits: Number of decimal places to include in the formatted output.
            Defaults to 2.

    Returns:
        A string such as "12.34%" representing *(part / whole) × 100* rounded
        to *ndigits* decimal places.
    """
    return calculate_percentage(part, whole, ndigits)


# ------------------------------ Distractor tools -----------------------------


@_tool
def list_supported_jurisdictions_tool() -> List[str]:
    """List every tax jurisdiction code that appears in the synthetic dataset.

    Returns:
        A list of jurisdiction codes (e.g., ["federal", "state", ...]).
    """
    return list_supported_jurisdictions()


@_tool
def get_total_nol_for_jurisdiction_tool(jurisdiction: str, in_scope_only: bool = True) -> int:
    """Sum NOL amounts across periods for a given *jurisdiction*.

    Args:
        jurisdiction:  Jurisdiction code to aggregate over (e.g., "federal").
        in_scope_only: If *True*, restrict the aggregation to periods marked
            in-scope; otherwise sum across *all* periods. Default is *True*.

    Returns:
        Total NOL amount (in thousands of USD) for the requested jurisdiction.
    """
    return get_total_nol_for_jurisdiction(jurisdiction, in_scope_only)


@_tool
def get_tax_policy_changes_tool(jurisdiction: str, since: str = "2000-01-01") -> List[Dict[str, str]]:
    """Retrieve narratives of tax-policy changes for a jurisdiction.

    Args:
        jurisdiction: Jurisdiction code to query (e.g., "federal").
        since: ISO-8601 date string. Only changes on/after this date are
            returned. Defaults to "2000-01-01".

    Returns:
        A list of dictionaries, each containing keys ``eff_date`` and
        ``narrative``.
    """
    return get_tax_policy_changes(jurisdiction, since)


@_tool
def describe_jurisdiction_tool(jurisdiction: str) -> str:
    """Return a short human-readable description of a jurisdiction code.

    Args:
        jurisdiction: Jurisdiction code (e.g., "federal").

    Returns:
        Description string.
    """
    return describe_jurisdiction(jurisdiction)


###############################################################################
# Helper for constructing the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to all available tools.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:     API key for the model provider.
        api_base:    Optional custom base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for execution.
    """

    tools = [
        list_in_scope_period_labels_tool,
        find_period_label_tool,
        get_nol_amount_tool,
        calculate_percentage_tool,
        list_supported_jurisdictions_tool,
        get_total_nol_for_jurisdiction_tool,
        get_tax_policy_changes_tool,
        describe_jurisdiction_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,            # safeguard against infinite tool loops
        return_full_result=True, # we need the tool-call trace for debugging
    )


###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the NOL-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write detailed reasoning / tool calls (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the selected model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(final_answer)

    # Save verbose JSON with the entire conversation & tool-call trace – handy for debugging
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
