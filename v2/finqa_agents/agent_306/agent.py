import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metric_names,
    resolve_canonical_metric_name,
    get_metric_value,
    list_available_years,
    get_metric_category,
    calculate_percentage_change,
    fetch_random_metric_example,
)

###############################################################################
# Wrap every function with @tool so that the LLM can call them.
# Each docstring MUST contain argument and return descriptions so that
# smolagents can derive a JSON schema.
###############################################################################


@_make_tool
def search_metric_names_tool(keyword: str) -> List[str]:
    """Search for metric identifiers containing a keyword.

    Args:
        keyword: Sub-string (case-insensitive) to look for in canonical names
            *or* aliases, e.g. "net earnings".

    Returns:
        A list of matching metric names and/or aliases.  The list is empty if
        nothing matches the supplied *keyword*.
    """

    return search_metric_names(keyword)


@_make_tool
def resolve_canonical_metric_name_tool(name_or_alias: str) -> str:
    """Resolve a name or alias to its canonical metric name.

    Args:
        name_or_alias: Either a canonical metric name *or* an alias previously
            returned by ``search_metric_names_tool``.

    Returns:
        The official canonical metric name corresponding to *name_or_alias*.
    """

    return resolve_canonical_metric_name(name_or_alias)


@_make_tool
def get_metric_value_tool(metric_name: str, fiscal_year: int) -> float:
    """Fetch the numeric value (in millions) for a metric and year.

    Args:
        metric_name: Canonical metric name as returned by
            ``resolve_canonical_metric_name_tool``.
        fiscal_year: Fiscal year of interest, e.g. 2018.

    Returns:
        The metric value expressed in millions of USD.
    """

    return get_metric_value(metric_name, fiscal_year)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """List fiscal years that have data for a given metric.

    Args:
        metric_name: Canonical metric name.

    Returns:
        A sorted list of fiscal years (integers) for which data exists.
    """

    return list_available_years(metric_name)


@_make_tool
def get_metric_category_tool(metric_name: str) -> str:
    """Return the category label assigned to a metric.

    Args:
        metric_name: Canonical metric name.

    Returns:
        A category string such as "profit", "revenue", or "unknown" if not
        categorised.
    """

    return get_metric_category(metric_name)


@_make_tool
def calculate_percentage_change_tool(previous_value: float, new_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        previous_value: The baseline value (denominator).
        new_value: The new value (numerator in the difference).

    Returns:
        The percentage change from *previous_value* to *new_value* expressed as
        a float.  For example, 12.5 represents a +12.5 % change.
    """

    return calculate_percentage_change(previous_value, new_value)


@_make_tool
def fetch_random_metric_example_tool() -> tuple:
    """Return a random (metric_name, value) pair.

    This tool is largely a decoy and is *not* required to solve the target
    question; it merely broadens the action space.

    Args:
        None

    Returns:
        A tuple ``(metric_name, value_millions)`` randomly selected from the
        database.
    """

    return fetch_random_metric_example()


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired to our tool wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure the ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key: Optional API key for the provider.
        api_base: Optional custom base URL for the provider.

    Returns:
        An instance of ``ToolCallingAgent`` with all domain tools registered.
    """

    tools = [
        search_metric_names_tool,
        resolve_canonical_metric_name_tool,
        get_metric_value_tool,
        list_available_years_tool,
        get_metric_category_tool,
        calculate_percentage_change_tool,
        fetch_random_metric_example_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent on the prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()