import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions – imported from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents guard
    list_metric_types,
    list_years_for_metric,
    get_metric_amount,
    compute_average,
    # ---- distractors ----
    compute_median,
    list_years,
    get_random_metric_amount,
)

###############################################################################
# smolagents *Tool* wrappers – expose Python helpers to the LLM               #
###############################################################################


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return every metric type stored in the finance database.

    Returns:
        A list with the names of all metric types present in the DB (e.g.,
        ``[\"additions\", \"deductions\", ...]``).
    """
    return list_metric_types()


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the fiscal years that contain the supplied *metric*.

    Args:
        metric_name: The name of the metric to search for (case-insensitive),
            e.g., ``"additions"``.

    Returns:
        A list of fiscal years (integers) in ascending order for which at least
        one record of *metric_name* exists.
    """
    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_amount_tool(year: int, metric_name: str) -> int:
    """Retrieve the numeric amount for *metric_name* in a given fiscal *year*.

    Args:
        year: Fiscal year for which the amount is requested (e.g., ``2008``).
        metric_name: Metric to retrieve (e.g., ``"additions"``).

    Returns:
        Whole-dollar integer representing the amount recorded for the requested
        (year, metric) pair.
    """
    return get_metric_amount(year, metric_name)


@_make_tool
def compute_average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: A list of numeric values.

    Returns:
        The arithmetic mean of the supplied numbers as a floating-point value.
    """
    return compute_average(values)

# ---------------------------------------------------------------------------
# Additional / distraction tools (not required for optimal solution)         #
# ---------------------------------------------------------------------------


@_make_tool
def compute_median_tool(values: List[int]) -> float:
    """Return the median of *values* (decoy).

    Args:
        values: A list of numeric values.

    Returns:
        The statistical median of the list.
    """
    return compute_median(values)


@_make_tool
def list_years_tool() -> List[int]:
    """Return **all** fiscal years present in the database (decoy).

    Returns:
        A list with every fiscal year stored, ordered ascending.
    """
    return list_years()


@_make_tool
def get_random_metric_amount_tool(year: int) -> int:
    """Return a *random* metric amount for the supplied year (decoy).

    Args:
        year: Fiscal year to sample from.

    Returns:
        A random amount (integer) drawn from any metric recorded for *year*.
    """
    return get_random_metric_amount(year)


_ALL_TOOLS = [
    list_metric_types_tool,
    list_years_for_metric_tool,
    get_metric_amount_tool,
    compute_average_tool,
    # –– distractors ––
    compute_median_tool,
    list_years_tool,
    get_random_metric_amount_tool,
]

###############################################################################
# Helper – build a ready-to-run agent                                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` configured with our tools.

    Args:
        model_name: OpenAI chat-model name (defaults to ``gpt-3.5-turbo-0613``).
        api_key: OpenAI API key (optional – can be provided via env var).
        api_base: Alternative base URL for non-standard OpenAI deployments.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance wired with our tools.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit detailed trace (useful for debugging)
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood acceptable
    """Run the LLM agent on the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent (tool-calling LLM)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be saved",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var if omitted)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / custom gateways)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ---------------------------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    agent_result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist artefacts expected by the evaluation harness
    # ---------------------------------------------------------------------
    # The answer (string with the numeric value only)
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    # Convert ChatMessage objects into serialisable form (string) for JSON dump
    verbose_payload = {
        "answer": agent_result.output,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
