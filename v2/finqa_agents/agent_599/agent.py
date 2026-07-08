import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the evaluation "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_discontinued_segments,
    get_segment_id_by_name,
    get_segment_net_sales,
    get_segment_operating_income,
    compute_return_on_sales,
    get_segment_assets,
    list_all_segments,
    compute_percentage,
)

###############################################################################
# 1.  Thin wrappers around the low-level functions so the agent can call them
###############################################################################


@_tool
def list_discontinued_segments_tool() -> List[Tuple[int, str]]:
    """Return every business segment that is flagged as *discontinued*.

    Returns
    -------
    List[Tuple[int, str]]
        A list of ``(segment_id, segment_name)`` pairs.
    """

    return list_discontinued_segments()


@_tool
def get_segment_id_by_name_tool(name: str) -> int:
    """Translate a human-readable *segment name* to its internal identifier.

    Args:
        name: The segment name (e.g., ``"Glass"``).

    Returns
    -------
    int
        The internal ``segment_id`` corresponding to *name*.
    """

    return get_segment_id_by_name(name)


@_tool
def get_segment_net_sales_tool(segment_id: int, year: int) -> float:
    """Return *net sales* for a segment and fiscal year.

    Args:
        segment_id: Internal identifier of the business segment.
        year: Fiscal year (e.g., ``2017``).

    Returns
    -------
    float
        Net sales expressed in **millions of USD**.
    """

    return get_segment_net_sales(segment_id, year)


@_tool
def get_segment_operating_income_tool(segment_id: int, year: int) -> float:
    """Return *operating income* for a segment and fiscal year.

    Args:
        segment_id: Internal identifier of the business segment.
        year: Fiscal year (e.g., ``2017``).

    Returns
    -------
    float
        Operating income expressed in **millions of USD**.
    """

    return get_segment_operating_income(segment_id, year)


@_tool
def compute_return_on_sales_tool(operating_income: float, net_sales: float, precision: int = 1) -> str:
    """Convert *operating_income* and *net_sales* into a ROS percentage string.

    Args:
        operating_income: Operating income (*millions USD*).
        net_sales: Net sales (*millions USD*).
        precision: Number of decimal places to include in the result (default = 1).

    Returns
    -------
    str
        Formatted percentage such as ``"13.8%"``.
    """

    return compute_return_on_sales(operating_income, net_sales, precision)

###############################################################################
#  🔻  Distractor tools – not required for the optimal plan but exposed anyway
###############################################################################


@_tool
def get_segment_assets_tool(segment_id: int, year: int) -> float:
    """Return *total assets* for a segment and year (distractor).

    Args:
        segment_id: Internal segment identifier.
        year: Fiscal year.

    Returns
    -------
    float
        Total assets in millions of USD.
    """

    return get_segment_assets(segment_id, year)


@_tool
def list_all_segments_tool() -> List[Dict[str, Any]]:
    """Return metadata dictionaries for **all** business segments.

    Returns
    -------
    List[Dict[str, Any]]
        Each dict includes keys like ``segment_id``, ``segment_name``, etc.
    """

    return list_all_segments()


@_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> str:
    """Generic helper to compute a percentage (distractor).

    Args:
        numerator: The numerator for the percentage calculation.
        denominator: The denominator.
        precision: Decimal places to keep (default = 2).

    Returns
    -------
    str
        Formatted percentage string.
    """

    return compute_percentage(numerator, denominator, precision)

###############################################################################
# 2.  Helper to build the LLM-powered agent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Factory that wires our tool wrappers into a *ToolCallingAgent*."""

    tool_registry: List[Tool] = [
        list_discontinued_segments_tool,
        get_segment_id_by_name_tool,
        get_segment_net_sales_tool,
        get_segment_operating_income_tool,
        compute_return_on_sales_tool,
        # Distractors ↓
        get_segment_assets_tool,
        list_all_segments_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean during automated grading
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(agent_result.output.strip())

    # Convert embedded objects to JSON-serialisable structures
    verbose_payload = {
        "answer": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
