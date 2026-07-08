import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required for agent execution.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_metric_names_in_category,
    list_years_for_metric,
    get_metric_value_for_year,
    describe_metric,
    get_currency_for_metric,
    get_random_footnote,
)

# ---------------------------------------------------------------------------
#  Wrapper helpers – every function exposed to *smolagents* MUST have a fully
#  documented Google-style docstring.  If even a single argument is undocumented
#  smolagents will raise a DocstringParsingException.
# ---------------------------------------------------------------------------


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every metric *category* present in the database.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """

    return list_categories()


@_make_tool
def list_metric_names_in_category_tool(category_name: str) -> List[str]:
    """List all metric names that belong to a given *category*.

    Args:
        category_name (str): **Exact** name of the category as stored in the
            database (case-insensitive).

    Returns:
        List[str]: All metric names inside *category_name*, sorted
            alphabetically.  If the category does not exist an empty list is
            returned.
    """

    return list_metric_names_in_category(category_name)


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years for which *metric_name* has recorded data.

    Args:
        metric_name (str): The metric whose yearly values you want to inspect.

    Returns:
        List[int]: Ascending list of fiscal years that contain a value for the
            requested metric.  If the metric is not found an empty list is
            returned.
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_value_for_year_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value of *metric_name* for a specific *year*.

    Args:
        metric_name (str): Name of the metric (case-insensitive).
        year (int): Fiscal year of interest (e.g. ``2018``).

    Returns:
        float: The stored value.  If either the metric or the year is missing
            the function returns ``0.0`` so that a JSON-serialisable primitive
            is always produced.
    """

    value = get_metric_value_for_year(metric_name, year)
    # smolagents requires JSON-serialisable primitives – convert None → 0.0
    return 0.0 if value is None else value


# ---------------------------  Supplementary tools  ---------------------------


@_make_tool
def describe_metric_tool(metric_name: str) -> Optional[str]:
    """Return the free-text *description* attached to *metric_name*.

    Args:
        metric_name (str): Metric whose description you would like to read.

    Returns:
        Optional[str]: Description string if present; otherwise ``None``.
    """

    return describe_metric(metric_name)


@_make_tool
def get_currency_for_metric_tool(metric_name: str) -> Optional[str]:
    """Return the currency *symbol* associated with *metric_name*.

    Args:
        metric_name (str): Metric whose currency symbol is requested.

    Returns:
        Optional[str]: Currency symbol (e.g. ``"$"``) or ``None`` if absent.
    """

    return get_currency_for_metric(metric_name)


@_make_tool
def get_random_footnote_tool(metric_name: str) -> Optional[str]:
    """Retrieve a random *footnote* attached to *metric_name*.

    Args:
        metric_name (str): Metric for which a footnote should be retrieved.

    Returns:
        Optional[str]: One footnote string if any exist; otherwise ``None``.
    """

    return get_random_footnote(metric_name)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired with our tools.

    Args:
        model_name (str, optional): OpenAI-compatible chat model ID.
        api_key (Optional[str], optional): API key for the model provider.
        api_base (Optional[str], optional): Alternative API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_categories_tool,
        list_metric_names_in_category_tool,
        list_years_for_metric_tool,
        get_metric_value_for_year_tool,
        describe_metric_tool,
        get_currency_for_metric_tool,
        get_random_footnote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,        # generous limit to avoid infinite loops
        verbosity_level=20,  # include chain-of-thought & tool calls
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the ToolCallingAgent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the intrinsic-value QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI compatible API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var override possible)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs – ensure JSON-serialisable payload
    Path(args.output).write_text(final_answer, encoding="utf-8")

    serialisable_messages = [str(msg) for msg in run_result.messages]
    verbose_payload = {
        "final_answer": final_answer,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
