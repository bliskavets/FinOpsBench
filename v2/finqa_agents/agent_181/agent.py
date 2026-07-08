import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – the harness MUST provide smolagents
    raise ImportError(
        "The 'smolagents' package is required but not available in the runtime."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (already tested in tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after potential sys-path tweaks
    get_company_id,
    list_metric_types,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
    get_company_sector,  # benign distractor
)

###############################################################################
# TOOL WRAPPERS – exposed to the LLM
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the internal identifier for *company_name*.

    Args:
        company_name: The exact company name as it appears in disclosures
            (case-insensitive match).

    Returns:
        The ``company_id`` that the database uses for the specified company.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_types_tool(company_id: int) -> List[str]:  # type: ignore
    """List all metric types that exist for a company.

    Args:
        company_id: The numeric identifier obtained from
            ``get_company_id_tool``.

    Returns:
        A list of metric-type strings such as ``["indexed_total_return", "price"]``.
    """

    return list_metric_types(company_id)


@_make_tool
def get_metric_value_tool(company_id: int, metric_type: str, label: str) -> float:  # noqa: D401,E501
    """Fetch the numeric value for a given metric.

    Args:
        company_id: The numeric identifier for the company.
        metric_type: The metric to retrieve (e.g. ``"indexed_total_return"``).
        label: Disclosure label such as ``"12/15"``.

    Returns:
        The requested metric value as a float.
    """

    return get_metric_value(company_id, metric_type, label)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:  # noqa: D401,E501
    """Compute percentage change between *start_value* and *end_value*.

    Args:
        start_value: The beginning numeric value.
        end_value:   The ending numeric value.

    Returns:
        The percentage change expressed as a float (e.g. ``24.7`` means 24.7 %).
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format *value* as a percentage string.

    Args:
        value:     Numeric percentage value (e.g. ``24.678``).
        decimals:  Number of decimal places to keep (default ``1``).

    Returns:
        A human-readable percentage string such as ``"24.7%"``.
    """

    return format_percentage(value, decimals)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:  # noqa: D401
    """Return the reported sector for *company_name* (mostly a distractor).

    Args:
        company_name: Exact company name (case-insensitive).

    Returns:
        The sector/industry string stored in the database.
    """

    return get_company_sector(company_name)


TOOLS = [
    get_company_id_tool,
    list_metric_types_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_company_sector_tool,  # intentionally included as a harmless distraction
]

###############################################################################
# Agent factory helper
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:  # type: ignore
    """Instantiate a *smolagents* ToolCallingAgent wired with our tools and LLM."""

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=10,
        verbosity_level=20,  # richer trace for the grader
        return_full_result=True,
    )

###############################################################################
# Helper for JSON serialisation of the verbose trace
###############################################################################

def _json_serialisable(obj: Any) -> Any:  # noqa: ANN401 – generic helper
    """Best-effort conversion so that *obj* can be serialised with ``json.dumps``."""

    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()  # type: ignore[attr-defined]
        except Exception:
            pass

    try:
        return vars(obj)
    except Exception:
        return str(obj)

###############################################################################
# CLI ENTRY-POINT
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent for the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool usage",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist short answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose artefacts
    verbose_payload = {
        "output": final_answer,
        "messages": [_json_serialisable(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=_json_serialisable))


if __name__ == "__main__":
    main()
