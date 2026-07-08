import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – wrap the *augmented* reserve-analysis tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    list_categories,
    get_reserve_volume,
    get_pud_percentage,
    get_total_pud,
    get_reserve_movements,
)

###############################################################################
#  smolagents tool wrappers – each has a fully-specified Google-style docstring
###############################################################################


@_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographic regions tracked in the database.

    Returns:
        List[str]: Region names (e.g., ["US", "Canada", "International"]).
    """

    return list_regions()


@_tool
def list_categories_tool() -> List[str]:
    """Return the reserve *categories* available in the database.

    Returns:
        List[str]: Reserve categories such as ["PUD", "PD", "TOTAL"].
    """

    return list_categories()


@_tool
def get_reserve_volume_tool(year: int, region: str, category: str) -> float:
    """Fetch the reserve *volume* for a given (year, region, category).

    Args:
        year (int): Fiscal year (e.g., 2015).
        region (str): Region name exactly as stored (e.g., "US").
        category (str): Reserve category (e.g., "PUD", "PD", "TOTAL").

    Returns:
        float: Reserve volume in millions of barrels of oil equivalent (MMBOE).
    """

    return get_reserve_volume(year, region, category)


@_tool
def get_pud_percentage_tool(year: int) -> float:
    """Return the percentage that PUD represents of *total* proved reserves.

    Args:
        year (int): Fiscal year (e.g., 2015).

    Returns:
        float: Percentage value, e.g. `17.0` for 17 %.
    """

    return get_pud_percentage(year)


@_tool
def get_total_pud_tool(year: int) -> float:
    """Return the company-wide PUD reserve volume for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Consolidated PUD volume (MMBOE).
    """

    return get_total_pud(year)


@_tool
def get_reserve_movements_tool(year: int, region: str) -> Dict[str, float]:
    """Return the reconciliation of PUD *movements* for a region in *year*.

    This function is **not required** for the optimal solution but is exposed
    to add search depth for the agent.

    Args:
        year (int): Fiscal year (e.g., 2015).
        region (str): Region name (e.g., "US").

    Returns:
        Dict[str, float]: Mapping from movement label to volume shift.
    """

    return get_reserve_movements(year, region)


###############################################################################
#  Helper – construct the agent wired to our toolset
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat model ID (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key (or equivalent provider key).
        api_base (Optional[str]): Optional custom inference endpoint.

    Returns:
        ToolCallingAgent: The configured agent ready for `.run()`.
    """

    tools = [
        list_regions_tool,
        list_categories_tool,
        get_reserve_volume_tool,
        get_pud_percentage_tool,
        get_total_pud_tool,
        get_reserve_movements_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#  CLI entry-point
###############################################################################

def _serialize_run_result(run_result: Any) -> str:
    """Convert *run_result* from smolagents to a JSON string for debugging."""

    # Prefer built-in serialisers if available
    for attr in ("json", "model_dump_json", "dict", "model_dump"):
        if hasattr(run_result, attr):
            try:
                data = getattr(run_result, attr)() if callable(getattr(run_result, attr)) else getattr(run_result, attr)
                return data if isinstance(data, str) else json.dumps(data, indent=2)
            except Exception:  # pragma: no cover – fall back
                pass
    # Fallback – generic serialisation
    try:
        return json.dumps(run_result.__dict__, default=str, indent=2)
    except Exception:
        return json.dumps(str(run_result))


def main() -> None:
    parser = argparse.ArgumentParser(description="Devon Energy reserves QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="File to store the agent's verbose trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(run_result.output).strip())
    Path(args.output_verbose).write_text(_serialize_run_result(run_result))


if __name__ == "__main__":
    main()
