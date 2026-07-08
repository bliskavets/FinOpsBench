import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_types,
    get_metric_id,
    list_shift_magnitudes,
    list_years_for_metric,
    get_impact_amount,
    # deliberately exposed distractors
    get_average_impact,
    get_metric_description,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################
# NOTE:  The smolagents @tool decorator autogenerates JSON schemas from the   #
#        wrapped function's docstring.  *Every* argument therefore needs an   #
#        explicit line under an "Args:" section, otherwise schema generation  #
#        throws an exception (the root cause of the previous crash).          #
###############################################################################


@make_tool
def list_metric_types_tool() -> List[str]:
    """Return every metric name stored in the database."""

    return list_metric_types()


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric's *name* into its numeric identifier.

    Args:
        metric_name: The human-readable name of the metric (e.g. "DVA Sensitivity").
    """

    return get_metric_id(metric_name)


@make_tool
def list_shift_magnitudes_tool(metric_id: int) -> List[int]:
    """List all parallel-shift magnitudes (in basis points) available for *metric_id*.

    Args:
        metric_id: Numeric identifier of a metric as returned by ``get_metric_id_tool``.
    """

    return list_shift_magnitudes(metric_id)


@make_tool
def list_years_for_metric_tool(metric_id: int, shift_bp: Optional[int] = None) -> List[int]:
    """Return calendar years that have data for the specified metric.

    Args:
        metric_id: Numeric identifier of a metric.
        shift_bp: If provided, restrict the search to this parallel shift (in bps).
    """

    return list_years_for_metric(metric_id, shift_bp)


@make_tool
def get_impact_amount_tool(metric_id: int, year: int, shift_bp: int = 1) -> float:
    """Fetch the dollar impact (in millions USD) for a specific data point.

    Args:
        metric_id: Numeric identifier of a metric.
        year: Calendar year (e.g. 2010).
        shift_bp: Magnitude of the parallel credit-curve shift, in basis points.
    """

    return get_impact_amount(metric_id, year, shift_bp)

# ----------------------------  Distractors  ----------------------------------


@make_tool
def get_average_impact_tool(metric_id: int, shift_bp: int = 1) -> float:
    """Return the arithmetic mean impact across *all* years (distractor).

    Args:
        metric_id: Numeric identifier of a metric.
        shift_bp: Parallel shift, in basis points (default **1**).
    """

    return get_average_impact(metric_id, shift_bp)


@make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Retrieve the long-form description of a metric (distractor).

    Args:
        metric_name: Human-readable name of the metric to look up.
    """

    return get_metric_description(metric_name)


###############################################################################
#                      Agent construction helper                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to every tool.

    Args:
        model_name: Hugging Face / OpenAI chat-model identifier.
        api_key: Optional API key for the chosen provider.
        api_base: Optional alternative API base URL.
    """

    tool_registry = [
        list_metric_types_tool,
        get_metric_id_tool,
        list_shift_magnitudes_tool,
        list_years_for_metric_tool,
        get_impact_amount_tool,
        # distractions
        get_average_impact_tool,
        get_metric_description_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                CLI                                          #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent -----------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
