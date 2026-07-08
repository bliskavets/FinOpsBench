import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent    # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as err:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it via `pip install smolagents`."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific low-level functions imported from **augmented** toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_company_id,
    fetch_dividend_total_billion,
    fetch_dividend_per_share_usd,
    convert_billions_to_dollars,
    convert_to_millions,
    # Distractors
    get_share_repurchases_million_shares,
    get_stock_split_ratio,
)

# ---------------------------------------------------------------------------
# Wrap the Python callables so the LLM can invoke them as *tools*
# ---------------------------------------------------------------------------

@_make_tool
def lookup_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve a public company *name* to its internal database identifier.

    Args:
        company_name: Human-readable company name (e.g. "ACME").

    Returns:
        The surrogate primary-key integer for that company, or ``None`` if the
        company is not present in the database.
    """
    return lookup_company_id(company_name)


@_make_tool
def fetch_dividend_total_billion_tool(company_id: int, fiscal_year: int) -> float:
    """Retrieve the *aggregate* dividends a company declared for a given year.

    Args:
        company_id: Surrogate key obtained from ``lookup_company_id_tool``.
        fiscal_year: Calendar / fiscal year of interest (e.g. ``2016``).

    Returns:
        Total cash dividends declared *in billions of USD* for that
        company-and-year combination.
    """
    return fetch_dividend_total_billion(company_id, fiscal_year)


@_make_tool
def fetch_dividend_per_share_usd_tool(company_id: int, fiscal_year: int) -> float:
    """Retrieve the cash dividend *per common share* for a company & year.

    Args:
        company_id: Surrogate key obtained from ``lookup_company_id_tool``.
        fiscal_year: Calendar / fiscal year of interest (e.g. ``2016``).

    Returns:
        Dividend per share expressed in **USD** (e.g. ``6.77`` means $6.77 per
        share).
    """
    return fetch_dividend_per_share_usd(company_id, fiscal_year)


@_make_tool
def convert_billions_to_dollars_tool(amount_billion: float) -> float:
    """Convert an amount from *billions* of dollars to plain dollars.

    Args:
        amount_billion: Monetary figure expressed in billions of USD (e.g. 2.0).

    Returns:
        The same amount expressed in *dollars* (e.g. ``2_000_000_000``).
    """
    return convert_billions_to_dollars(amount_billion)


@_make_tool
def convert_to_millions_tool(value: float) -> float:
    """Convert an absolute quantity to its representation in *millions*.

    Args:
        value: Absolute quantity (e.g. number of shares).

    Returns:
        The quantity divided by **1 000 000** (i.e. expressed in millions).
    """
    return convert_to_millions(value)

# --------------------------- Distractor tools -----------------------------

@_make_tool
def get_share_repurchases_million_shares_tool(company_name: str, fiscal_year: int) -> float:
    """Return shares *repurchased* (in millions) – not needed for the task.

    Args:
        company_name: Company name (e.g. "ACME").
        fiscal_year: Year in question.

    Returns:
        Shares repurchased during the year, expressed in millions. Zero if the
        company did not repurchase shares in that year.
    """
    return get_share_repurchases_million_shares(company_name, fiscal_year)


@_make_tool
def get_stock_split_ratio_tool(company_name: str, effective_date: str) -> Optional[str]:
    """Look up a historical stock-split ratio for a specific date (decoy).

    Args:
        company_name: Company name.
        effective_date: ISO formatted date string (YYYY-MM-DD).

    Returns:
        A split-ratio string like ``"2:1"`` if a split occurred on that date;
        otherwise ``None``.
    """
    return get_stock_split_ratio(company_name, effective_date)

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired with our tool inventory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent pre-registered with all available tools.

    Args:
        model_name: OpenAI (or compatible) chat-model name, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key: OpenAI API key.
        api_base: Optional alternate base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tools = [
        lookup_company_id_tool,
        fetch_dividend_total_billion_tool,
        fetch_dividend_per_share_usd_tool,
        convert_billions_to_dollars_tool,
        convert_to_millions_tool,
        # Distractors
        get_share_repurchases_million_shares_tool,
        get_stock_split_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,      # keep stdout clean – full trace saved separately
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-shares QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose artefacts for debugging / grading
    messages_serialised = [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages]
    verbose_payload = {
        "output": run_result.output,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()