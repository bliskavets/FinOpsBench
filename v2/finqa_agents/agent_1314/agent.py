import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented toolbox) -------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_disclosure_document_ids,
    get_inventory_note_ids,
    list_metrics_in_note,
    get_metric_amount,
    calculate_percentage_change,
    list_all_metric_names,
    get_commodity_cost_estimate,
    get_excess_current_over_lifo,
)

# =============================================================================
#                            LLM-Facing Tool Wrappers
# =============================================================================


@_tool
def list_disclosure_document_ids_tool(year: int, doc_type: Optional[str] = None) -> List[int]:
    """Return IDs of disclosure documents for the specified fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. 2009).
        doc_type: Optional regulator document type filter such as "10-K".

    Returns:
        A list of integer IDs corresponding to disclosure_documents rows.
    """

    return list_disclosure_document_ids(year, doc_type)


@_tool
def get_inventory_note_ids_tool(document_id: int) -> List[int]:
    """Return the inventory-note IDs linked to a disclosure document.

    Args:
        document_id: Primary-key value from the disclosure_documents table.

    Returns:
        A list of note IDs (integers) associated with inventory disclosures.
    """

    return get_inventory_note_ids(document_id)


@_tool
def list_metrics_in_note_tool(note_id: int) -> List[str]:
    """List distinct metric names that appear within a given note.

    Args:
        note_id: Primary-key value from the inventory_notes table.

    Returns:
        A list of metric name strings.
    """

    return list_metrics_in_note(note_id)


@_tool
def get_metric_amount_tool(note_id: int, metric_name: str) -> float:
    """Fetch the numeric amount (in millions of USD) for a metric in a note.

    Args:
        note_id: ID of the inventory note containing the disclosure.
        metric_name: Name of the metric to retrieve (e.g. "excess_current_over_lifo").

    Returns:
        The metric amount as a floating-point number (millions of USD).
    """

    return get_metric_amount(note_id, metric_name)


@_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer year's amount.
        old_value: The older year's amount.

    Returns:
        A string such as "720%" representing the rounded percentage change.
    """

    return calculate_percentage_change(new_value, old_value)


@_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every unique metric name present in the database.

    Returns:
        A sorted list of metric names (mostly for exploration / distraction).
    """

    return list_all_metric_names()


@_tool
def get_commodity_cost_estimate_tool(year: int, commodity: str) -> Optional[float]:
    """Retrieve the estimated commodity-cost inflation (distractor information).

    Args:
        year: Fiscal year.
        commodity: Commodity name (e.g. "resin").

    Returns:
        The estimated percentage increase or ``None`` if not available.
    """

    return get_commodity_cost_estimate(year, commodity)


@_tool
def get_excess_current_over_lifo_tool(year: int) -> float:
    """Convenience wrapper to directly obtain the “excess of current cost over LIFO cost”.

    Args:
        year: Fiscal year for which the metric is requested.

    Returns:
        Amount in millions of USD.
    """

    return get_excess_current_over_lifo(year)


# The toolbox the agent can invoke ------------------------------------------------
ALL_TOOLS = [
    list_disclosure_document_ids_tool,
    get_inventory_note_ids_tool,
    list_metrics_in_note_tool,
    get_metric_amount_tool,
    calculate_percentage_change_tool,
    list_all_metric_names_tool,
    get_commodity_cost_estimate_tool,
    get_excess_current_over_lifo_tool,
]

# =============================================================================
#                              Agent Factory
# =============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our toolbox.

    Args:
        model_name: Identifier for the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: OpenAI API key (optional if set in env var).
        api_base: Alternative OpenAI-compatible base URL, if any.

    Returns:
        A configured ToolCallingAgent ready for inference.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture chain-of-thought & tool I/O
        return_full_result=True,
    )


# =============================================================================
#                            Command-line Interface
# =============================================================================

def main() -> None:  # noqa: D401
    """Run the agent on the given system prompt and save both plain and verbose outputs."""

    parser = argparse.ArgumentParser("Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL if applicable")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ----------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent -----------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()