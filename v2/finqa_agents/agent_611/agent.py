import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment).
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected during evaluation
    raise ImportError(
        "The 'smolagents' package is required to run the agent but is not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_snapshot_years,
    get_snapshot_id,
    list_period_labels,
    get_period_payment,
    calculate_percentage,
    compute_average_payment_excl_total,  # decoy helper
)

###############################################################################
#                               ──  Tools  ──                                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies stored in the synthetic lease DB.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """
    return list_companies()


@_make_tool
def list_snapshot_years_tool(company_name: str) -> List[int]:
    """List disclosure (*as-of*) years that exist for a company.

    Args:
        company_name (str): Exact legal name of the company.

    Returns:
        List[int]: Sorted list of fiscal years for which a lease snapshot is available.
    """
    return list_snapshot_years(company_name)


@_make_tool
def get_snapshot_id_tool(company_name: str, as_of_year: int) -> int:
    """Retrieve the internal identifier for a lease snapshot.

    Args:
        company_name (str): Exact legal name of the company.
        as_of_year (int): Fiscal year that the snapshot represents (e.g. 2016).

    Returns:
        int: Unique *snapshot_id* that can be used in further calls.
    """
    return get_snapshot_id(company_name, as_of_year)


@_make_tool
def list_period_labels_tool(snapshot_id: int, exclude_total: bool = False) -> List[str]:
    """Enumerate the period labels contained inside a lease snapshot.

    Args:
        snapshot_id (int): Identifier obtained via :pyfunc:`get_snapshot_id_tool`.
        exclude_total (bool, optional): When *True*, omit the aggregate "total" row.
            Defaults to *False*.

    Returns:
        List[str]: Period labels in disclosure order (e.g. ["2017", "2018", ...]).
    """
    return list_period_labels(snapshot_id, exclude_total)


@_make_tool
def get_period_payment_tool(snapshot_id: int, period_label: str) -> float:
    """Return the disclosed payment amount for a given period.

    Args:
        snapshot_id (int): Lease snapshot identifier.
        period_label (str): Period label of interest (e.g. "2018").

    Returns:
        float: Payment amount in *millions* of USD.
    """
    return get_period_payment(snapshot_id, period_label)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Convert two numeric values into a percentage string.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator of the fraction.
        round_to (int, optional): Decimal places to round the result to. Defaults to 0.

    Returns:
        str: Percentage formatted as a string, e.g. "15%".
    """
    return calculate_percentage(numerator, denominator, round_to)


# ---------------------------------------------------------------------------
# Distraction helper – not required for the optimal reasoning path.
# ---------------------------------------------------------------------------


@_make_tool
def compute_average_payment_excl_total_tool(snapshot_id: int) -> float:
    """Compute the *average* period payment within a snapshot (excluding total).

    Args:
        snapshot_id (int): Lease snapshot identifier.

    Returns:
        float: Arithmetic mean of the payments, in millions USD.
    """
    return compute_average_payment_excl_total(snapshot_id)


###############################################################################
#                       ──  Agent construction helper  ──                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Assemble and return a *ToolCallingAgent* wired to the toolset.

    Args:
        model_name (str, optional): Chat model ID. Defaults to *gpt-3.5-turbo-0613*.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Custom API base (for Azure/other endpoints).
        max_steps (int, optional): Safety cap on reasoning/tool-calling steps.

    Returns:
        ToolCallingAgent: Configured agent instance ready for :pyfunc:`run`.
    """

    tool_objects: List[Tool] = [
        list_companies_tool,
        list_snapshot_years_tool,
        get_snapshot_id_tool,
        list_period_labels_tool,
        get_period_payment_tool,
        calculate_percentage_tool,
        compute_average_payment_excl_total_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # capture full reasoning chain
        return_full_result=True,
    )


###############################################################################
#                              ──  Helpers  ──                                #
###############################################################################

def _serialise(obj: Any) -> Any:
    """Recursively convert *obj* into JSON-serialisable primitives.

    Non-serialisable objects are stringified via *str()* so that dumping to
    JSON never fails.
    """

    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj

    if isinstance(obj, list) or isinstance(obj, tuple):
        return [_serialise(el) for el in obj]

    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}

    # Fallback – stringify anything unknown (e.g. ChatMessage objects)
    return str(obj)


###############################################################################
#                                ──  CLI  ──                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the lease-obligation QA agent via a simple command-line interface."""

    parser = argparse.ArgumentParser(description="Run the lease-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that stores the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override (if any)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for the grading harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
