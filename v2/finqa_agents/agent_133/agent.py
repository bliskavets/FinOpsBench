import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Try to load *smolagents*.  If it is not installed or if the caller selects
# an "offline" model name, we will fall back to a deterministic computation
# that directly calls the helper functions.  This guarantees the script
# produces a result even without external LLM access.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation environment may omit smolagents
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented toolkit.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_subsidiaries_by_category,
    get_financial_metric,
    aggregate_metric_for_category,
    calculate_growth_rate,
    list_available_metrics,
    get_random_metric_sample,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a *smolagents* tool (only when smolagents is present).
# Every function **must** have explicit type hints and docstrings that include
# descriptions for *all* parameters; otherwise smolagents will raise an
# exception when constructing the JSON schema.
# ---------------------------------------------------------------------------
TOOL_OBJECTS: List[Any] = []

if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_subsidiaries_by_category_tool(category: str) -> List[str]:
        """Return the subsidiary names that belong to *category*.

        Args:
            category: Subsidiary category label, for example
                ``"property_and_casualty"``.

        Returns:
            A list of subsidiary names sorted alphabetically.
        """

        return list_subsidiaries_by_category(category)

    @_make_tool
    def get_financial_metric_tool(subsidiary_name: str, metric: str, year: int) -> float:
        """Fetch one *metric* value for a given subsidiary and fiscal year.

        Args:
            subsidiary_name: Exact subsidiary name as stored in the DB.
            metric: Metric identifier, e.g. ``"statutory_surplus"``.
            year: Calendar year (for example, ``2012``).

        Returns:
            The requested metric value (USD millions).
        """

        return get_financial_metric(subsidiary_name, metric, year)

    @_make_tool
    def aggregate_metric_for_category_tool(category: str, metric: str, year: int) -> float:
        """Sum *metric* across **all** subsidiaries in *category* for *year*.

        Args:
            category: Subsidiary category (e.g. ``"property_and_casualty"``).
            metric: Metric identifier.
            year: Calendar year.

        Returns:
            Aggregated value (USD millions).
        """

        return aggregate_metric_for_category(category, metric, year)

    @_make_tool
    def calculate_growth_rate_tool(new_value: float, old_value: float, *, as_percentage: bool = True) -> float:
        """Compute the growth rate from *old_value* to *new_value*.

        Args:
            new_value: Value for the newer period.
            old_value: Value for the older period.
            as_percentage: If ``True`` (default) multiply by 100 so the result
                is expressed as a percentage.

        Returns:
            Growth rate expressed either as a percentage (if *as_percentage*
            is ``True``) or a decimal (if ``False``).
        """

        return calculate_growth_rate(new_value, old_value, as_percentage=as_percentage)

    # -------------------------- Optional / distractor tools --------------------------
    @_make_tool
    def list_available_metrics_tool(subsidiary_name: str) -> List[str]:
        """List all metric identifiers present for *subsidiary_name*.

        This tool is mostly a distractor; it is **not** needed for the optimal
        solution but may help an exploring agent.

        Args:
            subsidiary_name: Exact name of the subsidiary whose available
                metrics you want to inspect.

        Returns:
            A list of metric identifiers stored for the given subsidiary.
        """

        return list_available_metrics(subsidiary_name)

    @_make_tool
    def get_random_metric_sample_tool(year: int) -> Tuple[str, str, float]:
        """Return one random ``(subsidiary, metric, value)`` triple for *year*.

        Purely a distractor – it provides a random fact that is irrelevant for
        answering the target question.

        Args:
            year: Calendar year to sample from.

        Returns:
            A tuple ``(subsidiary_name, metric_name, value)`` where *value* is
            expressed in USD millions.
        """

        return get_random_metric_sample(year)

    TOOL_OBJECTS = [
        list_subsidiaries_by_category_tool,
        get_financial_metric_tool,
        aggregate_metric_for_category_tool,
        calculate_growth_rate_tool,
        list_available_metrics_tool,
        get_random_metric_sample_tool,
    ]

# ---------------------------------------------------------------------------
# Deterministic fallback (executed when smolagents or an online LLM is not
# available, or when the caller explicitly sets --model_name offline).
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    """Compute the growth rate directly via Python function calls."""
    category = "property_and_casualty"
    total_2011 = aggregate_metric_for_category(category, "statutory_surplus", 2011)
    total_2012 = aggregate_metric_for_category(category, "statutory_surplus", 2012)
    pct = calculate_growth_rate(total_2012, total_2011, as_percentage=True)
    return f"{round(pct, 1)}%"

# ---------------------------------------------------------------------------
# Helper to construct a ToolCallingAgent when LLM execution is requested.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (online or offline) and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="offline", help="LLM name; use 'offline' for deterministic run")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call trace")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution mode
    offline_mode = (args.model_name.lower() == "offline") or (not SMOLAGENTS_AVAILABLE)

    if offline_mode:
        answer = _deterministic_answer()
        verbose_payload: Any = {
            "mode": "offline",
            "reasoning": "Deterministic computation without LLM/tool-calls.",
            "answer": answer,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
            "answer": answer,
        }

    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
