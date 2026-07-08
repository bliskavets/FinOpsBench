import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ────────────────────────────────────────────────────────────────────────────────
# External dependency – smolagents
# ────────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – will be available in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ────────────────────────────────────────────────────────────────────────────────
# Domain-specific helper functions (our augmented toolset)
# ────────────────────────────────────────────────────────────────────────────────
from tools_augmented import (
    list_fiscal_years,
    list_property_types_for_year,
    get_num_properties,
    get_net_operating_income,
    get_percentage_noi,
    get_property_snapshot,
)

# ╭──────────────────────────────────────────────────────────────────────────╮
# │ 1.  Wrap each helper in a smolagents *Tool*                             │
# ╰──────────────────────────────────────────────────────────────────────────╯

@make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year for which portfolio data exist.

    Returns:
        List[int]: A list of fiscal years sorted in ascending order.
    """
    return list_fiscal_years()


@make_tool
def list_property_types_for_year_tool(fiscal_year: int) -> List[str]:
    """Return the property categories present in *fiscal_year*.

    Args:
        fiscal_year (int): The fiscal year for which the caller wants to know
            the recognised property categories.

    Returns:
        List[str]: A list of property-type names (lower-cased) for the given
            year.
    """
    return list_property_types_for_year(fiscal_year)


@make_tool
def get_num_properties_tool(fiscal_year: int, property_type: str) -> int:
    """Return number of properties for *property_type* in *fiscal_year*.

    Args:
        fiscal_year (int): Fiscal year of interest.
        property_type (str): Name of the property category whose count is
            requested.

    Returns:
        int: The number of properties that belong to the specified category in
            the given year.
    """
    return get_num_properties(fiscal_year, property_type)


# The following three helpers are *not required* for the optimal solution but
# are exposed to enrich the action space and make the environment less trivial.

@make_tool
def get_net_operating_income_tool(fiscal_year: int, property_type: str) -> float:
    """Return the net operating income (NOI) for the slice.

    Args:
        fiscal_year (int): Fiscal year of interest.
        property_type (str): Property category.

    Returns:
        float: NOI in **thousands** of U.S. dollars.
    """
    return get_net_operating_income(fiscal_year, property_type)


@make_tool
def get_percentage_noi_tool(fiscal_year: int, property_type: str) -> float:
    """Return the percentage share of NOI for the slice.

    Args:
        fiscal_year (int): Fiscal year of interest.
        property_type (str): Property category.

    Returns:
        float: Share of total NOI (percentage) represented by the slice.
    """
    return get_percentage_noi(fiscal_year, property_type)


@make_tool
def get_property_snapshot_tool(fiscal_year: int, property_type: str) -> Dict[str, Any]:
    """Return a dictionary with all numeric stats for the slice.

    Args:
        fiscal_year (int): Fiscal year of interest.
        property_type (str): Property category.

    Returns:
        Dict[str, Any]: Dictionary with keys ``num_properties``,
            ``net_operating_income`` (USD thousands) and ``percentage_noi``.
    """
    return get_property_snapshot(fiscal_year, property_type)


# ╭──────────────────────────────────────────────────────────────────────────╮
# │ 2.  Helper: build a ToolCallingAgent                                    │
# ╰──────────────────────────────────────────────────────────────────────────╯

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our toolset.

    Args:
        model_name (str): HuggingFace/OpenAI chat-model identifier.
        api_key (Optional[str]): API key for the model backend (if required).
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objects: List[Tool] = [
        list_fiscal_years_tool,
        list_property_types_for_year_tool,
        get_num_properties_tool,
        get_net_operating_income_tool,
        get_percentage_noi_tool,
        get_property_snapshot_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # more than enough for this task
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ╭──────────────────────────────────────────────────────────────────────────╮
# │ 3.  CLI entry-point                                                     │
# ╰──────────────────────────────────────────────────────────────────────────╯

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the LLM agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser("Run the Welltower portfolio QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt.
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent.
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs.
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
