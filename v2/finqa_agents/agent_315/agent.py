import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – will surface clearly in CI
    raise ImportError(
        "The 'smolagents' library is required to run this agent. "
        "Install it with:  pip install smolagents  ."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_clauses,
    summarise_clause_description,
    get_clause_metrics,
    get_metric_amount,
    calculate_effective_tax_rate,
    # Decoy helpers (not required for the optimal reasoning path)
    list_outlook_years,
    get_macroeconomic_outlook,
)

###############################################################################
# 🛠️  Wrap each Python function as a SmolAgents-compatible tool
###############################################################################


@_make_tool
def list_available_clauses_tool() -> List[str]:
    """Return all MD&A clause identifiers.

    Returns:
        List[str]: A list like ["a", "b", "c", ...] representing every footnote
        clause that appears in the MD&A data set.
    """

    return list_available_clauses()


@_make_tool
def summarise_clause_description_tool(clause_id: str) -> str:
    """Fetch the narrative sentence for a given clause.

    Args:
        clause_id (str): The identifier of the clause whose description you want
            (e.g. "a").

    Returns:
        str: The verbatim narrative text that accompanies the specified clause.
    """

    return summarise_clause_description(clause_id)


@_make_tool
def get_clause_metrics_tool(clause_id: str) -> List[str]:
    """List the metric names stored for *clause_id*.

    Args:
        clause_id (str): A clause identifier such as "a".

    Returns:
        List[str]: Metric names e.g. ["before_tax", "after_tax", "per_share"].
    """

    return get_clause_metrics(clause_id)


@_make_tool
def get_metric_amount_tool(clause_id: str, metric: str) -> float:
    """Return the numeric amount recorded for (*clause_id*, *metric*).

    Args:
        clause_id (str): Clause identifier (e.g. "a").
        metric (str): Metric name (e.g. "before_tax").

    Returns:
        float: The value stored in the database for that metric.
    """

    return get_metric_amount(clause_id, metric)


@_make_tool
def calculate_effective_tax_rate_tool(before_tax: float, after_tax: float) -> float:
    """Convert before- and after-tax earnings to an effective tax percentage.

    Args:
        before_tax (float): Earnings before tax.
        after_tax (float): Earnings after tax.

    Returns:
        float: Effective tax rate expressed as a percentage, rounded to one
        decimal place (e.g. **34.7**).
    """

    return calculate_effective_tax_rate(before_tax, after_tax)


# ---------------------------------------------------------------------------
# Decoy / distraction tools – NOT required for the correct reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def list_outlook_years_tool() -> List[int]:
    """Return the fiscal years for which macro-outlook data exists (decoy).

    Returns:
        List[int]: All years present in the *macroeconomic_outlook* table.
    """

    return list_outlook_years()


@_make_tool
def get_macroeconomic_outlook_tool(year: int) -> dict:
    """Return GDP / inflation data for *year* (decoy).

    Args:
        year (int): Calendar year of interest (e.g. 2005).

    Returns:
        dict: Mapping containing ``gdp_growth`` and ``inflation`` fields.
    """

    return get_macroeconomic_outlook(year)


###############################################################################
# 🤖  Helper to assemble the agent with all tools wired-in
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` configured for this task.

    Args:
        model_name (str): OpenAI chat model ID. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (Optional[str]): OpenAI API key. Falls back to the environment
            variable ``OPENAI_API_KEY`` if omitted.
        api_base (Optional[str]): Alternative base URL for OpenAI-compatible endpoints.
        max_steps (int): Safety limit on how many tool calls / reasoning turns the
            agent may execute.

    Returns:
        ToolCallingAgent: A fully-wired agent instance ready for ``.run()``.
    """

    tool_objs = [
        list_available_clauses_tool,
        summarise_clause_description_tool,
        get_clause_metrics_tool,
        get_metric_amount_tool,
        calculate_effective_tax_rate_tool,
        # decoys
        list_outlook_years_tool,
        get_macroeconomic_outlook_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=max_steps,
        verbosity_level=20,  # higher verbosity → easier debugging / grading
        return_full_result=True,
    )
    return agent


###############################################################################
# 🏃‍♂️  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the MD&A QA agent with tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where ONLY the final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (else env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="OpenAI-compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build & execute agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # Collect richer info for inspection
    verbose_payload: Any = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
