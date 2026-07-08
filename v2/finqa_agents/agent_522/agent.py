import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# -------------------------------------------------------------
# third-party – smolagents (the evaluation environment provides
# this dependency).  We import *tool* decorator so that each
# python function becomes a JSON-callable tool for the LLM.
# -------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – supplied by eval harness
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# -------------------------------------------------------------
# Domain-specific, **low-level** helper functions that actually
# talk to the SQLite database.  These are *not* shown directly to
# the model – instead we wrap them below so that each wrapper
# contains a docstring written in **Google style**, which the
# smolagents JSON-schema generator can reliably parse.
# -------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    get_region_id,
    get_consumer_packaging_sales_raw,
    convert_unit_to_millions,
    convert_currency_to_usd,
    # ---- noise tools ----------------------------------------------------
    get_industrial_packaging_sales,
    list_currencies,
)

###############################################################################
# Tool wrappers – every wrapper contains a Google-style docstring so that      #
# smolagents can autogenerate the JSON schema without errors.                 #
###############################################################################


@_tool
def list_available_regions_tool() -> List[str]:
    """List all regions that have consumer-packaging sales data.

    Returns:
        List[str]: A list with human-readable region names, e.g.
            `["North America", "Europe", ...]`.
    """
    return list_available_regions()


@_tool
def get_region_id_tool(region_name: str) -> int:
    """Translate a region name into its internal numeric identifier.

    Args:
        region_name: The region name exactly as returned by
            `list_available_regions_tool` (case-insensitive).

    Returns:
        int: Numeric *region_id* used inside the database.
    """
    return get_region_id(region_name)


@_tool
def get_consumer_packaging_sales_raw_tool(region_id: int, year: int) -> Tuple[float, str, str]:
    """Fetch the **raw** sales record for a given *(region, year)* pair.

    Args:
        region_id: Numeric identifier obtained from `get_region_id_tool`.
        year: Fiscal year of interest (e.g. `2011`).

    Returns:
        Tuple[float, str, str]: A tuple `(amount, unit, currency_code)` where
            * `amount` is the number as stored in DB (e.g. `2.5`).
            * `unit`   is either `'million'` or `'billion'`.
            * `currency_code` is the ISO code such as `'USD'`.
    """
    return get_consumer_packaging_sales_raw(region_id, year)


@_tool
def convert_unit_to_millions_tool(amount: float, unit: str) -> float:
    """Convert a number expressed in *million* or *billion* into millions.

    Args:
        amount: The numeric amount to convert.
        unit: Either `'million'` or `'billion'` (case-insensitive).

    Returns:
        float: The *amount* expressed in **millions** (no currency conversion).
    """
    return convert_unit_to_millions(amount, unit)


@_tool
def convert_currency_to_usd_tool(value: float, currency_code: str, year: int) -> float:
    """Convert a monetary value into millions of USD.

    Args:
        value: Monetary amount in millions of *currency_code*.
        currency_code: Original currency, e.g. `'EUR'`.
        year: Fiscal year whose FX rate should be applied.

    Returns:
        float: Equivalent amount in **millions of USD**.
    """
    return convert_currency_to_usd(value, currency_code, year)

###############################################################################
# Distractor / noise tools – not required for the optimal reasoning path.     #
###############################################################################


@_tool
def get_industrial_packaging_sales_tool(region_name: str, year: int) -> Dict[str, float]:
    """Retrieve industrial-packaging sales (noise tool).

    Args:
        region_name: Human-readable region name.
        year: Fiscal year.

    Returns:
        Dict[str, float]: ``{"sales_millions_usd": float}`` if data exists;
            otherwise an empty dictionary.
    """
    return get_industrial_packaging_sales(region_name, year)


@_tool
def list_currencies_tool() -> List[str]:
    """List all ISO currency codes defined in the database.

    Returns:
        List[str]: Currency codes, e.g. `["CNY", "EUR", "USD"]`.
    """
    return list_currencies()

###############################################################################
# Helper – create the ToolCallingAgent instance                               #
###############################################################################


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a `ToolCallingAgent` wired with the tool wrappers above.

    Args:
        model_name: Model identifier, e.g. `'gpt-3.5-turbo-0613'`.
        api_key:    OpenAI-compatible API key.
        api_base:   Optional alternative base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_available_regions_tool,
        get_region_id_tool,
        get_consumer_packaging_sales_raw_tool,
        convert_unit_to_millions_tool,
        convert_currency_to_usd_tool,
        # noise -------------------------------------------------------------
        get_industrial_packaging_sales_tool,
        list_currencies_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################


def main() -> None:
    """Run the ToolCallingAgent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA ToolCallingAgent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file storing the agent's reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key (env var fallback)")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Optional custom API base")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent -----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    answer: str = result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(answer)

    verbose_payload = {
        "output": answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
