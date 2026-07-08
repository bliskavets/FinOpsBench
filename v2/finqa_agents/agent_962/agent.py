import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# 3rd-party dependency ------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra installs smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# Domain-specific raw functions ----------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_transaction_type_id,
    get_annual_metric_amount,
    list_available_transaction_types,
    get_quarterly_metric,
    get_siv_summary,
)

# ---------------------------------------------------------------------------------------
# 🛠️  Wrap each raw callable with @tool so that smolagents can discover JSON schemas
# ---------------------------------------------------------------------------------------


@_make_tool
def get_year_id_tool(calendar_year: int) -> Optional[int]:
    """Return the internal surrogate key (*year_id*) for a calendar year.

    Args:
        calendar_year: Four-digit calendar year (e.g. 2008).

    Returns:
        The corresponding *year_id* used in the warehouse, or ``None`` if the
        year is not present.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_transaction_type_id_tool(type_name: str) -> Optional[int]:
    """Translate a human-readable metric label to its internal *type_id*.

    Args:
        type_name: Exact metric label, e.g. "proceeds from new securitizations".

    Returns:
        Internal *type_id* for the metric, or ``None`` if not found.
    """
    return get_transaction_type_id(type_name)


@_make_tool
def get_annual_metric_amount_tool(year_id: int, type_id: int) -> Optional[float]:
    """Fetch the annual amount (in billions) for a given (year, metric) pair.

    Args:
        year_id: Surrogate key obtained via ``get_year_id``.
        type_id: Surrogate key obtained via ``get_transaction_type_id``.

    Returns:
        Amount in billions, or ``None`` if the row does not exist.
    """
    return get_annual_metric_amount(year_id, type_id)


# --------------------------- supplementary / distraction tools --------------------------


@_make_tool
def list_available_transaction_types_tool() -> List[str]:
    """List every metric label present in the data warehouse.

    Returns:
        Alphabetically-sorted list of metric labels.
    """
    return list_available_transaction_types()


@_make_tool
def get_quarterly_metric_tool(year: int, quarter: int, type_name: str) -> Optional[float]:
    """Return the quarterly amount (in billions) for a metric.

    Primarily a distraction; the task can be solved with annual data alone.

    Args:
        year: Calendar year (e.g. 2008).
        quarter: Quarter number (1–4).
        type_name: Metric label.

    Returns:
        Quarterly amount in billions, or ``None`` if not found.
    """
    return get_quarterly_metric(year, quarter, type_name)


@_make_tool
def get_siv_summary_tool(siv_id: int) -> Optional[Tuple[float, float]]:
    """Return outstanding senior and junior debt for a Structured Investment Vehicle.

    Args:
        siv_id: Primary-key id of the SIV.

    Returns:
        Tuple ``(senior_debt_billion, junior_notes_billion)`` or ``None``.
    """
    return get_siv_summary(siv_id)


# ---------------------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent for the task."""

    toolset = [
        get_year_id_tool,
        get_transaction_type_id_tool,
        get_annual_metric_amount_tool,
        # ---- distractions -------------------------------------------------
        list_available_transaction_types_tool,
        get_quarterly_metric_tool,
        get_siv_summary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,          # generous but finite budget
        return_full_result=True,
        verbosity_level=20,    # include reasoning in verbose artefact
    )
    return agent


# ---------------------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------------------

def main() -> None:
    """Run the agent with a system prompt and persist plain & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt txt file")
    parser.add_argument("--output", required=True, help="Path to file with agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base url")
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip() if isinstance(result.output, str) else str(result.output)

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
