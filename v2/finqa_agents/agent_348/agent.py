import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_ids,
    list_available_metrics,
    get_metric_id,
    get_metric_amount,
    list_years_with_statement_type,
    calculate_absolute_percentage_change,
)

# ---------------------------------------------------------------------------
# Wrap low-level Python callables into *smolagents* Tool objects
# ---------------------------------------------------------------------------


@make_tool
def list_statement_ids_tool(year: int, statement_type: str = "income") -> List[int]:
    """Return statement IDs for a given year and statement type.

    Args:
        year (int): Fiscal year of interest (e.g., 2011).
        statement_type (str, optional): Category of financial statement to look up
            (e.g., ``"income"``, ``"balance"``). Defaults to ``"income"``.

    Returns:
        List[int]: A (possibly empty) list of integer IDs present in the
            ``financial_statements`` table for the specified criteria.
    """
    return list_statement_ids(year, statement_type)


@make_tool
def list_available_metrics_tool() -> List[str]:
    """List **all** metric names stored in the database.

    Returns:
        List[str]: Sorted list of metric name strings (noise included).
    """
    return list_available_metrics()


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable metric name to its internal numeric ID.

    Args:
        metric_name (str): Metric label such as ``"net_revenue"``.

    Returns:
        int: The corresponding ``metric_id`` from the ``metrics`` table.
    """
    return get_metric_id(metric_name)


@make_tool
def get_metric_amount_tool(statement_id: int, metric_id: int) -> float:
    """Retrieve the amount (in millions USD) for a given metric on a statement.

    Args:
        statement_id (int): Primary key from ``financial_statements``.
        metric_id (int): Primary key from ``metrics``.

    Returns:
        float: Monetary amount expressed in *millions* of USD.
    """
    return get_metric_amount(statement_id, metric_id)


@make_tool
def list_years_with_statement_type_tool(statement_type: str = "income") -> List[int]:
    """Return fiscal years that contain at least one statement of *statement_type*.

    Args:
        statement_type (str, optional): Type of statement to search for. Defaults
            to ``"income"``.

    Returns:
        List[int]: Sorted list of qualifying years.
    """
    return list_years_with_statement_type(statement_type)


@make_tool
def calculate_absolute_percentage_change_tool(start_amount: float, end_amount: float) -> float:
    """Compute the absolute percentage change between two numeric amounts.

    Args:
        start_amount (float): Base value from which change is measured.
        end_amount (float): New value after change.

    Returns:
        float: Absolute percentage change; e.g. ``15.1`` means *15.1 %*.
    """
    return calculate_absolute_percentage_change(start_amount, end_amount)


# ---------------------------------------------------------------------------
# Helper to assemble an LLM + tools into a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a configured *ToolCallingAgent* bound to our tools."""

    tool_objects = [
        list_statement_ids_tool,
        list_available_metrics_tool,
        get_metric_id_tool,
        get_metric_amount_tool,
        list_years_with_statement_type_tool,
        calculate_absolute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # safeguard against infinite loops
        verbosity_level=0,  # keep stdout clean; reasoning saved separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument("--output", required=True, help="Path to write the agent's answer")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file to store reasoning & tool calls"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise verbose trace (messages may include Pydantic objects → convert to dict)
    messages_serialised = []
    for m in result.messages:
        try:
            messages_serialised.append(m.model_dump())  # type: ignore[attr-defined]
        except AttributeError:
            messages_serialised.append(str(m))

    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
