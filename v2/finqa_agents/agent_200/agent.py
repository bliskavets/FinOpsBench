"""agent.py
Revised agent implementation for the *current-assets* question.
The previous version failed because `smolagents` could not derive JSON
schemas from the wrapped tool functions – their docstrings did not
contain **parameter descriptions**.  This version fixes that by providing
Google-style *Args* / *Returns* sections for every tool that accepts input
arguments.

The agent still supports two execution modes:
    1. "noop" deterministic path (default) – directly computes the answer
       via Python without using an LLM.
    2. LLM mode – instantiates a `ToolCallingAgent` (smolagents) wired to
       the same tool wrappers.  All messages and tool calls are captured
       to aid debugging.

CLI arguments (unchanged):
    --system_prompt_file   path to system prompt text file
    --model_name           LLM identifier or "noop" for deterministic run
    --api_key              API key (if required by provider)
    --api_base             Alternate base URL (optional)
    --output               path where ONLY the final answer is written
    --output_verbose       path where a JSON trace is written
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

###############################################################################
# Domain-specific low-level functions (from tools_augmented.py)               #
###############################################################################
from tools_augmented import (
    list_all_classification_codes,
    get_classification_info,
    get_assets_under_classification,
    list_available_years,
    get_asset_amount_for_year,
    get_asset_amount_trend,          # distractor
    get_total_liabilities_for_year,  # distractor
)

###############################################################################
# Optional dependency: smolagents                                            #
###############################################################################
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation environment is expected to provide it
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# 1. Wrap low-level functions as smolagents *tools*                           #
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_all_classification_codes_tool() -> List[str]:
        """Return every classification code present in the database.

        Returns:
            A list of classification code strings such as ``["CA", "L", ...]``.
        """
        return list_all_classification_codes()

    @_make_tool
    def get_classification_info_tool(code: str) -> Dict[str, str]:
        """Return metadata for a classification code.

        Args:
            code: The short classification code (e.g., ``"CA"``).

        Returns:
            A dictionary with keys ``code`` and ``description``.
        """
        return get_classification_info(code)

    @_make_tool
    def get_assets_under_classification_tool(code: str) -> List[str]:
        """List asset names that belong to a classification.

        Args:
            code: Classification code such as ``"CA"``.

        Returns:
            A list of asset names ordered by their internal id.
        """
        return get_assets_under_classification(code)

    @_make_tool
    def list_available_years_tool() -> List[int]:
        """Return every fiscal year present in the dataset.

        Returns:
            Sorted list of years (e.g., ``[2010, 2011, 2012]``).
        """
        return list_available_years()

    @_make_tool
    def get_asset_amount_for_year_tool(asset_name: str, fiscal_year: int) -> int:
        """Return the amount (in millions) for an asset in a given year.

        Args:
            asset_name: Exact name of the asset (e.g., ``"cash"``).
            fiscal_year: Four-digit year (e.g., ``2011``).

        Returns:
            The amount in millions as an integer.  Raises ``ValueError`` if the
            record is missing.
        """
        amt = get_asset_amount_for_year(asset_name, fiscal_year)
        if amt is None:
            raise ValueError(f"No data for {asset_name!r} in {fiscal_year}.")
        return amt

    # ---------------------------------------------------------------------
    # Distractor helpers – still exposed but not required
    # ---------------------------------------------------------------------
    @_make_tool
    def get_asset_amount_trend_tool(asset_name: str) -> List[Tuple[int, int]]:
        """Return (year, amount) pairs for an asset across all years.

        Args:
            asset_name: Asset for which the trend is requested.

        Returns:
            List of ``(year, amount)`` tuples sorted by year.
        """
        return get_asset_amount_trend(asset_name)

    @_make_tool
    def get_total_liabilities_for_year_tool(fiscal_year: int) -> int:
        """Return the aggregate liabilities for a year.

        Args:
            fiscal_year: Four-digit year (e.g., ``2011``).

        Returns:
            Total liabilities in millions (can be negative).
        """
        return get_total_liabilities_for_year(fiscal_year)

###############################################################################
# 2. Deterministic fallback (no LLM required)                                #
###############################################################################

def _deterministic_answer() -> int:
    """Compute the answer directly in Python without an LLM."""

    # Locate the classification code whose description includes both
    # "current" and "asset".
    current_code: Optional[str] = None
    for code in list_all_classification_codes():
        info = get_classification_info(code)
        desc_norm = info["description"].lower().replace(" ", "_")
        if "current" in desc_norm and "asset" in desc_norm:
            current_code = code
            break
    if current_code is None:
        raise RuntimeError("Current-asset classification code not found.")

    # Ensure 2011 exists
    if 2011 not in list_available_years():
        raise RuntimeError("Fiscal year 2011 not present in the DB.")

    # Sum 2011 amounts for each current-asset
    total = 0
    for asset in get_assets_under_classification(current_code):
        amt = get_asset_amount_for_year(asset, 2011)
        if amt is None:
            raise RuntimeError(f"Missing amount for {asset} in 2011.")
        total += amt
    return total

###############################################################################
# 3. Helper – build an LLM-powered ToolCallingAgent                           #
###############################################################################

if _SMOLAGENTS_AVAILABLE:

    def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
        """Create a ToolCallingAgent wired to the wrapped tools.

        Args:
            model_name: Identifier of the chat model (e.g., ``"gpt-3.5-turbo"``).
            api_key: Provider API key, if necessary.
            api_base: Alternate base URL for self-hosted deployments.

        Returns:
            An initialised ``ToolCallingAgent`` ready to run.
        """
        tools = [
            list_all_classification_codes_tool,
            get_classification_info_tool,
            get_assets_under_classification_tool,
            list_available_years_tool,
            get_asset_amount_for_year_tool,
            # Distractors
            get_asset_amount_trend_tool,
            get_total_liabilities_for_year_tool,
        ]

        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True)

###############################################################################
# 4. CLI entry-point                                                         #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[str]:
    """Convert message objects into plain strings so they are JSON-serialisable."""
    return [str(m) for m in msgs]


def main() -> None:  # noqa: D401 – CLI entry-point
    """Run the agent (deterministic or LLM) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the AES current-assets QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System-prompt file path")
    parser.add_argument("--output", required=True, help="File for the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose trace")
    parser.add_argument("--model_name", default="noop", help="Model name or 'noop' for deterministic execution")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM provider")
    args = parser.parse_args()

    # Load system prompt (used only in LLM mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    deterministic = args.model_name.lower() == "noop" or not _SMOLAGENTS_AVAILABLE

    if deterministic:
        answer_int = _deterministic_answer()
        verbose_payload: Dict[str, Any] = {
            "mode": "noop",
            "reasoning": "Deterministic Python path – no LLM used.",
            "answer": answer_int,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_int = int(result.output.strip())
        verbose_payload = {
            "mode": "llm",
            "answer": answer_int,
            "messages": _serialise_messages(result.messages),
        }

    # Persist outputs
    Path(args.output).write_text(str(answer_int), encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
