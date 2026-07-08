import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (the evaluation environment is expected to
# provide it).  We keep the import wrapped in a try / except so that a helpful
# error message is raised if the package is missing.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually access the SQLite DB.  They
# live in *tools_augmented.py* and are imported here so that we can expose them
# to the LLM through the @tool wrapper provided by *smolagents*.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_sources,
    list_sources_by_category,
    get_dividends_for_year,
    filter_dividend_by_source,
    calculate_ratio,
    calculate_average,
    get_total_dividends_for_year,
)

###############################################################################
# 1️⃣  Wrap helpers with the @tool decorator so that smolagents can expose    #
#     them to the underlying LLM via the function-calling API.               #
###############################################################################


@_make_tool
def list_all_sources_tool() -> List[str]:
    """Return the *names* of every dividend source present in the database."""

    return list_all_sources()


@_make_tool
def list_sources_by_category_tool(category: str) -> List[str]:  # type: ignore[valid-type]
    """Return the sources whose *category* matches ``category``.

    Args:
        category: The textual label that groups sources (e.g. ``"related_party"``).

    Returns:
        A list of source names belonging to the requested category (sorted).
    """

    return list_sources_by_category(category)


@_make_tool
def get_dividends_for_year_tool(year: int) -> List[Dict[str, float]]:  # type: ignore[valid-type]
    """Return **all** dividend records that belong to *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2002``).

    Returns:
        A list where each element has the shape ``{"source": str, "amount": float}``,
        with *amount* expressed in millions of USD.
    """

    return get_dividends_for_year(year)


@_make_tool
def filter_dividend_by_source_tool(dividends_list: List[Dict[str, float]], source_name: str) -> float:  # noqa: E501, B950  # type: ignore[valid-type]
    """Extract the dividend amount for *source_name* from *dividends_list*.

    Args:
        dividends_list: The list obtained from ``get_dividends_for_year_tool``.
        source_name:    The source we want to isolate (case-insensitive).

    Returns:
        The dividend amount (in millions) associated with ``source_name``.
    """

    return filter_dividend_by_source(dividends_list, source_name)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 1) -> float:
    """Divide ``numerator`` by ``denominator`` and round the result.

    Args:
        numerator:   The dividend amount used as the numerator of the ratio.
        denominator: The dividend amount used as the denominator of the ratio.
        precision:   Number of decimal places to which the result is rounded
                      (default: ``1``).

    Returns:
        The computed ratio rounded to the specified precision.
    """

    return calculate_ratio(numerator, denominator, precision=precision)


@_make_tool
def calculate_average_tool(values: List[float], precision: int = 2) -> float:  # type: ignore[valid-type]
    """Return the arithmetic mean of ``values`` rounded to ``precision`` decimals.

    Args:
        values:     A list of numeric values.
        precision:  Number of decimal places for rounding (default: ``2``).

    Returns:
        The average of the supplied values rounded to ``precision`` decimals.
    """

    return calculate_average(values, precision=precision)


@_make_tool
def get_total_dividends_for_year_tool(year: int) -> float:
    """Return the *aggregate* dividends for ``year`` (all sources together).

    Args:
        year: Fiscal year (e.g. ``2002``).

    Returns:
        The sum of every dividend amount recorded for that year (in millions).
    """

    return get_total_dividends_for_year(year)


###############################################################################
# 2️⃣  Helper – build a ToolCallingAgent wired up with the tool-set           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return the *ToolCallingAgent* instance used at inference.

    Args:
        model_name: Name of the OpenAI chat model (default: ``gpt-3.5-turbo-0613``).
        api_key:    OpenAI API key (will fall back to environment variable if ``None``).
        api_base:   Alternate base URL for OpenAI compatible endpoints (optional).

    Returns:
        A fully-configured ``ToolCallingAgent`` ready to run.
    """

    tool_objects = [
        list_all_sources_tool,
        list_sources_by_category_tool,
        get_dividends_for_year_tool,
        filter_dividend_by_source_tool,
        calculate_ratio_tool,
        calculate_average_tool,
        get_total_dividends_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # verbose logging facilitates debugging
        return_full_result=True,
    )


###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (if any)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Create & invoke agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer = str(agent_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            (msg.to_dict() if hasattr(msg, "to_dict") else str(msg)) for msg in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
