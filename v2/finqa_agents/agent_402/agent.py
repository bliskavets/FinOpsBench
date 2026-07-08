"""agent.py – runs an LLM-driven agent on top of the augmented synthetic
finance database.

The file fixes the issues observed in the previous version:
1.  All tool-wrapper functions now contain *fully documented* Google-style
    docstrings, so `smolagents` can build a JSON schema for the arguments.
2.  The spurious extra content (LIBOR / FX example) that referenced
    non-existent helpers has been removed – only the tools relevant to the
    current environment remain.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (provided in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' library is required but could not be imported. "
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented *financial* toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_ids,
    get_metric_name,
    get_years_available,
    get_metric_value,
    compute_ratio,
    search_metric_ids_by_keywords,
    get_metric_description,
    list_all_divisions,
    get_division_metric_value,
    list_glossary_terms,
    get_currency_rate,
)

###############################################################################
# 1️⃣  Wrap the low-level helpers in smolagents-compatible Tool objects       #
###############################################################################

@_make_tool
def list_all_metric_ids_tool() -> List[int]:
    """Return the *numeric* identifiers of **all** accounting metrics stored.

    Returns:
        List[int]: Every metric id present in the database, ordered by id.
    """
    return list_all_metric_ids()


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Map a metric identifier to its canonical *name*.

    Args:
        metric_id (int): The primary-key id of the metric in table `metrics`.

    Returns:
        str: The metric name (e.g., "changes_in_assets_liabilities_net").
    """
    return get_metric_name(metric_id)


@_make_tool
def get_years_available_tool(metric_id: int) -> List[int]:
    """List the fiscal years for which a metric value is stored.

    Args:
        metric_id (int): The primary-key id of the metric of interest.

    Returns:
        List[int]: Sorted list of years (e.g., [2016, 2015, 2014]).
    """
    return get_years_available(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the amount (in millions of USD) for a metric/year pair.

    Args:
        metric_id (int): Identifier of the accounting metric.
        year (int): Fiscal year (e.g., 2016).

    Returns:
        float: Value expressed in *millions* of USD.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute and round a ratio.

    Args:
        numerator (float): The numerator of the ratio.
        denominator (float): The denominator of the ratio (must be non-zero).
        decimals (int, optional): Number of decimal places to round to. Defaults to 2.

    Returns:
        float: Rounded ratio following financial convention.
    """
    return compute_ratio(numerator, denominator, decimals)


@_make_tool
def search_metric_ids_by_keywords_tool(keywords: List[str]) -> List[int]:
    """Find metric ids whose *names* contain **all** provided keywords.

    Args:
        keywords (List[str]): Case-insensitive substrings that must each appear in the metric name.

    Returns:
        List[int]: Metric ids matching the search criteria (may be empty).
    """
    return search_metric_ids_by_keywords(keywords)

###############################################################################
# Extra tools – exposed to increase search space but not essential to answer #
###############################################################################

@_make_tool
def get_metric_description_tool(metric_id: int) -> str:
    """Return the human-readable description of a metric.

    Args:
        metric_id (int): Metric identifier.

    Returns:
        str: Description stored in the database.
    """
    return get_metric_description(metric_id)


@_make_tool
def list_all_divisions_tool() -> List[str]:
    """List the business divisions contained in the database (noise)."""
    return list_all_divisions()


@_make_tool
def get_division_metric_value_tool(division_name: str, metric_name: str, year: int) -> float:
    """Retrieve a *division-level* metric value (mostly a decoy).

    Args:
        division_name (str): Exact name of the division (case-insensitive).
        metric_name (str): Canonical metric name (case-insensitive).
        year (int): Fiscal year.

    Returns:
        float: Amount in millions USD.
    """
    return get_division_metric_value(division_name, metric_name, year)


@_make_tool
def list_glossary_terms_tool() -> List[str]:
    """Return the glossary terms present in the database (irrelevant)."""
    return list_glossary_terms()


@_make_tool
def get_currency_rate_tool(year: int, currency_code: str) -> float:
    """Return the USD exchange rate for a given currency and year (decoy).

    Args:
        year (int): Fiscal year.
        currency_code (str): ISO currency code (e.g., "EUR").

    Returns:
        float: USD per unit of the selected currency.
    """
    return get_currency_rate(year, currency_code)

###############################################################################
# 2️⃣  Helper to build the ToolCallingAgent                                   #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a `ToolCallingAgent` pre-wired with all wrappers.

    Args:
        model_name (str): OpenAI (or compatible) chat-model id.
        api_key (Optional[str]): API key; falls back to env var if None.
        api_base (Optional[str]): Alternate base URL for self-hosted endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    tool_objects = [
        list_all_metric_ids_tool,
        get_metric_name_tool,
        get_years_available_tool,
        get_metric_value_tool,
        compute_ratio_tool,
        search_metric_ids_by_keywords_tool,
        # extras (noise)
        get_metric_description_tool,
        list_all_divisions_tool,
        get_division_metric_value_tool,
        list_glossary_terms_tool,
        get_currency_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous bound
        verbosity_level=20,  # include reasoning in verbose artefact
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401 – script style
    """Launch the agent with the provided system prompt and save artefacts."""
    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The result object contains `.output` (final answer) and `.messages` (trace)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
