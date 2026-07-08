import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation infra provides package
    raise ImportError(
        "The 'smolagents' Python package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities,
    list_metric_types,
    find_metric_codes_by_keyword,
    get_years_with_metric,
    latest_common_year,
    get_metric_value,
    get_cumulative_total_return,
    get_dividend_yield,
    get_pe_ratio,
)

###############################################################################
#                                   Tools                                     #
###############################################################################
# Every function wrapped with @make_tool **must** use a Google-style docstring
# so that smolagents can automatically derive a JSON schema.                  #
###############################################################################


@make_tool
def list_entities_tool() -> List[str]:
    """Return an alphabetically sorted list of all entity names.

    Returns:
        List[str]: Every entity name stored in the synthetic finance database,
            sorted in ascending (A→Z) order.
    """
    return list_entities()


@make_tool
def list_metric_types_tool() -> Dict[str, str]:
    """Return a mapping of metric-type codes to their human-readable description.

    Returns:
        Dict[str, str]: Keys are metric codes (e.g. ``cumulative_total_return``)
            and values are their descriptions.
    """
    return list_metric_types()


@make_tool
def find_metric_codes_by_keyword_tool(keyword: str, case_sensitive: bool = False) -> List[str]:
    """Search metric descriptions for *keyword* and return matching codes.

    Args:
        keyword (str): Sub-string to look for inside each metric description.
        case_sensitive (bool, optional): If ``True`` perform a case-sensitive
            search; otherwise the search is case-insensitive. Defaults to
            ``False``.

    Returns:
        List[str]: Every metric code whose description contains *keyword*.
    """
    return find_metric_codes_by_keyword(keyword, case_sensitive=case_sensitive)


@make_tool
def get_years_with_metric_tool(entity: str, metric_code: str) -> List[int]:
    """List the calendar years for which *entity* reports *metric_code*.

    Args:
        entity (str): Company or index name (case-insensitive).
        metric_code (str): The metric-type code of interest.

    Returns:
        List[int]: Sorted list of years (e.g. ``[2010, 2011, 2012]``).
    """
    return get_years_with_metric(entity, metric_code)


@make_tool
def latest_common_year_tool(entity_a: str, entity_b: str, metric_code: str) -> int:
    """Return the most recent year **both** entities have data for *metric_code*.

    Args:
        entity_a (str): First entity name.
        entity_b (str): Second entity name.
        metric_code (str): Metric-type code (e.g. ``cumulative_total_return``).

    Returns:
        int: The latest common calendar year.
    """
    return latest_common_year(entity_a, entity_b, metric_code)


@make_tool
def get_metric_value_tool(entity: str, metric_code: str, year: int) -> float:
    """Fetch the value for a specific *(entity, metric_code, year)* triple.

    Args:
        entity (str): Company or index name.
        metric_code (str): Metric-type code.
        year (int): Calendar year being queried.

    Returns:
        float: Numeric value of the requested metric.
    """
    return get_metric_value(entity, metric_code, year)


@make_tool
def get_cumulative_total_return_tool(entity: str, year: int) -> float:
    """Shortcut wrapper for cumulative total return.

    Args:
        entity (str): Company or index name.
        year (int): Calendar year.

    Returns:
        float: Cumulative total return value expressed in dollars.
    """
    return get_cumulative_total_return(entity, year)


# ---------------- Convenience (mostly distractor) tools ----------------------


@make_tool
def get_dividend_yield_tool(entity: str, year: int) -> float:
    """Return the annual dividend yield (percentage).

    Provided mainly as a distractor; not required for the target question.

    Args:
        entity (str): Company or index name.
        year (int): Calendar year.

    Returns:
        float: Dividend yield in %.
    """
    return get_dividend_yield(entity, year)


@make_tool
def get_pe_ratio_tool(entity: str, year: int) -> float:
    """Return the price-to-earnings (P/E) ratio.

    Another distractor tool that is unnecessary for answering the question.

    Args:
        entity (str): Company or index name.
        year (int): Calendar year.

    Returns:
        float: P/E ratio.
    """
    return get_pe_ratio(entity, year)


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to the finance tools.

    Args:
        model_name (str, optional): Chat-model identifier recognised by the
            evaluation environment. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): OpenAI API key. Passed through to
            smolagents. Defaults to ``None``.
        api_base (Optional[str], optional): Alternate API base URL. Useful for
            Azure-style deployments. Defaults to ``None``.

    Returns:
        ToolCallingAgent: Configured agent ready to be run with a system prompt.
    """

    tool_objects = [
        list_entities_tool,
        list_metric_types_tool,
        find_metric_codes_by_keyword_tool,
        get_years_with_metric_tool,
        latest_common_year_tool,
        get_metric_value_tool,
        get_cumulative_total_return_tool,
        get_dividend_yield_tool,
        get_pe_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def _serialisable_verbose_payload(result: Any, final_answer: str) -> Dict[str, Any]:
    """Convert *result* from smolagents into a JSON-serialisable dict."""

    if hasattr(result, "to_json") and callable(getattr(result, "to_json")):
        try:
            return result.to_json()  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover – fallback path
            pass

    payload: Dict[str, Any] = {"output": final_answer}
    if hasattr(result, "messages"):
        payload["messages"] = [str(m) for m in result.messages]  # type: ignore[attr-defined]
    if hasattr(result, "intermediate_steps"):
        payload["intermediate_steps"] = result.intermediate_steps  # type: ignore[attr-defined]

    return payload


def main() -> None:  # noqa: D401
    """Run the LLM agent with a provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Extract final answer ---------------------------------------------------
    final_answer: str = str(getattr(result, "output", str(result))).strip()

    # Build verbose payload --------------------------------------------------
    verbose_payload = _serialisable_verbose_payload(result, final_answer)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
