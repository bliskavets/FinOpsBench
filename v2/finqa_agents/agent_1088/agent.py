import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – handled by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from `tools_augmented.py`
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_subsidiaries,
    get_company_sector,
    get_company_generation_breakdown,
    get_company_total_capacity,
    get_total_capacity_for_parent,
    list_companies_by_sector,
)

###############################################################################
#  Wrap each helper with @tool so that the LLM can invoke them                #
###############################################################################


@_make_tool
def list_companies_tool(parent_only: bool = False) -> List[str]:
    """Return company names that exist in the database.

    Args:
        parent_only (bool, optional):
            When *False* (default) – every company name in the database is
            returned.  When *True* – only *parent* company names that have at
            least one subsidiary are returned.

    Returns:
        List[str]:  A list of company names.
    """
    return list_companies(parent_only=parent_only)


@_make_tool
def list_subsidiaries_tool(parent_name: str) -> List[str]:
    """Return subsidiaries whose recorded *parent_name* matches the input.

    Args:
        parent_name (str):  The **parent company** name (case-insensitive).

    Returns:
        List[str]:  Subsidiary company names belonging to *parent_name*.
    """
    return list_subsidiaries(parent_name)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the sector recorded for *company_name*.

    Args:
        company_name (str):  A company name (case-insensitive).

    Returns:
        str:  Sector value stored for the company (e.g. "utility").
    """
    return get_company_sector(company_name)


@_make_tool
def get_company_generation_breakdown_tool(company_name: str) -> List[Tuple[str, int]]:
    """Return the (fuel_type, capacity_mw) breakdown for *company_name*.

    Args:
        company_name (str):  Subsidiary company name.

    Returns:
        List[Tuple[str, int]]:  List of tuples (fuel_type, capacity_mw).
    """
    return get_company_generation_breakdown(company_name)


@_make_tool
def get_company_total_capacity_tool(company_name: str) -> int:
    """Return total dependable capacity for the specified company.

    Args:
        company_name (str):  Subsidiary company name.

    Returns:
        int:  Total dependable capacity (MW).
    """
    return get_company_total_capacity(company_name)


@_make_tool
def get_total_capacity_for_parent_tool(parent_name: str) -> int:
    """Return aggregate dependable capacity for *parent_name*.

    Args:
        parent_name (str):  Parent company name.

    Returns:
        int:  Aggregate capacity (MW) for all its subsidiaries.
    """
    return get_total_capacity_for_parent(parent_name)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """Return companies whose sector equals *sector*.

    Args:
        sector (str):  Sector to filter by (e.g. "utility").

    Returns:
        List[str]:  Company names that belong to the given sector.
    """
    return list_companies_by_sector(sector)

###############################################################################
#  Build ToolCallingAgent                                                    #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to the tools defined above.

    Args:
        model_name (str, optional):  Chat model ID. Defaults to "gpt-3.5-turbo-0613".
        api_key (str, optional):     OpenAI API key. If *None*, falls back to
                                     environment variable OPENAI_API_KEY.
        api_base (str, optional):    Alternative API base URL.

    Returns:
        ToolCallingAgent:  Configured agent instance.
    """

    tool_objects = [
        list_companies_tool,
        list_subsidiaries_tool,
        get_company_sector_tool,
        get_company_generation_breakdown_tool,
        get_company_total_capacity_tool,
        get_total_capacity_for_parent_tool,
        list_companies_by_sector_tool,
    ]

    api_key = api_key or os.getenv("OPENAI_API_KEY")
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # ensure tool-call traces are captured
        return_full_result=True,
    )
    return agent

###############################################################################
#  Helper for serialising verbose run results                                #
###############################################################################

def _serialize_verbose(result: Any) -> str:
    """Convert *result* (RunResult) into a JSON-serialisable string."""
    try:
        return json.dumps(result.__dict__, ensure_ascii=False, indent=2, default=str)
    except Exception:  # pragma: no cover – best-effort fallback
        return json.dumps({"output": getattr(result, "output", str(result))}, ensure_ascii=False, indent=2)

###############################################################################
#  CLI entry-point                                                           #
###############################################################################

def main() -> None:  # pragma: no cover
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the Entergy generation-capacity QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning/tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (falls back to env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for proxies / Azure)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    Path(args.output_verbose).write_text(_serialize_verbose(result))


if __name__ == "__main__":
    main()
