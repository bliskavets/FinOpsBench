import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation harness provides *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – will be available in eval env
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_metric_id_by_alias,
    list_aliases_for_metric,
    get_metric_amount,
    subtract,
    percentage_change,
    list_noisy_descriptions,
    get_noisy_value,
)

###############################################################################
# Wrapper functions – the ONLY objects exposed to *smolagents* as tools       #
###############################################################################
# NOTE: *smolagents* parses Google-style or NumPy-style docstrings to build a
#       JSON schema for each tool.  Therefore every argument **must** be
#       documented in an "Args:" section and the return value in "Returns:".
###############################################################################


@_tool
def find_metric_id_by_alias_tool(alias: str) -> int:
    """Resolve a textual accounting line-item *alias* to its internal ID.

    Args:
        alias: Any case-insensitive alias or canonical name for a metric
               (e.g. "Investment Income (Loss) Net").

    Returns:
        The integer ``metric_id`` that uniquely identifies the metric in the
        database.
    """
    return find_metric_id_by_alias(alias)


@_tool
def list_aliases_for_metric_tool(metric_id: int) -> List[str]:
    """List every recorded textual alias for the supplied *metric_id*.

    Args:
        metric_id: The canonical identifier of an accounting metric obtained
                    from ``find_metric_id_by_alias_tool``.

    Returns:
        A list of alias strings associated with *metric_id*.
    """
    return list_aliases_for_metric(metric_id)


@_tool
def get_metric_amount_tool(year: int, metric_id: int) -> float:
    """Fetch the reported amount (in millions) for (*year*, *metric_id*).

    Args:
        year: Fiscal year (e.g. 2008).
        metric_id: The metric identifier from ``find_metric_id_by_alias_tool``.

    Returns:
        The numeric value (float, in millions of USD) stored in the database
        for the specified year/metric pair.
    """
    return get_metric_amount(year, metric_id)


@_tool
def subtract_tool(minuend: float, subtrahend: float) -> float:
    """Return the arithmetic difference *minuend − subtrahend*.

    Args:
        minuend: The number from which another number will be subtracted.
        subtrahend: The number to subtract.

    Returns:
        The result of the subtraction.
    """
    return subtract(minuend, subtrahend)


@_tool
def percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the signed percentage change from *old_value* to *new_value*.

    Args:
        new_value: The new data point.
        old_value: The original data point used as the base.

    Returns:
        The percentage change expressed as a float (e.g. −15.2).
    """
    return percentage_change(new_value, old_value)


# --- Distractor wrappers ----------------------------------------------------


@_tool
def list_noisy_descriptions_tool() -> List[str]:
    """List the meaningless descriptions stored in the *noisy_numbers* table.

    Returns:
        A list of string descriptions that are **irrelevant** to the target
        question – provided solely as distraction.
    """
    return list_noisy_descriptions()


@_tool
def get_noisy_value_tool(description: str) -> float:
    """Retrieve a bogus numeric value attached to *description*.

    Args:
        description: A description previously obtained from
                      ``list_noisy_descriptions_tool``.

    Returns:
        A floating-point number that has no relevance to the question at hand.
    """
    return get_noisy_value(description)


###############################################################################
# Helper – construct the ToolCallingAgent                                    #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to every wrapper defined above.

    Args:
        model_name: The chat model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key:    API key for the model provider (if required).
        api_base:   Alternative base URL for the model provider (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """

    tools = [
        find_metric_id_by_alias_tool,
        list_aliases_for_metric_tool,
        get_metric_amount_tool,
        subtract_tool,
        percentage_change_tool,
        list_noisy_descriptions_tool,
        get_noisy_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI Entrypoint                                                             #
###############################################################################

def main() -> None:
    """Execute the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full interaction log")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # ToolCallResult

    final_answer = str(result.output).strip()

    # 3️⃣  Persist the succinct answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose payload for debugging / grading
    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
