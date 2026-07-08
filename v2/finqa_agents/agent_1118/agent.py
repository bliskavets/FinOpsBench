import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (guaranteed available inside evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed in this "
        "environment.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation layer created in earlier build steps
# ---------------------------------------------------------------------------
import tools_augmented as t  # local module in same folder

# =============================================================================
# Tool wrappers exposed to the LLM
# =============================================================================
# Each wrapper delegates to the corresponding function in *tools_augmented.py*.
# All docstrings rigorously document *every* argument so that smolagents can
# auto-generate a JSON schema for the function signature.
# =============================================================================


@_tool
def get_year_id(year_label: str) -> int:
    """Return the surrogate key associated with a fiscal-year label.

    Args:
        year_label: Human-readable fiscal-year label exactly as it appears in
            the disclosure schedule – for example "2016", "2017", or
            "later years".

    Returns:
        Integer surrogate key that uniquely identifies the requested fiscal
        year inside the database.
    """

    return t.get_year_id(year_label)


@_tool
def get_lease_type_id(lease_type_name: str) -> int:
    """Return the surrogate key for a given lease-type name.

    Args:
        lease_type_name: Lease category name – typically "operating" or
            "capital", although other values may exist in the database.

    Returns:
        Integer surrogate key that uniquely identifies the lease type.
    """

    return t.get_lease_type_id(lease_type_name)


@_tool
def get_scheduled_payment_millions(year_label: str, lease_type_name: str) -> float:
    """Fetch the scheduled minimum lease payment (in millions).

    Args:
        year_label: Fiscal year for which the payment is scheduled (e.g.
            "2016").
        lease_type_name: Lease category of interest (e.g. "operating" or
            "capital").

    Returns:
        Scheduled minimum lease payment expressed in *millions* of U.S.
        dollars for the specified (year, lease-type) pair.
    """

    return t.get_scheduled_payment_millions(year_label, lease_type_name)


@_tool
def get_payment_summary_amount(lease_type_name: str, category: str) -> float:
    """Retrieve an aggregated payment amount (in millions).

    Args:
        lease_type_name: Lease category such as "operating" or "capital".
        category: Summary metric to fetch – for example
            "total_minimum_payments", "present_value", or
            "interest_component".

    Returns:
        Requested summary amount expressed in millions of U.S. dollars.
    """

    return t.get_payment_summary_amount(lease_type_name, category)


# ---------------------------------------------------------------------------
# Supplementary / distracting tools – VALID but not needed for the benchmark
# ---------------------------------------------------------------------------


@_tool
def get_present_value_of_minimum_payments(lease_type_name: str) -> float:
    """Return the present-value metric for a given lease type.

    Args:
        lease_type_name: Lease category name – e.g. "operating" or "capital".

    Returns:
        Present value of the minimum lease payments for the specified lease
        type, expressed in millions of U.S. dollars.  This metric is *not*
        required to answer the benchmark question; it exists only to increase
        the search space.
    """

    return t.get_present_value_of_minimum_payments(lease_type_name)


@_tool
def get_interest_component_of_minimum_payments(lease_type_name: str) -> float:
    """Return the interest component embedded in aggregate lease payments.

    Args:
        lease_type_name: Lease category ("operating", "capital", etc.).

    Returns:
        Portion of aggregate lease payments that is attributable to interest
        (millions of U.S. dollars).  Provided as a distraction.
    """

    return t.get_interest_component_of_minimum_payments(lease_type_name)


@_tool
def list_asset_classes_for_lease_type(lease_type_name: str) -> List[str]:
    """List the asset classes associated with a lease type.

    Args:
        lease_type_name: Lease category whose asset classes you wish to view.

    Returns:
        A list of asset-class names (e.g. "locomotive", "freight car") linked
        to the specified lease type.  This information is irrelevant to the
        benchmark calculation.
    """

    return t.list_asset_classes_for_lease_type(lease_type_name)


@_tool
def get_total_scheduled_payment_for_year(year_label: str, lease_types: List[str]) -> float:
    """Return combined scheduled payments for a year across several lease types.

    Args:
        year_label: Fiscal year whose scheduled payments you wish to sum.
        lease_types: List of lease-type names (e.g. ["operating", "capital"]).

    Returns:
        Sum of scheduled payments (in millions of U.S. dollars) for the given
        year across all specified lease types.
    """

    return t.get_total_scheduled_payment_for_year(year_label, lease_types)


# =============================================================================
# Helper – build the ToolCallingAgent
# =============================================================================


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Factory that wires up a smolagents.ToolCallingAgent instance."""

    # All tools (core + supplementary)
    toolset = [
        get_year_id,
        get_lease_type_id,
        get_scheduled_payment_millions,
        get_payment_summary_amount,
        get_present_value_of_minimum_payments,
        get_interest_component_of_minimum_payments,
        list_asset_classes_for_lease_type,
        get_total_scheduled_payment_for_year,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# =============================================================================
# JSON-serialisation helper for verbose trace
# =============================================================================


def _jsonable(obj: Any) -> Any:
    """Best-effort conversion of arbitrary objects into JSON-serialisable form."""

    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj

    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]

    # Fallback – string representation
    return str(obj)


# =============================================================================
# CLI entry-point
# =============================================================================


def main() -> None:  # noqa: D401 – simple script
    """Run the LLM-powered agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the lease-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and execute conversation
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist verbose reasoning / tool-call trace
    trace = {
        "final_answer": result.output,
        "messages": [_jsonable(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
