import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in our environment’s tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_legal_name,
    get_metric_id,
    get_financial_amount_thousand,
    convert_thousand_to_million,
    calculate_growth_rate,
    list_available_metrics,
    get_quarterly_stub_value,
)

###############################################################################
# 1️⃣  Thin wrappers that expose the database helpers to the LLM agent
###############################################################################

@_make_tool
def get_company_id_by_legal_name_tool(legal_name: str) -> Optional[int]:
    """Return the database *company_id* for the specified legal company name.

    Args:
        legal_name: The exact legal name of the company (e.g., "Entergy New Orleans, Inc.").

    Returns:
        The surrogate ``company_id`` if the company exists, otherwise ``None``.
    """
    return get_company_id_by_legal_name(legal_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Return the primary-key *metric_id* for a given financial metric label.

    Args:
        metric_name: Human-readable name of the metric (e.g., "net revenue").

    Returns:
        The associated ``metric_id`` or ``None`` when the metric is absent.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_financial_amount_thousand_tool(company_id: int, year: int, metric_id: int) -> Optional[float]:
    """Fetch a financial amount stored in *thousands* of USD.

    Args:
        company_id: Internal identifier obtained from ``get_company_id_by_legal_name_tool``.
        year: Calendar year of interest (e.g., 2016).
        metric_id: Identifier obtained from ``get_metric_id_tool``.

    Returns:
        The financial amount in *thousands* of USD, or ``None`` if not recorded.
    """
    return get_financial_amount_thousand(company_id, year, metric_id)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert a value expressed in *thousands* of USD to *millions* of USD.

    Args:
        amount_thousand: Monetary figure in thousands of dollars.

    Returns:
        Same amount expressed in millions of dollars.
    """
    return convert_thousand_to_million(amount_thousand)


@_make_tool
def calculate_growth_rate_tool(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Calculate the percentage growth rate between two values.

    Args:
        previous_value: The earlier period’s value.
        current_value: The later period’s value.
        precision: Number of decimal places to include in the formatted percent string (default: 1).

    Returns:
        Growth rate formatted like ``"7.9%"``.
    """
    return calculate_growth_rate(previous_value, current_value, precision)


# -------------------------- supplementary / red-herring tools --------------

@_make_tool
def list_available_metrics_tool() -> dict:
    """Return a mapping of every ``metric_id`` to its corresponding name.

    This helper is *not* required for the optimal plan but can assist an agent
    in discovering what metrics exist.

    Returns:
        A dictionary ``{metric_id: metric_name}``.
    """
    return list_available_metrics()


@_make_tool
def get_quarterly_stub_value_tool(company_id: int, fiscal_quarter: str) -> Optional[float]:
    """Return a miscellaneous quarterly value (purely a decoy).

    Args:
        company_id: Internal company identifier.
        fiscal_quarter: Quarter label formatted like ``"2020-Q3"``.

    Returns:
        Random noise value or ``None`` if not present.
    """
    return get_quarterly_stub_value(company_id, fiscal_quarter)

###############################################################################
# 2️⃣  Build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the *smolagents* ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the chat model to use (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (if required).
        api_base: Alternative base URL for the model API (optional).

    Returns:
        A ready-to-run ``ToolCallingAgent`` wired to the domain-specific tools.
    """

    tool_objects: List[Tool] = [
        get_company_id_by_legal_name_tool,
        get_metric_id_tool,
        get_financial_amount_thousand_tool,
        convert_thousand_to_million_tool,
        calculate_growth_rate_tool,
        list_available_metrics_tool,
        get_quarterly_stub_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout quiet for automated evaluation
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:
    """Parse CLI args, run the agent and store both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial-analysis task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Serialise verbose trace for debugging / grading
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()