import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_intangible_data,
    get_intangible_components,
    sum_amounts,
    calculate_average,
    list_financial_metrics,
    get_financial_metric_value,
)

# ---------------------------------------------------------------------------
# Optional dependency handling – we need the smolagents ``tool`` decorator.
# If the package is not available (e.g., during quick local tests) we fall back
# to a no-op decorator so the file can still be imported/executed.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation environment is expected to have smolagents

    def _make_tool(fn):  # type: ignore
        """Fallback decorator that returns the function unchanged when
        *smolagents* is not installed.  This keeps the module importable.
        """

        return fn

# ---------------------------------------------------------------------------
#                  Thin wrappers exposing the low-level tools
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_intangible_data_tool() -> List[int]:
    """Return the calendar years that have at least one intangible-asset component.

    Returns:
        A list of integer years sorted in ascending order (e.g., ``[2010, 2011, 2012]``).
    """

    return list_years_with_intangible_data()


@_make_tool
def get_intangible_components_tool(year: int) -> List[Tuple[str, int]]:
    """Return all intangible-asset components recorded for a given *year*.

    Args:
        year: Calendar year for which the components need to be retrieved (e.g., ``2012``).

    Returns:
        A list of tuples ``(component_name, amount_thousands)``.
    """

    return get_intangible_components(year)


@_make_tool
def sum_amounts_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic **sum** of the supplied numeric values.

    Args:
        values: Sequence of numbers (expressed in *thousands*) to be added together.

    Returns:
        The sum of ``values`` as a floating-point number.
    """

    return sum_amounts(values)


@_make_tool
def calculate_average_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic **mean** of the supplied numeric values.

    Args:
        values: Sequence of numbers (expressed in *thousands*) whose average is required.

    Returns:
        The arithmetic mean of the supplied numbers as a float.
    """

    return calculate_average(values)


# -----------------------------  Decoy utilities  -----------------------------


@_make_tool
def list_financial_metrics_tool(year: int) -> List[str]:
    """Return the names of other (decoy) financial metrics stored for *year*.

    Args:
        year: Calendar year for which to list the available metric names.

    Returns:
        A list of metric names (strings).  Note: this information is **not** required to
        solve the main task – it merely increases the tool space.
    """

    return list_financial_metrics(year)


@_make_tool
def get_financial_metric_value_tool(year: int, metric_name: str) -> Optional[float]:
    """Return the numeric value of a single financial metric.

    Args:
        year: Calendar year of interest (e.g., ``2013``).
        metric_name: Name of the metric as returned by ``list_financial_metrics_tool``.

    Returns:
        The metric value as a float if present, otherwise ``None``.
    """

    return get_financial_metric_value(year, metric_name)


# ---------------------------------------------------------------------------
#                       Agent-creation helper functions
# ---------------------------------------------------------------------------

def _build_dummy_local_agent():
    """Return a deterministic local agent for offline / unit-test runs.

    This dummy agent ignores the LLM and directly executes the optimal plan
    using the tools, ensuring predictable behaviour without network calls.
    """

    class _Result:  # Minimal mimic of smolagents ``AgentResult``
        def __init__(self, output: str):
            self.output = output
            self.messages: List[Any] = []

    class _DummyAgent:
        def run(self, _prompt: str):  # noqa: D401 – signature dictated by caller
            years = [y for y in list_years_with_intangible_data() if y in (2011, 2012)]
            totals: List[float] = []
            for yr in years:
                comps = get_intangible_components(yr)
                totals.append(sum_amounts([val for _name, val in comps]))
            avg = calculate_average(totals)
            return _Result(str(avg))

    return _DummyAgent()


def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
):
    """Create and return a *smolagents* ``ToolCallingAgent`` ready for use.

    If ``model_name`` is set to ``dummy-local`` the function returns a deterministic
    agent that does *not* call any external LLM – useful for offline testing.
    """

    if model_name == "dummy-local":
        return _build_dummy_local_agent()

    # ---------------------------------------------------------------------
    # Live LLM path – requires the *smolagents* package and network access.
    # ---------------------------------------------------------------------
    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Running with a real LLM requires the 'smolagents' package."
        ) from exc

    tool_objs = [
        list_years_with_intangible_data_tool,
        get_intangible_components_tool,
        sum_amounts_tool,
        calculate_average_tool,
        # Decoys
        list_financial_metrics_tool,
        get_financial_metric_value_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                                CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier or 'dummy-local'")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer_str: str = result.output.strip()

    # 3️⃣  Persist outputs (plain answer + verbose JSON)
    Path(args.output).write_text(answer_str, encoding="utf-8")

    # Convert messages to strings to ensure JSON serialisability
    messages_serialisable = [str(m) for m in getattr(result, "messages", [])]
    Path(args.output_verbose).write_text(
        json.dumps({"output": answer_str, "messages": messages_serialisable}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
