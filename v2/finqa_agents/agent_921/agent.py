import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually talk to the sqlite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    get_year_id,
    get_payment_amount,
    get_total_metric,
    list_lease_categories,
    list_year_labels,
    get_all_metrics_for_category,
    list_payments_for_category,
    get_debt_maturity,
)

# ---------------------------------------------------------------------------
# The following thin wrappers expose the helpers as *smolagents* tools.  The
# JSON-schema generator used by smolagents requires that every parameter in a
# function signature is explicitly documented in the docstring **Args** block.
# ---------------------------------------------------------------------------

@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a lease category name into its internal numeric ID.

    Args:
        category_name: Human-readable lease category such as ``"capital_lease"``.

    Returns:
        The surrogate primary-key value used internally by the database.
    """
    return get_category_id(category_name)


@_make_tool
def get_year_id_tool(year_label: str) -> int:
    """Return the internal numeric ID for a calendar year label.

    Args:
        year_label: Year or bucket label (e.g., ``"2016"`` or ``"thereafter"``).

    Returns:
        Surrogate key corresponding to *year_label*.
    """
    return get_year_id(year_label)


@_make_tool
def get_payment_amount_tool(category_id: int, year_id: int) -> int:
    """Fetch the future minimum lease payment for *(category_id, year_id)*.

    Args:
        category_id: ID obtained from :pyfunc:`get_category_id_tool`.
        year_id: ID obtained from :pyfunc:`get_year_id_tool`.

    Returns:
        Scheduled payment expressed in *thousands* of U.S. dollars.
    """
    return get_payment_amount(category_id, year_id)


@_make_tool
def get_total_metric_tool(category_id: int, metric_name: str) -> int:
    """Retrieve an aggregated metric for a lease category.

    Args:
        category_id: Lease category ID (see :pyfunc:`get_category_id_tool`).
        metric_name: Name of the metric, e.g. ``"total_minimum_lease_payments"``.

    Returns:
        Metric value in thousands of U.S. dollars.
    """
    return get_total_metric(category_id, metric_name)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – useful but not required for the answer
# ---------------------------------------------------------------------------

@_make_tool
def list_lease_categories_tool() -> List[str]:
    """List every lease category present in the database.

    Returns:
        Alphabetically-sorted category names.
    """
    return list_lease_categories()


@_make_tool
def list_year_labels_tool() -> List[str]:
    """Return all year / bucket labels stored in the calendar reference table.

    Returns:
        A list such as ``["2012", "2013", ..., "thereafter"]``.
    """
    return list_year_labels()


@_make_tool
def get_all_metrics_for_category_tool(category_name: str) -> List[Tuple[str, int]]:
    """Return every summary metric for *category_name*.

    Args:
        category_name: Human-readable lease category name.

    Returns:
        List of ``(metric_name, amount_thous)`` pairs.
    """
    return get_all_metrics_for_category(category_name)


@_make_tool
def list_payments_for_category_tool(category_name: str) -> Dict[str, int]:
    """Return a mapping of year labels to payments for *category_name*.

    Args:
        category_name: Lease category such as ``"capital_lease"``.

    Returns:
        Dict mapping year labels to payment amounts (thousands USD).
    """
    return list_payments_for_category(category_name)


@_make_tool
def get_debt_maturity_tool(year_label: str) -> int:
    """Return the amount of long-term *debt* maturing in *year_label* (decoy).

    Args:
        year_label: Fiscal year bucket (e.g., ``"2016"``).

    Returns:
        Debt maturity amount in thousands of U.S. dollars.
    """
    return get_debt_maturity(year_label)


TOOLS = [
    # Core tools
    get_category_id_tool,
    get_year_id_tool,
    get_payment_amount_tool,
    get_total_metric_tool,
    # Supplementary / noise
    list_lease_categories_tool,
    list_year_labels_tool,
    get_all_metrics_for_category_tool,
    list_payments_for_category_tool,
    get_debt_maturity_tool,
]

# ---------------------------------------------------------------------------
# Helper to create the ToolCallingAgent wired up to our toolset
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* with the finance tools.

    Args:
        model_name: Chat model identifier understood by *smolagents*.
        api_key: Provider API key (falls back to env var if *None*).
        api_base: Optional alternate base URL.

    Returns:
        Configured :class:`ToolCallingAgent` ready to run prompts.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI – follows the spec in the environment description
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the supplied system prompt and save both outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist concise and verbose outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
        "tool_calls": getattr(run_result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()