"""agent.py
A command-line utility that spins up a *smolagents* Tool-Calling LLM, wires
it to the functions exposed in ``tools_augmented.py``, executes the model on a
system-prompt file, and stores both the final answer and a verbose trace.

All tool-wrapper functions **MUST** have fully-specified Google-style
docstrings so that *smolagents* can automatically derive JSON schemas for the
underlying function calls.  The previous version of this file missed
argument-field descriptions which caused a ``DocstringParsingException``.
This version fixes those omissions.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Please install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (come from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_legislative_acts,
    list_provisions_for_act,
    list_bonus_depreciation_years_for_provision,
    get_bonus_depreciation_rate,
    # --- distractions -----------------------------------------------------
    get_economic_indicator,
    list_financing_events_for_year,
)

###############################################################################
#  Tool wrappers with COMPLETE docstrings (arg + return descriptions)         #
###############################################################################


@smol_tool
def list_legislative_acts_tool() -> List[Dict[str, Any]]:
    """Return all legislative acts stored in the synthetic database.

    Returns:
        List[Dict[str, Any]]: Each dict contains the keys ``act_id``,
        ``act_name`` and ``enactment_date``.
    """

    return list_legislative_acts()


@smol_tool
def list_provisions_for_act_tool(act_id: int) -> List[Dict[str, Any]]:
    """List provisions belonging to a legislative act.

    Args:
        act_id (int): Primary-key identifier of the legislative act whose
            provisions you want to inspect.  ``act_id`` values are obtained
            from ``list_legislative_acts_tool``.

    Returns:
        List[Dict[str, Any]]: Each dict has ``provision_id``, ``act_id`` and
        ``provision_title`` fields.
    """

    return list_provisions_for_act(act_id)


@smol_tool
def list_bonus_depreciation_years_for_provision_tool(provision_id: int) -> List[int]:
    """Enumerate the calendar years with bonus-depreciation entries.

    Args:
        provision_id (int): Identifier of the provision to query (see
            ``list_provisions_for_act_tool``).

    Returns:
        List[int]: Sorted list of years (e.g., ``[2010, 2011, 2012]``).
    """

    return list_bonus_depreciation_years_for_provision(provision_id)


@smol_tool
def get_bonus_depreciation_rate_tool(provision_id: int, year: int) -> int:
    """Retrieve the bonus-depreciation percentage for *year* within *provision*.

    Args:
        provision_id (int): Provision identifier obtained earlier.
        year (int): Four-digit calendar year (e.g., ``2012``).

    Returns:
        int: Bonus-depreciation rate expressed as an integer percentage (e.g.,
        ``50`` for *50 %*).
    """

    return get_bonus_depreciation_rate(provision_id, year)


# -----------------------  Distraction tools  -------------------------------

@smol_tool
def get_economic_indicator_tool(indicator_name: str, year: int) -> float:
    """Return a macro-economic indicator value (noise tool).

    Args:
        indicator_name (str): Name of the indicator (e.g., ``"GDP_Growth"``).
        year (int): Calendar year to retrieve.

    Returns:
        float: Indicator value for the specified year.
    """

    return get_economic_indicator(indicator_name, year)


@smol_tool
def list_financing_events_for_year_tool(year: int) -> List[Dict[str, Any]]:
    """List company financing events during *year* (noise tool).

    Args:
        year (int): Four-digit calendar year (e.g., ``2012``).

    Returns:
        List[Dict[str, Any]]: Each dict contains ``event_id``, ``event_date``,
        ``event_type`` and ``amount_millions``.
    """

    return list_financing_events_for_year(year)


###############################################################################
#  Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to all available tools.

    Args:
        model_name (str, optional):  OpenAI-compatible chat-model ID. Defaults
            to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """

    tool_objects = [
        # core tools
        list_legislative_acts_tool,
        list_provisions_for_act_tool,
        list_bonus_depreciation_years_for_provision_tool,
        get_bonus_depreciation_rate_tool,
        # distractions
        get_economic_indicator_tool,
        list_financing_events_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous but bounded
        verbosity_level=20,  # emit detailed traces for debugging
        return_full_result=True,
    )


###############################################################################
#  Command-line interface                                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent -----------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)

    # ``agent_result`` is a ToolCallingAgentResult; obtain the final string
    final_answer: str = str(getattr(agent_result, "output", agent_result)).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": getattr(agent_result, "messages", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
