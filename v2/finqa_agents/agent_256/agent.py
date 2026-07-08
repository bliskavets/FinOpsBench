import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 0️⃣  Ensure the augmented DB exists BEFORE we import any tool helpers.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import generate_db as _generate_db
_generate_db(Path("synthetic_finance.db"))  # idempotent – safe to rerun

# ---------------------------------------------------------------------------
# 1️⃣  smol-agents imports
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# 2️⃣  Domain-specific helpers   (real work is done in these functions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_alias_to_canonical,
    get_metric_dollar_change,
    get_metric_half_percent_change,
    get_metric_yearly_amount,
    list_metrics_in_group,
    list_all_groups,
    get_random_metric_from_group,
)

# ---------------------------------------------------------------------------
# 3️⃣  Thin wrappers decorated by `smolagents.tools.tool`
#     Each docstring MUST contain an Args / Returns section so that the library
#     can auto-generate a JSON schema.  Missing descriptions trigger a runtime
#     DocstringParsingException – that is what we are fixing now.
# ---------------------------------------------------------------------------

@_tool
def resolve_alias_to_canonical_tool(alias: str) -> str:
    """Convert an *alias* into the canonical metric name.

    Many reports use shortened or slightly different labels (aliases).  This
    tool translates such an *alias* to the unique canonical metric name stored
    in the database.

    Args:
        alias: A non-canonical label such as ``"cg_distributions"``.

    Returns:
        The canonical metric name, e.g. ``"capital_gain_distributions_received"``.
    """
    return resolve_alias_to_canonical(alias)


@_tool
def get_metric_dollar_change_tool(metric_name: str, year_from: int, year_to: int) -> float:
    """Return the signed dollar change for a metric between two fiscal years.

    Args:
        metric_name: Canonical metric name (you can obtain it with
            ``resolve_alias_to_canonical_tool``).
        year_from: The *earlier* year (e.g. 2007).
        year_to:   The *later*  year (e.g. 2008).

    Returns:
        The change in dollars (millions) where a positive value indicates an
        increase and a negative value indicates a decrease.
    """
    return get_metric_dollar_change(metric_name, year_from, year_to)


@_tool
def get_metric_half_percent_change_tool(metric_name: str, year_from: int, year_to: int) -> float:
    """Return **half** of the absolute percentage change shown in the report.

    The company’s disclosure convention places *half* of the absolute % change
    inside parentheses in the “change” column.  This helper retrieves that
    value (always non-negative).

    Args:
        metric_name: Canonical metric name.
        year_from:   The earlier year.
        year_to:     The later year.

    Returns:
        Half of the absolute percentage change as a float (e.g. ``16.5``).
    """
    return get_metric_half_percent_change(metric_name, year_from, year_to)


@_tool
def get_metric_yearly_amount_tool(metric_name: str, year: int) -> float:
    """Fetch the absolute reported amount (in millions) for a metric & year.

    Args:
        metric_name: Canonical metric name.
        year:        Fiscal year of interest.

    Returns:
        The amount reported (float, millions of USD).
    """
    return get_metric_yearly_amount(metric_name, year)


# ----------------------------- Exploratory helpers -----------------------------

@_tool
def list_metrics_in_group_tool(group_name: str) -> List[str]:
    """List all canonical metric names that belong to a database *group*.

    Useful for exploration.  Some groups include many irrelevant metrics that
    can distract an unwary agent.

    Args:
        group_name: Name of the group (see ``list_all_groups_tool``).

    Returns:
        A list of canonical metric names sorted alphabetically.
    """
    return list_metrics_in_group(group_name)


@_tool
def list_all_groups_tool() -> List[str]:
    """Return every metric-group name present in the database.

    Returns:
        Alphabetically sorted list of group names.
    """
    return list_all_groups()


@_tool
def get_random_metric_from_group_tool(group_name: str) -> str:
    """Pick a random metric from *group_name* (mostly a distraction).

    Args:
        group_name: Name of the metric group.

    Returns:
        A single canonical metric name selected at random.
    """
    return get_random_metric_from_group(group_name)


# ---------------------------------------------------------------------------
# 4️⃣  Helper to build a ToolCallingAgent wired with the above wrappers.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Create and return a *smol-agents* ToolCallingAgent.

    Args:
        model_name:  The chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:     OpenAI API key (pass ``None`` when the key is provided via
                      environment variable ``OPENAI_API_KEY``).
        api_base:    Optional custom API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` instance ready for ``agent.run``.
    """
    tool_objects = [
        resolve_alias_to_canonical_tool,
        get_metric_dollar_change_tool,
        get_metric_half_percent_change_tool,
        get_metric_yearly_amount_tool,
        list_metrics_in_group_tool,
        list_all_groups_tool,
        get_random_metric_from_group_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # reasoning captured separately; keep stdout tidy
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 5️⃣  CLI entry-point – execute the agent with a system prompt and save outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and write both terse & verbose outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's **final answer** will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional, can come from env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1.  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2.  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3.  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Full reasoning chain – serialise message objects conservatively
    messages_serialised = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
    ]
    Path(args.output_verbose).write_text(
        json.dumps({"output": result.output, "messages": messages_serialised}, indent=2)
    )


if __name__ == "__main__":
    main()
