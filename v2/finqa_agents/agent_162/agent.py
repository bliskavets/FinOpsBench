import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_risk_category_id,
    get_fiscal_year_id,
    get_var_value,
    list_risk_categories,
    list_available_metrics,
    get_all_var_metrics_for_category_year,
    get_exposure,
)

###############################################################################
# 🛠️  Wrap raw callables in smolagents Tool objects – ***docstrings MUST list
#     arguments*** so that smolagents can build an OpenAI-functions JSON schema.
###############################################################################


@_make_tool
def get_risk_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the primary-key identifier for a risk-category.

    Args:
        category_name: Human-readable risk-category name such as
            ``"interest rates"`` or ``"equity prices"`` (case-insensitive).

    Returns:
        Integer identifier from the ``risk_categories`` table that corresponds
        to *category_name*.
    """
    return get_risk_category_id(category_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Translate a calendar year into the internal fiscal-year id.

    Args:
        year: Four-digit calendar year (e.g., ``2016``).

    Returns:
        Integer id from the ``fiscal_years`` table that represents *year*.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_var_value_tool(category_id: int, year_id: int, metric_name: str) -> float:  # noqa: D401
    """Fetch a VaR (or other) metric value in millions of USD.

    Args:
        category_id: Primary-key id of the risk category (see
            :pyfunc:`get_risk_category_id_tool`).
        year_id: Primary-key id of the fiscal year (see
            :pyfunc:`get_fiscal_year_id_tool`).
        metric_name: Name of the metric to retrieve; for this task the correct
            value is ``"avg_daily_var"``.  Other metric names exist as decoys.

    Returns:
        The numeric metric value expressed in *millions* of US dollars.
    """
    return get_var_value(category_id, year_id, metric_name)


@_make_tool
def list_risk_categories_tool() -> List[str]:  # noqa: D401
    """List every distinct risk-category name present in the database.

    Returns:
        A list of strings with risk-category names (includes irrelevant ones).
    """
    return list_risk_categories()


@_make_tool
def list_available_metrics_tool() -> List[str]:  # noqa: D401
    """List every metric name stored in the database.

    Returns:
        A list of strings such as ``["avg_daily_var", "high_var", ...]``.
    """
    return list_available_metrics()


@_make_tool
def get_all_var_metrics_for_category_year_tool(category_name: str, year: int) -> Dict[str, float]:  # noqa: D401,E501
    """Return *all* metric values for a given category/year pair.

    Args:
        category_name: Human-readable risk-category name (case-insensitive).
        year: Calendar year (e.g., ``2016``).

    Returns:
        Dictionary mapping each metric name → numeric value in millions USD.
    """
    return get_all_var_metrics_for_category_year(category_name, year)


@_make_tool
def get_exposure_tool(category_id: int, year_id: int) -> float:  # noqa: D401
    """Return the average *exposure* value (decoy – not required).

    Args:
        category_id: Primary-key id of the risk category.
        year_id: Primary-key id of the fiscal year.

    Returns:
        Average exposure for the category/year combination (numeric, millions).
    """
    return get_exposure(category_id, year_id)

###############################################################################
# 🤖  Helper: build the agent wired up with our tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` instance with the finance tools attached.

    Args:
        model_name: LLM model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    Provider API key (``None`` if environment variable is set).
        api_base:   Optional custom API base URL.

    Returns:
        Configured :class:`smolagents.ToolCallingAgent` ready for inference.
    """

    tools = [
        get_risk_category_id_tool,
        get_fiscal_year_id_tool,
        get_var_value_tool,
        list_risk_categories_tool,
        list_available_metrics_tool,
        get_all_var_metrics_for_category_year_tool,
        get_exposure_tool,  # included as a deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,  # keep stdout minimal; reasoning saved separately
        return_full_result=True,
    )
    return agent

###############################################################################
# 🏃‍♂️  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and write its answer + reasoning to disk."""

    parser = argparse.ArgumentParser(description="Run the financial VaR QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="LLM provider API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent ---------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents returns CompletedChain

    answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(answer)

    verbose_payload: Dict[str, Any] = {
        "answer": answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()