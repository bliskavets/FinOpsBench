"""agent.py – fixed version

This file builds a `smolagents.ToolCallingAgent` wired to the *augmented* tool
layer defined in `tools_augmented.py`.  The previous revision crashed because
one (and potentially several) tool-wrapper docstrings were missing *per-argument*
descriptions, which `smolagents` relies on when auto-generating the JSON schema
for function-calling.

The docstrings below have been rewritten to follow the *Google* style that the
library can parse reliably (`Args:` / `Returns:` sections with every argument
listed).  We also removed an accidental second, unrelated agent definition that
referenced non-existent helper functions.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency :  smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – available in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset                 
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_measurement_types,
    get_measurement_type_id,
    list_years_for_measurement,
    get_latest_two_years,
    get_measurement_value,
    compute_percentage_change,
    get_year_over_year_change,
    get_average_measurement,
    get_var_99_for_year,
)

###############################################################################
#       ░░░   W R A P   D O M A I N   F U N C S   A S   L L M   T O O L S   ░░░
###############################################################################


@_tool
def list_measurement_types_tool() -> List[str]:
    """Return all measurement-type names that exist in the database.

    Returns:
        list[str]: Alphabetically-sorted list of names such as
            ``"DVA_SENSITIVITY_1BP"``.
    """

    return list_measurement_types()


@_tool
def get_measurement_type_id_tool(measurement_name: str) -> int:
    """Resolve a human-readable measurement name to its internal identifier.

    Args:
        measurement_name (str): The name obtained from
            :func:`list_measurement_types_tool`, e.g. ``"DVA_SENSITIVITY_1BP"``.

    Returns:
        int: Primary-key value of that measurement in the database.
    """

    return get_measurement_type_id(measurement_name)


@_tool
def list_years_for_measurement_tool(measurement_name: str) -> List[int]:
    """List calendar years that have data for *measurement_name*.

    Args:
        measurement_name (str): Any valid measurement name (see
            :func:`list_measurement_types_tool`).

    Returns:
        list[int]: Years in ascending order – e.g. ``[2009, 2010, 2011]``.
    """

    return list_years_for_measurement(measurement_name)


@_tool
def get_latest_two_years_tool(measurement_name: str) -> Tuple[int, int]:
    """Return the two most-recent consecutive years with data.

    Args:
        measurement_name (str): Measurement name whose history we inspect.

    Returns:
        Tuple[int, int]: ``(previous_year, latest_year)``.
    """

    return get_latest_two_years(measurement_name)


@_tool
def get_measurement_value_tool(measurement_name: str, year: int) -> float:
    """Fetch the numeric value (in millions) for the given measurement & year.

    Args:
        measurement_name (str): Measurement identifier.
        year (int): Calendar year, e.g. ``2012``.

    Returns:
        float: Value in millions of USD.
    """

    return get_measurement_value(measurement_name, year)


@_tool
def compute_percentage_change_tool(old_value: float, new_value: float, precision: int = 2) -> str:
    """Format the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): Updated value.
        precision (int, optional): Decimal places in the formatted string.
            Defaults to ``2``.

    Returns:
        str: Percentage string such as ``"-2.86%"``.
    """

    return compute_percentage_change(old_value, new_value, precision)


@_tool
def get_year_over_year_change_tool(measurement_name: str) -> str:
    """Convenience helper that returns YoY % change for the latest two years.

    Args:
        measurement_name (str): Measurement identifier.

    Returns:
        str: Formatted YoY percentage change.
    """

    return get_year_over_year_change(measurement_name)


# ----------  Distractor / supplementary tools (not required to solve Q) ----


@_tool
def get_average_measurement_tool(measurement_name: str) -> float:
    """Return the historical average value for *measurement_name*.

    Args:
        measurement_name (str): Measurement identifier.

    Returns:
        float: Average value in millions.
    """

    return get_average_measurement(measurement_name)


@_tool
def get_var_99_for_year_tool(year: int) -> float:
    """Return an unrelated 1-day 99 % VaR figure (decoy).

    Args:
        year (int): Calendar year.

    Returns:
        float: VaR value in millions.
    """

    return get_var_99_for_year(year)


###############################################################################
#                            A G E N T   B U I L D E R                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to the tool registry.

    Args:
        model_name (str, optional): OpenAI chat-model name. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key.  Required when running against
            the real OpenAI endpoint.
        api_base (str, optional): Alternative base URL (for Azure, local proxy,
            etc.).

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """

    tool_registry = [
        list_measurement_types_tool,
        get_measurement_type_id_tool,
        list_years_for_measurement_tool,
        get_latest_two_years_tool,
        get_measurement_value_tool,
        compute_percentage_change_tool,
        get_year_over_year_change_tool,
        # Distractors ↓
        get_average_measurement_tool,
        get_var_99_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                 C L I                                      #
###############################################################################

def main() -> None:  # noqa: D401 – simple procedural CLI
    """Run the agent on the supplied system prompt and save both outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning and tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    prompt_text = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(prompt_text)
    answer_str = agent_result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(answer_str, encoding="utf-8")

    trace_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
