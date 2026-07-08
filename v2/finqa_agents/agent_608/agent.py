import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import is_dataclass, asdict

# ---------------------------------------------------------------------------
# smolagents / OpenAI interface ---------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents should be present in eval env
    raise ImportError(
        "The `smolagents` package is required for `agent.py`. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (import tools from the augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_programmes_for_company,
    list_period_labels_for_programme,
    get_programme_id,
    get_period_id,
    get_average_price,
    get_remaining_authorised_usd,
    calculate_possible_share_count,
    list_daily_transactions,
)

###############################################################################
#   ░█▀█░█▀▀░█░█░█▀▄░█░█░▀█▀░█▀█░█▀▀░█▀▄  –  TOOL WRAPPERS                   #
###############################################################################
#  Each wrapper provides a clear docstring so that smolagents can derive a JSON
#  schema automatically.
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all companies that have a repurchase programme.

    Returns:
        List[str]: Company names (e.g., ["Motorola", "Acme Corp"]).
    """
    return list_companies()


@_make_tool
def list_programmes_for_company_tool(company: str) -> List[Tuple[int, str]]:
    """List repurchase programmes for the specified company.

    Args:
        company (str): Exact company name as stored in the DB.

    Returns:
        List[Tuple[int, str]]: (programme_id, programme_name) pairs.
    """
    return list_programmes_for_company(company)


@_make_tool
def list_period_labels_for_programme_tool(programme_id: int) -> List[str]:
    """Return human-readable period labels for a programme.

    Args:
        programme_id (int): Internal id of the repurchase programme.

    Returns:
        List[str]: Period labels like "10/2/05 to 10/29/05".
    """
    return list_period_labels_for_programme(programme_id)


@_make_tool
def get_programme_id_tool(company: str, programme_name: str) -> Optional[int]:
    """Resolve (company, programme_name) → programme_id.

    Args:
        company (str): Company name.
        programme_name (str): Programme name.

    Returns:
        Optional[int]: Internal id or *None* if not found.
    """
    return get_programme_id(company, programme_name)


@_make_tool
def get_period_id_tool(label: str) -> Optional[int]:
    """Convert a period label into its internal id.

    Args:
        label (str): Period label.

    Returns:
        Optional[int]: Period id or *None*.
    """
    return get_period_id(label)


@_make_tool
def get_average_price_tool(period_id: int) -> float:
    """Fetch the average execution price for a period.

    Args:
        period_id (int): Internal period id.

    Returns:
        float: Average share price in USD.
    """
    return get_average_price(period_id)


@_make_tool
def get_remaining_authorised_usd_tool(period_id: int) -> float:
    """Return remaining authorised value (USD) for a period.

    Args:
        period_id (int): Internal period id.

    Returns:
        float: Remaining authorised amount in USD.
    """
    return get_remaining_authorised_usd(period_id)


@_make_tool
def calculate_possible_share_count_tool(max_value_usd: float, average_price_usd: float) -> int:
    """Compute how many shares could be bought given dollars & avg price.

    Args:
        max_value_usd (float): Dollars available for repurchases.
        average_price_usd (float): Average share price (USD).

    Returns:
        int: Approximate number of shares.
    """
    return calculate_possible_share_count(max_value_usd, average_price_usd)


# A distraction tool – not necessary for the optimal answer.
@_make_tool
def list_daily_transactions_tool(period_label: str) -> List[Dict[str, Any]]:
    """Return detailed daily buy-back transactions for a period (decoy).

    Args:
        period_label (str): Period label.

    Returns:
        List[Dict[str, Any]]: Each dict contains txn_date, shares, price_usd.
    """
    return list_daily_transactions(period_label)


# ---------------------------------------------------------------------------
# Agent construction ---------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired with all available tools.

    Args:
        model_name (str): Chat model name (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the LLM provider.
        api_base (Optional[str]): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    toolset = [
        list_companies_tool,
        list_programmes_for_company_tool,
        list_period_labels_for_programme_tool,
        get_programme_id_tool,
        get_period_id_tool,
        get_average_price_tool,
        get_remaining_authorised_usd_tool,
        calculate_possible_share_count_tool,
        list_daily_transactions_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=12,
        return_full_result=True,
        verbosity_level=10,
    )


# ---------------------------------------------------------------------------
# Helper for serialising the verbose trace -----------------------------------
# ---------------------------------------------------------------------------

def _serialise_message(msg: Any) -> Any:
    """Convert ChatMessage / arbitrary objects to something JSON-serialisable."""
    # Dataclass → dict
    if is_dataclass(msg):
        return asdict(msg)

    # Plain built-in types are fine as they are
    try:
        json.dumps(msg)  # type: ignore[arg-type]
        return msg
    except TypeError:
        pass  # not JSON-serialisable yet

    # Objects exposing __dict__ → we try that
    if hasattr(msg, "__dict__"):
        try:
            return msg.__dict__
        except Exception:
            pass

    # Fallback – string representation
    return str(msg)


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    """Execute the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call trace",
    )

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer (strip whitespace for robustness)
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Serialise verbose trace safely (fallback to str when necessary)
    messages_serialised = [_serialise_message(m) for m in result.messages]
    trace_dict = {
        "output": result.output,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(trace_dict, indent=2, default=str))


if __name__ == "__main__":
    main()