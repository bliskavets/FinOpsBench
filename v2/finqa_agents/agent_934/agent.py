#!/usr/bin/env python3
"""
agent.py
========
Tool-calling agent that answers the question:
    "What is the total value of non-vested shares as of May 31 2009, in
     millions of dollars?"

It relies on the *smolagents* package plus the domain-specific helper
functions defined in ``tools_augmented.py``.

Fixes
-----
1.  All tool wrappers now provide **Google-style docstrings** that include
    an ``Args`` / ``Returns`` section for every parameter.  This satisfies
    *smolagents*’ JSON-schema generator and avoids the previous
    ``DocstringParsingException``.
2.  Removed an outdated, duplicate agent implementation that contained
    unrelated LIBOR / FX tools.
3.  Kept the file focused on the restricted-stock scenario only.

How to run
~~~~~~~~~~
python agent.py \
    --system_prompt_file agent_system_prompt.txt \
    --output answer.txt \
    --output_verbose run.json \
    --model_name gpt-3.5-turbo-0613
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ───────────────────────────── Third-party dependency ─────────────────────────────
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – raised in eval env if missing
    sys.stderr.write(
        "The 'smolagents' package is required. Install it via `pip install smolagents`.\n"
    )
    raise exc

# ───────────────────────────── Domain-specific helpers ────────────────────────────
from tools_augmented import (
    find_batch_codes_by_type_and_date,
    get_share_awards_thousands,
    get_fair_value_as_of,
    convert_thousands_to_shares,
    multiply,
    dollars_to_millions,
    # Optional / distraction helpers
    list_all_award_types,
    get_latest_fair_value,
)

# ───────────────────────────────── smolagents wrappers ─────────────────────────────


@tool
def find_batch_codes_by_type_and_date_tool(award_type_label: str, iso_date: str) -> List[str]:
    """Find batch codes that match a specific award type on a given date.

    Args:
        award_type_label: Award-type label such as "non-vested", "granted", etc.
        iso_date: Reference date in ISO-8601 format (YYYY-MM-DD).

    Returns:
        A list of batch-code strings that satisfy both criteria.
    """
    return find_batch_codes_by_type_and_date(award_type_label, iso_date)


@tool
def get_share_awards_thousands_tool(batch_code: str) -> int:
    """Return the share-award figure, in **thousands**, for a batch.

    Args:
        batch_code: Canonical identifier of the stock-award batch.

    Returns:
        Number of share awards expressed in thousands (e.g., 762).
    """
    return get_share_awards_thousands(batch_code)


@tool
def get_fair_value_as_of_tool(batch_code: str, as_of_date: str) -> float:
    """Get the weighted-average grant-date fair value per share.

    Args:
        batch_code: Identifier of the stock-award batch.
        as_of_date: Exact date (YYYY-MM-DD) for which the fair value is needed.

    Returns:
        Fair value per share in U.S. dollars.
    """
    return get_fair_value_as_of(batch_code, as_of_date)


@tool
def convert_thousands_to_shares_tool(value_in_thousands: int) -> int:
    """Convert a quantity from thousands to absolute number of shares.

    Args:
        value_in_thousands: Value expressed in thousands (e.g., 762).

    Returns:
        Absolute number of shares (e.g., 762000).
    """
    return convert_thousands_to_shares(value_in_thousands)


@tool
def multiply_tool(shares: int, price_per_share: float) -> float:
    """Multiply shares by price-per-share to get total dollar amount.

    Args:
        shares: Absolute share count.
        price_per_share: Fair value per share in U.S. dollars.

    Returns:
        Total value in U.S. dollars.
    """
    return multiply(shares, price_per_share)


@tool
def dollars_to_millions_tool(dollar_amount: float) -> float:
    """Convert dollars to millions (rounded to one decimal place).

    Args:
        dollar_amount: Dollar figure to convert.

    Returns:
        Equivalent amount expressed in millions of dollars.
    """
    return dollars_to_millions(dollar_amount)

# ─── Distraction / exploratory tools (not required for correct answer) ───────────


@tool
def list_all_award_types_tool() -> List[str]:
    """List every distinct award-type label present in the database.

    Returns:
        Alphabetically-sorted list of award-type labels.
    """
    return list_all_award_types()


@tool
def get_latest_fair_value_tool(batch_code: str) -> float:
    """Return the *most recent* fair value recorded for a batch.

    Args:
        batch_code: Identifier of the stock-award batch.

    Returns:
        Fair value per share in U.S. dollars (latest available date).
    """
    return get_latest_fair_value(batch_code)

# ───────────────────────────── Agent construction helper ──────────────────────────

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Assemble a ToolCallingAgent wired to all toolbox functions.

    Args:
        model_name: OpenAI model identifier (e.g., ``gpt-3.5-turbo-0613``).
        api_key:   OpenAI API key (optional if set in env vars).
        api_base:  Alternate base URL (optional).

    Returns:
        Configured ``ToolCallingAgent`` instance ready to be run.
    """
    tools = [
        # Core tools needed for the optimal reasoning chain
        find_batch_codes_by_type_and_date_tool,
        get_share_awards_thousands_tool,
        get_fair_value_as_of_tool,
        convert_thousands_to_shares_tool,
        multiply_tool,
        dollars_to_millions_tool,
        # Extras – harmless distractions
        list_all_award_types_tool,
        get_latest_fair_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=10,
        return_full_result=True,
    )

# ───────────────────────────────────── CLI entry-point ────────────────────────────

def main() -> None:  # noqa: D401
    """Run the agent with a system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose details (messages etc.) – serialise objects to strings
    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
