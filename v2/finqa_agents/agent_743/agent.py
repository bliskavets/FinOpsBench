import argparse
import json
import sys
from pathlib import Path
from typing import Optional, List, Any

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in the eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_aliases,
    get_index_id_from_alias,
    get_canonical_name,
    get_years_for_index_id,
    get_yearly_value,
    get_quarterly_value,
    list_indices_by_category,
)

# Reference implementation (used when --model_name dummy)
from correct_plan_augmented import compute_ratio

###############################################################################
# Tool wrappers – these are the *public* tools exposed to the LLM.  Each
# wrapper must have a fully-specified Google-style docstring so that the
# smolagents library can auto-generate the JSON schema that underpins the tool
# calling protocol.
###############################################################################


@make_tool
def list_all_aliases_tool() -> List[str]:
    """Return every alias string recognised for any market index.

    Returns:
        List[str]: Alphabetically-sorted list of all alias strings known to the
        system.
    """

    return list_all_aliases()


@make_tool
def get_index_id_from_alias_tool(alias: str) -> Optional[int]:
    """Resolve a human-friendly alias to its internal numeric identifier.

    Args:
        alias (str): A free-text index name such as "KBW Bank Index".

    Returns:
        Optional[int]: The numeric *index_id* used internally, or ``None`` if
        the alias is unknown.
    """

    return get_index_id_from_alias(alias)


@make_tool
def get_canonical_name_tool(index_id: int) -> str:
    """Return the canonical database identifier for an index.

    Args:
        index_id (int): Internal numeric identifier for the index.

    Returns:
        str: Canonical name (e.g. "kbw_bank_index").
    """

    return get_canonical_name(index_id)


@make_tool
def get_years_for_index_id_tool(index_id: int) -> List[int]:
    """List the calendar years for which yearly performance data exists.

    Args:
        index_id (int): Internal numeric identifier for the index.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return get_years_for_index_id(index_id)


@make_tool
def get_yearly_value_tool(index_id: int, year: int) -> float:
    """Return the cumulative-return value for a given year.

    Args:
        index_id (int): Internal numeric identifier for the index.
        year (int): Calendar year (e.g. ``2015``).

    Returns:
        float: The cumulative total-return figure (base year 2012 = 100).
    """

    return get_yearly_value(index_id, year)


@make_tool
def get_quarterly_value_tool(index_id: int, year: int, quarter: int) -> float:
    """Return the quarterly performance figure (mostly a distraction).

    Args:
        index_id (int): Internal numeric identifier for the index.
        year (int): Calendar year.
        quarter (int): Quarter number (1–4).

    Returns:
        float: Quarterly return value.
    """

    return get_quarterly_value(index_id, year, quarter)


@make_tool
def list_indices_by_category_tool(category: str) -> List[List[Any]]:
    """Return indices that belong to a specific category (noise helper).

    Args:
        category (str): Category label such as "financial" or "broad_market".

    Returns:
        List[Tuple[int,str]]: List of (index_id, canonical_name) tuples.
    """

    return list_indices_by_category(category)


###############################################################################
# Agent construction helper
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our wrappers.

    Args:
        model_name (str): Chat-model identifier understood by *smolagents*.
        api_key (Optional[str]): OpenAI key (or equivalent backend key).
        api_base (Optional[str]): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    tools = [
        list_all_aliases_tool,
        get_index_id_from_alias_tool,
        get_canonical_name_tool,
        get_years_for_index_id_tool,
        get_yearly_value_tool,
        get_quarterly_value_tool,  # distraction but part of interface
        list_indices_by_category_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the KBW/S&P-Financial ratio agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.  Special value 'dummy' executes reference logic instead of an API call.")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Offline fallback – deterministic answer without invoking an LLM
    if args.model_name.lower() == "dummy":
        answer = compute_ratio()
        verbose_payload = {
            "mode": "dummy",
            "answer": answer,
            "reasoning": "Bypassed LLM; used deterministic reference implementation.",
        }
    else:
        # 1️⃣  Load system prompt
        system_prompt = Path(args.system_prompt_file).read_text()

        # 2️⃣  Build & run tool-calling agent
        agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent_result = agent.run(system_prompt)
        answer = agent_result.output.strip()

        # Prepare serialisable verbose trace
        verbose_payload = {
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
            "answer": answer,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    # Ensure UTF-8 stdout for environments such as Windows where the default
    # encoding can be cp1252 (only relevant when the script is run directly)
    if sys.stdout.encoding != "utf-8":  # pragma: no cover
        sys.stdout.reconfigure(encoding="utf-8")
    main()