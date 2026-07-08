import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided in the evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_debt_due_within_12_months,
    get_total_company_debt,
    calculate_percentage,
    list_available_maturity_labels,
    get_consolidated_usd_debt_for_label,
    get_fx_rate_to_usd,
    list_all_tranche_ids,
    get_tranche_currency,
    get_debt_schedule_for_tranche,
)

###############################################################################
#  Tool wrappers – these are the functions the LLM can call                  #
###############################################################################

@_tool
def get_debt_due_within_12_months_tool() -> float:
    """Return the amount of debt (USD millions) maturing within the next 12 months."""
    return get_debt_due_within_12_months()


@_tool
def get_total_company_debt_tool() -> float:
    """Return the total outstanding debt of the company (USD millions)."""
    return get_total_company_debt()


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Return *part* as a percentage of *whole*.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to round the result to (default: 1).

    Returns:
        The computed percentage value rounded to ``decimals`` places.
    """
    return calculate_percentage(part, whole, decimals)


# ----------------------------- supplementary ------------------------------

@_tool
def list_available_maturity_labels_tool() -> List[str]:
    """List every maturity label stored in the database (exploratory helper)."""
    return list_available_maturity_labels()


@_tool
def get_consolidated_usd_debt_for_label_tool(label: str) -> float:
    """Return the USD-converted debt amount for the specified maturity label.

    Args:
        label: The maturity bucket label (e.g. "2006", "total").
    """
    return get_consolidated_usd_debt_for_label(label)


@_tool
def get_fx_rate_to_usd_tool(currency: str) -> float:
    """Fetch the FX rate (USD per 1 ``currency``) from the database.

    Args:
        currency: ISO-4217 currency code (e.g. "EUR").
    """
    return get_fx_rate_to_usd(currency)


@_tool
def list_all_tranche_ids_tool() -> List[int]:
    """Return a list of all tranche IDs present in the database (distractor)."""
    return list_all_tranche_ids()


@_tool
def get_tranche_currency_tool(tranche_id: int) -> str:
    """Return the functional currency for the given tranche.

    Args:
        tranche_id: Primary-key identifier of the debt tranche.
    """
    return get_tranche_currency(tranche_id)


@_tool
def get_debt_schedule_for_tranche_tool(tranche_id: int) -> List[Tuple[str, float]]:
    """Return the raw (local-currency) maturity schedule for a tranche.

    Args:
        tranche_id: Primary-key identifier of the debt tranche.
    """
    return get_debt_schedule_for_tranche(tranche_id)


# ---------------------------------------------------------------------------
# Build the smolagents ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our wrappers."""

    tool_objects = [
        get_debt_due_within_12_months_tool,
        get_total_company_debt_tool,
        calculate_percentage_tool,
        list_available_maturity_labels_tool,
        get_consolidated_usd_debt_for_label_tool,
        get_fx_rate_to_usd_tool,
        list_all_tranche_ids_tool,
        get_tranche_currency_tool,
        get_debt_schedule_for_tranche_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,  # low verbosity; can be increased for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": str(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
