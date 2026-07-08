import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic database exists so that all tools work
# ---------------------------------------------------------------------------
try:
    from synthetic_db_generator_augmented import main as _build_augmented_db
except ImportError as exc:  # pragma: no cover – evaluation infra guarantees presence
    raise ImportError(
        "synthetic_db_generator_augmented.py must be importable for agent to work."
    ) from exc

DB_PATH = "synthetic_finance.db"

# (Re-)generate the DB on every launch to avoid stale state
_build_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# Domain-specific logic wrapped by tool functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    list_metric_aliases,
    resolve_metric_name,
    get_metric_id,
    get_year_id,
    get_business_unit_id,
    fetch_amount,
    calculate_percentage_growth,
    get_amount_for_metric,
    random_metric_sample,
)

# ---------------------------------------------------------------------------
# smolagents imports (light-weight LLM + tool-calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Tool wrappers – each function below is exposed to the LLM.  All docstrings
# follow Google-style *with explicit Args / Returns sections* so that
# smolagents can auto-derive JSON schemas without errors.
# ---------------------------------------------------------------------------


@make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every canonical financial metric name.

    Returns:
        A list of metric names present in the warehouse.
    """

    return list_all_metrics()


@make_tool
def list_metric_aliases_tool() -> Dict[str, str]:
    """Map each alias to its canonical metric name.

    Returns:
        A dictionary where *key* is an alias string and *value* is the canonical
        metric name.
    """

    return list_metric_aliases()


@make_tool
def resolve_metric_name_tool(name_or_alias: str) -> str:
    """Resolve an input to the canonical metric name.

    Args:
        name_or_alias: Either a canonical metric name (case-insensitive) **or** a
            known alias such as "opr".
    Returns:
        The canonical metric name corresponding to *name_or_alias*.
    """

    return resolve_metric_name(name_or_alias)


@make_tool
def get_metric_id_tool(name_or_alias: str) -> int:
    """Return internal *metric_id* for a metric.

    Args:
        name_or_alias: Metric name or alias (case-insensitive).
    Returns:
        Integer primary-key ``metric_id``.
    """

    return get_metric_id(name_or_alias)


@make_tool
def get_year_id_tool(year: int) -> int:
    """Translate calendar year to internal *year_id*.

    Args:
        year: Calendar year (e.g., 2014).
    Returns:
        Integer primary-key ``year_id``.
    """

    return get_year_id(year)


@make_tool
def get_business_unit_id_tool(business_unit: str = "consolidated") -> int:
    """Return the internal *bu_id* for a business unit.

    Args:
        business_unit: Human-readable business-unit name.  Defaults to
            "consolidated" (company-wide figures).
    Returns:
        Integer primary-key ``bu_id``.
    """

    return get_business_unit_id(business_unit)


@make_tool
def fetch_amount_tool(metric_id: int, year_id: int, bu_id: int) -> int:
    """Retrieve the numeric amount for a (metric, year, BU) tuple.

    Args:
        metric_id: Primary-key ID for the desired metric.
        year_id: Primary-key ID for the fiscal year.
        bu_id: Primary-key ID for the business unit.
    Returns:
        The requested financial amount as an integer.
    """

    return fetch_amount(metric_id, year_id, bu_id)


@make_tool
def calculate_percentage_growth_tool(previous_amount: int, current_amount: int) -> str:
    """Compute growth as a whole-number percent string.

    Args:
        previous_amount: The earlier period amount (denominator).
        current_amount: The later period amount (numerator).
    Returns:
        Growth expressed like "109%" (rounded to nearest integer).
    """

    return calculate_percentage_growth(previous_amount, current_amount)


@make_tool
def get_amount_for_metric_tool(
    name_or_alias: str, year: int, business_unit: str = "consolidated"
) -> int:
    """Convenience wrapper that resolves IDs internally and fetches the amount.

    Args:
        name_or_alias: Metric name or alias.
        year: Fiscal year.
        business_unit: Business-unit name. Defaults to "consolidated".
    Returns:
        Numeric amount associated with the triple (*metric*, *year*, *BU*).
    """

    return get_amount_for_metric(name_or_alias, year, business_unit)


@make_tool
def random_metric_sample_tool(n: int = 5) -> List[str]:
    """Return *n* random metric names (primarily a distractor).

    Args:
        n: Number of random metric names to return. Defaults to 5.
    Returns:
        A list of randomly-chosen metric names.
    """

    return random_metric_sample(n)


# Aggregate all tools for registration with the agent
ALL_TOOLS = [
    list_all_metrics_tool,
    list_metric_aliases_tool,
    resolve_metric_name_tool,
    get_metric_id_tool,
    get_year_id_tool,
    get_business_unit_id_tool,
    fetch_amount_tool,
    calculate_percentage_growth_tool,
    get_amount_for_metric_tool,
    random_metric_sample_tool,
]

# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent instance wired to our toolset
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str, api_key: Optional[str], api_base: Optional[str]
) -> ToolCallingAgent:
    """Instantiate the smolagents ToolCallingAgent with our tool catalogue.

    Args:
        model_name: The underlying LLM model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key: Optional API key for the chosen model provider.
        api_base: Optional custom API base URL.
    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,        # generous upper bound for this simple task
        verbosity_level=20,  # capture chain-of-thought & tool calls
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and persist both short & verbose outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (imperative mood preferred by argparse)
    """Run the LLM agent given a system prompt file and CLI args."""

    parser = argparse.ArgumentParser(description="Execute financial QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt .txt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing reasoning & tool-call trace"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)  # returns ToolAgentResult
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist succinct answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose reasoning / messages in JSON for later inspection
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        # Resort to str() for messages to avoid serialization issues with pydantic objects
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
