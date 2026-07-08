import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents` before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_buckets,
    get_operating_lease_amount,
    get_total_operating_lease_amount,
    get_capital_lease_amount,
    list_subsidiaries,
    get_claims_liability_range,
)

###############################################################################
# Wrapper functions decorated for smolagents                                 #
###############################################################################


@_make_tool
def list_payment_buckets_tool(reporting_year: int, short_term_only: bool = False) -> List[str]:
    """Return the payment-bucket labels for operating leases.

    Args:
        reporting_year: The fiscal year of the disclosure (e.g., ``2016``).
        short_term_only: When *True* the result is limited to buckets that are
            flagged in the database as short-term (≤ 12 months).

    Returns:
        A list of bucket labels such as ``["2017", "2018", "Later Years"]``.
    """
    return list_payment_buckets(reporting_year, short_term_only)


@_make_tool
def get_operating_lease_amount_tool(reporting_year: int, bucket_label: str) -> float:
    """Return the operating-lease amount in a given bucket.

    Args:
        reporting_year: The fiscal year whose disclosure we are querying.
        bucket_label: The bucket label returned by
            :pyfunc:`list_payment_buckets_tool`, e.g. ``"2017"`` or
            ``"Total"``.

    Returns:
        The dollar amount (in *millions* of USD) of operating-lease
        obligations scheduled in that bucket.
    """
    return get_operating_lease_amount(reporting_year, bucket_label)


@_make_tool
def get_total_operating_lease_amount_tool(reporting_year: int) -> float:
    """Return the *total* future minimum operating-lease payments.

    Args:
        reporting_year: The fiscal year of the disclosure (e.g., ``2016``).

    Returns:
        The total future minimum operating-lease payments for that year, in
        millions of USD.
    """
    return get_total_operating_lease_amount(reporting_year)


# --- Supplementary / distraction tools -------------------------------------


@_make_tool
def get_capital_lease_amount_tool(reporting_year: int, bucket_label: str) -> float:
    """Return the capital-lease obligation for a specific bucket.

    Args:
        reporting_year: Fiscal year of the disclosure.
        bucket_label: Bucket label (e.g., ``"2020"``).

    Returns:
        Capital-lease amount in millions of USD.  (Not required to answer the
        main question – provided for completeness.)
    """
    return get_capital_lease_amount(reporting_year, bucket_label)


@_make_tool
def list_subsidiaries_tool() -> List[str]:
    """Return the company’s subsidiaries.

    This tool is included as noise – it is **not** needed for the optimal
    solution to the current question.

    Returns:
        A list of subsidiary names.
    """
    return list_subsidiaries()


@_make_tool
def get_claims_liability_range_tool(subsidiary_name: str) -> Tuple[float, float]:
    """Return the estimated liability range for a subsidiary.

    Args:
        subsidiary_name: Exact name of the subsidiary as returned by
            :pyfunc:`list_subsidiaries_tool`.

    Returns:
        A 2-tuple ``(low_estimate, high_estimate)`` expressed in millions of
        USD.
    """
    return get_claims_liability_range(subsidiary_name)


###############################################################################
#                           Agent construction helper                        #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a :class:`ToolCallingAgent` wired to all available tools."""

    tools = [
        list_payment_buckets_tool,
        get_operating_lease_amount_tool,
        get_total_operating_lease_amount_tool,
        get_capital_lease_amount_tool,  # distraction
        list_subsidiaries_tool,         # distraction
        get_claims_liability_range_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                               CLI driver                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (passed to OpenAI API)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL if using a proxy")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent --------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
