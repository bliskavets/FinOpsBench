import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in eval runtime
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers backed by our augmented SQLite finance DB           
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id as _get_company_id,
    list_available_years as _list_available_years,
    get_report_id as _get_report_id,
    discover_segment_codes as _discover_segment_codes,
    get_segment_revenue as _get_segment_revenue,
    get_segment_expenses as _get_segment_expenses,        # decoy
    list_segments_in_report as _list_segments_in_report,  # decoy
)

###############################################################################
#                                 🔧 TOOLS 🔧                                 #
###############################################################################

@make_tool
def get_company_id(name_substring: str) -> int:
    """Return the *company_id* whose name contains ``name_substring``.

    Args:
        name_substring: A case-insensitive substring of the company name, e.g. "ABC".

    Returns:
        The numeric internal identifier (*company_id*) that other tools require.
    """
    return _get_company_id(name_substring)


@make_tool
def list_available_years(company_id: int) -> List[int]:
    """List all fiscal years for which the specified company has a report.

    Args:
        company_id: The numeric identifier returned by ``get_company_id``.

    Returns:
        A sorted list of fiscal years (e.g. ``[2010, 2011, 2012]``).
    """
    return _list_available_years(company_id)


@make_tool
def get_report_id(company_id: int, year: int) -> int:
    """Return the *report_id* for ``company_id`` in the given ``year``.

    Args:
        company_id: Numeric identifier of the company.
        year: Fiscal year of interest (e.g. ``2012``).

    Returns:
        The internal ``report_id`` that uniquely identifies that annual report.
    """
    return _get_report_id(company_id, year)


@make_tool
def discover_segment_codes() -> List[str]:
    """Retrieve all canonical business-segment codes present in the database.

    Returns:
        A list of segment codes (e.g. ``["e&p", "ig", "total", ...]``).
    """
    return _discover_segment_codes()


@make_tool
def get_segment_revenue(report_id: int, segment_code: str) -> float:
    """Return the revenue figure for a segment within a specific report.

    Args:
        report_id: The identifier obtained via ``get_report_id``.
        segment_code: The canonical segment code such as ``"e&p"`` or ``"total"``.

    Returns:
        Revenue in **millions of USD** for that segment and report.
    """
    return _get_segment_revenue(report_id, segment_code)


# ---------------------------------------------------------------------------
#            Decoy / supplementary tools – not required for correct answer
# ---------------------------------------------------------------------------

@make_tool
def get_segment_expenses(report_id: int, segment_code: str) -> float:
    """Return *expenses* for a segment (DEC0Y – not needed for the main task).

    Args:
        report_id: Identifier of the annual report.
        segment_code: Canonical segment code.

    Returns:
        Expenses in millions of USD for that segment/report combination.
    """
    return _get_segment_expenses(report_id, segment_code)


@make_tool
def list_segments_in_report(report_id: int) -> List[str]:
    """List all segment codes that appear in *any* metric for a report (decoy).

    Args:
        report_id: Identifier of the annual report.

    Returns:
        A sorted list of segment codes found in that report.
    """
    return _list_segments_in_report(report_id)


# ---------------------------------------------------------------------------
# 🧠  BUILD THE TOOL-CALLING AGENT                                            
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired to the finance-domain tools.

    Args:
        model_name: Chat-model to use (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the OpenAI-compatible backend.
        api_base: Optional alternative base URL for the backend.

    Returns:
        A configured ``ToolCallingAgent`` ready to answer the question.
    """

    tools = [
        get_company_id,
        list_available_years,
        get_report_id,
        discover_segment_codes,
        get_segment_revenue,
        # decoys
        get_segment_expenses,
        list_segments_in_report,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Helper to make agent_result JSON-serialisable no matter the return type     
# ---------------------------------------------------------------------------

def _serialise(obj: Any):
    """Best-effort conversion of *obj* into something JSON-serialisable."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_serialise(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    if hasattr(obj, "dict"):
        try:
            return _serialise(obj.dict())
        except Exception:  # pragma: no cover
            pass
    return str(obj)


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT                                                            
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM-powered agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Extract the short (final) answer regardless of return type
    if isinstance(agent_result, dict):
        final_answer = str(agent_result.get("output", "")).strip()
    else:
        final_answer = str(getattr(agent_result, "output", "")).strip()

    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose reasoning / tool calls for debugging
    verbose_payload = _serialise(agent_result)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
