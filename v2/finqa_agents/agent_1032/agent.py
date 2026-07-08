import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents – core library for LLM-with-tools orchestration
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation env will provide it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_tier1_common_components,
    get_capital_component_amount,
    get_ratio,
    get_minimum_regulatory_ratio,
    get_rwa,
    list_available_years,
    get_total_capital_ratio,
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose the above functions as *smolagents* tools.
# Each wrapper **must have a docstring that explicitly documents every
# argument**, otherwise smolagents cannot derive a JSON schema.
# ---------------------------------------------------------------------------

@make_tool
def list_tier1_common_components_tool(year: int) -> List[Tuple[str, int]]:
    """Return all capital components that feed Tier-1 Common equity.

    Args:
        year (int): Fiscal year for which to retrieve the data (e.g., 2013).

    Returns:
        List[Tuple[str, int]]: A list of tuples ``(component_name, amount_mn)``
        where *amount_mn* is expressed in **millions** of USD. Negative values
        indicate deductions.
    """
    return list_tier1_common_components(year)


@make_tool
def get_capital_component_amount_tool(year: int, component_name: str) -> int:
    """Return the amount of a single Tier-1 capital component.

    Args:
        year (int): Fiscal year (e.g., 2013).
        component_name (str): Exact component identifier as stored in the DB
            (e.g., ``"AOCI_Adjustment"``).

    Returns:
        int: The component amount in **millions** of USD. A negative number
        represents a deduction.
    """
    return get_capital_component_amount(year, component_name)


@make_tool
def get_ratio_tool(year: int, approach: str, ratio_type: str) -> float:
    """Return a regulatory capital ratio.

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach string, such as
            ``"Basel3_Standardised"`` or ``"Basel3_Advanced"``.
        ratio_type (str): Type of ratio, e.g., ``"Tier1Common"`` or
            ``"TotalCapital"``.

    Returns:
        float: The ratio expressed in **percent** (e.g., 9.4).
    """
    return get_ratio(year, approach, ratio_type)


@make_tool
def get_minimum_regulatory_ratio_tool(ratio_type: str) -> float:
    """Return the Basel III “well-capitalised” minimum ratio.

    Args:
        ratio_type (str): Ratio type for which the minimum is requested, e.g.,
            ``"Tier1Common"``.

    Returns:
        float: The minimum required ratio in **percent** (e.g., 6.5).
    """
    return get_minimum_regulatory_ratio(ratio_type)


@make_tool
def get_rwa_tool(year: int, approach: str) -> int:
    """Return risk-weighted assets (decoy information).

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach, e.g., ``"Basel3_Advanced"``.

    Returns:
        int: Risk-weighted assets in **millions** of USD.
    """
    return get_rwa(year, approach)


@make_tool
def list_available_years_tool() -> List[int]:
    """List fiscal years for which capital data exist.

    Returns:
        List[int]: Sorted list of fiscal years, ascending.
    """
    return list_available_years()


@make_tool
def get_total_capital_ratio_tool(year: int, approach: str) -> float:
    """Return the Total Capital ratio (mainly a distractor).

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach, e.g., ``"Basel3_Standardised"``.

    Returns:
        float: Total Capital ratio expressed in **percent**.
    """
    return get_total_capital_ratio(year, approach)


# ---------------------------------------------------------------------------
# Helper – build a *ToolCallingAgent* wired to the above tools.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents *ToolCallingAgent*.

    Args:
        model_name (str): Identifier of the chat-model, e.g., ``"gpt-3.5-turbo"``.
        api_key (Optional[str]): API key for the OpenAI endpoint (can also be
            supplied via environment variable).
        api_base (Optional[str]): Alternative base URL (for Azure/OAI proxy etc.).

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_registry = [
        list_tier1_common_components_tool,
        get_capital_component_amount_tool,
        get_ratio_tool,
        get_minimum_regulatory_ratio_tool,
        get_rwa_tool,
        list_available_years_tool,
        get_total_capital_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,           # safety guard – prevent infinite loops
        verbosity_level=20,     # include reasoning/tool calls in result object
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative style is fine
    """Execute the LLM agent on the supplied system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the Basel III QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent’s *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
