import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                           
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _wrap
except ImportError as e:  # pragma: no cover – provided in the eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running agent.py."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_audits,
    get_audit_metadata,
    list_fin48_adjustments,
    calculate_total_fin48_release,
    list_interest_accruals,
    total_accrued_interest_for_audit,
    get_net_interest_penalty_for_year,
    get_tax_credit_carryforward,
)

###############################################################################
#                       Tool-wrapper definitions                              #
###############################################################################
# NOTE: smolagents inspects the docstring of every wrapped function and       #
#       expects *every* parameter to be documented.  Omitting a param         #
#       description raises DocstringParsingException.                         #
###############################################################################


@_wrap
def list_audits_tool(jurisdiction: Optional[str] = None, settled_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieve basic information for tax audits.

    Args:
        jurisdiction (Optional[str]): Only include audits for this jurisdiction
            (e.g., "US Federal", "State").  When *None* (default) no filtering
            by jurisdiction is applied.
        settled_only (bool): When *True* return only audits that already have a
            recorded *settled fiscal year*.  Defaults to *False* so that open
            audits are included as well.

    Returns:
        List[Dict[str, Any]]: A list where each element is a dictionary with
        keys ``audit_id, tax_year_start, tax_year_end, jurisdiction,``
        ``description`` and ``settled_fy``.
    """
    return list_audits(jurisdiction=jurisdiction, settled_only=settled_only)


@_wrap
def get_audit_metadata_tool(audit_id: int) -> Optional[Dict[str, Any]]:
    """Return metadata for a single audit.

    Args:
        audit_id (int): Identifier of the audit as returned by
            :pyfunc:`list_audits_tool`.

    Returns:
        Optional[Dict[str, Any]]: Dictionary containing the audit's metadata
        (or *None* if *audit_id* does not exist).
    """
    return get_audit_metadata(audit_id)


@_wrap
def list_fin48_adjustments_tool(audit_id: int, adjustment_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return granular FIN-48 reserve movements for an audit.

    Args:
        audit_id (int): The audit whose FIN-48 adjustments you want to see.
        adjustment_type (Optional[str]): Filter rows by adjustment type, e.g.,
            "release" or "add".  If *None* (default) no filter is applied.

    Returns:
        List[Dict[str, Any]]: Each dictionary contains ``id``, ``adjustment_dt``,
        ``adjustment_type`` and ``amount_thousand``.
    """
    return list_fin48_adjustments(audit_id=audit_id, adjustment_type=adjustment_type)


@_wrap
def calculate_total_fin48_release_tool(audit_id: int) -> Optional[int]:
    """Sum all FIN-48 *release* movements tied to an audit.

    Args:
        audit_id (int): Identifier of the audit.

    Returns:
        Optional[int]: Total FIN-48 reserve released (thousand USD) or *None*
        if the audit has no release rows.
    """
    return calculate_total_fin48_release(audit_id)


@_wrap
def list_interest_accruals_tool(audit_id: int, interest_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return detailed interest-accrual rows for an audit.

    Args:
        audit_id (int): Audit identifier.
        interest_type (Optional[str]): Filter by interest type (e.g.,
            "accrued_interest_related").  If *None* return all interest rows.

    Returns:
        List[Dict[str, Any]]: Each dict has ``id``, ``accrual_dt``,
        ``interest_type`` and ``amount_thousand``.
    """
    return list_interest_accruals(audit_id=audit_id, interest_type=interest_type)


@_wrap
def total_accrued_interest_for_audit_tool(audit_id: int) -> Optional[int]:
    """Return the sum of accrued-interest rows for an audit.

    Args:
        audit_id (int): Identifier of the audit.

    Returns:
        Optional[int]: Total accrued interest (thousand USD) or *None* if no
        accrued-interest rows exist.
    """
    return total_accrued_interest_for_audit(audit_id)


@_wrap
def get_net_interest_penalty_for_year_tool(year: int) -> Optional[int]:
    """Return the company-wide net interest & penalty amount for a year.

    Args:
        year (int): Fiscal year (e.g., 2010).

    Returns:
        Optional[int]: Signed amount (thousand USD).  A negative value denotes
        a *benefit*.
    """
    return get_net_interest_penalty_for_year(year)


# A decoy tool – not needed for the optimal reasoning path -------------------
@_wrap
def get_tax_credit_carryforward_tool(credit_type: str) -> Optional[int]:
    """Return the amount of a specific tax-credit carry-forward.

    Args:
        credit_type (str): Credit type, e.g., "foreign_tax" or "amt".

    Returns:
        Optional[int]: Amount available (thousand USD) or *None* if the credit
        type does not exist.
    """
    return get_tax_credit_carryforward(credit_type)


# ---------------------------------------------------------------------------
# Helper – construct ToolCallingAgent wired with our wrapped tools
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent equipped with the finance-analysis tools.

    Args:
        model_name (str): Chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom base URL.

    Returns:
        ToolCallingAgent: A configured agent ready to run.
    """
    tool_objects: List[Tool] = [
        list_audits_tool,
        get_audit_metadata_tool,
        list_fin48_adjustments_tool,
        calculate_total_fin48_release_tool,
        list_interest_accruals_tool,
        total_accrued_interest_for_audit_tool,
        get_net_interest_penalty_for_year_tool,
        get_tax_credit_carryforward_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # concise stdout; full reasoning captured separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def _serialisable(obj: Any) -> Any:
    """Ensure *obj* can be JSON-serialised (fallback: convert to *str*)."""
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        return str(obj)


def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the LLM agent and persist its outputs (concise & verbose)."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="Path where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the full agent result (reasoning & tool calls)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results (final answer)
    Path(args.output).write_text(result.output.strip())

    # Prepare a JSON-serialisable object for verbose logging
    verbose_payload = {k: _serialisable(v) for k, v in vars(result).items()}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
