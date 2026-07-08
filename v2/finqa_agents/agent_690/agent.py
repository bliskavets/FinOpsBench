import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# agent.py  –  fully-specified docstrings so that *smolagents* can build JSON
#              schemas for every wrapped tool without raising an exception.
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_share_repurchase_program_names,
    find_program_id_by_keyword,
    get_cumulative_shares_mn,
    get_cumulative_cash_bn,
    convert_bn_to_mn,
    compute_ratio_shares_per_usd,
    ratio_to_percentage,
    get_program_authorization_bn,
)

# ---------------------------------------------------------------------------
# Optional smolagents import –   present only in the online evaluation env.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent          # type: ignore
    from smolagents.models import OpenAIModel        # type: ignore
except ModuleNotFoundError:                          # offline / unit-tests
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Constants used by deterministic OFFLINE fallback (no LLM required)
# ---------------------------------------------------------------------------
_AS_OF_DATE = "2012-12-31"
_KEYWORD    = "2010"

# ---------------------------------------------------------------------------
# Deterministic solution – follows the oracle plan step-by-step
# ---------------------------------------------------------------------------

def _compute_answer_offline() -> str:
    """Return the ground-truth answer deterministically (for CI / no-LLM).

    The logic mirrors the oracle chain:
      1. locate programme id via keyword search;
      2. fetch cumulative shares and cash figures for the target date;
      3. convert cash billions → millions;
      4. compute shares-per-USD ratio;
      5. format as one-decimal-place percentage string.
    """
    program_id = find_program_id_by_keyword(_KEYWORD)
    shares_mn  = get_cumulative_shares_mn(program_id, _AS_OF_DATE)
    cash_bn    = get_cumulative_cash_bn(program_id, _AS_OF_DATE)
    cash_mn    = convert_bn_to_mn(cash_bn)
    ratio      = compute_ratio_shares_per_usd(shares_mn, cash_mn)
    return ratio_to_percentage(ratio, decimals=1)

# ---------------------------------------------------------------------------
# smolagents tool wrappers  –  EVERY docstring now lists Args / Returns so that
#                              the automatic JSON schema extraction succeeds.
# ---------------------------------------------------------------------------
_wrapped_tools: List = []
if _make_tool is not None:

    @_make_tool
    def list_share_repurchase_program_names_tool() -> List[str]:
        """List the names of **all** share-repurchase programmes in the DB.

        Args:
            None
        Returns:
            A list of programme names sorted by programme id.
        """
        return list_share_repurchase_program_names()

    @_make_tool
    def find_program_id_by_keyword_tool(keyword: str) -> int:
        """Find the *program_id* whose **name** contains ``keyword``.

        Args:
            keyword: Case-insensitive substring to search for inside the
                programme names (e.g., "2010").

        Returns:
            The integer programme identifier of the **first** match.
        """
        return find_program_id_by_keyword(keyword)

    @_make_tool
    def get_cumulative_shares_mn_tool(program_id: int, as_of_date: str) -> float:
        """Retrieve cumulative shares repurchased for a programme/date.

        Args:
            program_id: Numeric identifier of the share-repurchase programme.
            as_of_date: ISO-8601 date string (YYYY-MM-DD) – figures are
                inclusive of this date.

        Returns:
            Cumulative shares repurchased, expressed in **millions**.
        """
        return get_cumulative_shares_mn(program_id, as_of_date)

    @_make_tool
    def get_cumulative_cash_bn_tool(program_id: int, as_of_date: str) -> float:
        """Retrieve cumulative cash spent for a programme/date.

        Args:
            program_id: Numeric identifier of the share-repurchase programme.
            as_of_date: ISO-8601 date string (YYYY-MM-DD) – figures are
                inclusive of this date.

        Returns:
            Cumulative cash spent, expressed in **billions** of USD.
        """
        return get_cumulative_cash_bn(program_id, as_of_date)

    @_make_tool
    def convert_bn_to_mn_tool(amount_bn: float) -> float:
        """Convert an amount from **billions** to **millions**.

        Args:
            amount_bn: Monetary figure expressed in billions.

        Returns:
            The same figure expressed in millions (×1 000).
        """
        return convert_bn_to_mn(amount_bn)

    @_make_tool
    def compute_ratio_shares_per_usd_tool(shares_mn: float, cash_mn: float) -> float:
        """Compute the shares-per-USD ratio on a million/million basis.

        Args:
            shares_mn: Shares repurchased, in millions.
            cash_mn:   Cash spent, in millions of USD.

        Returns:
            The dimensionless ratio ``shares_mn / cash_mn``.
        """
        return compute_ratio_shares_per_usd(shares_mn, cash_mn)

    @_make_tool
    def ratio_to_percentage_tool(ratio: float, decimals: int = 1) -> str:
        """Format a numeric ratio as a percentage string.

        Args:
            ratio:     Raw ratio to convert (e.g., 0.013).
            decimals:  Number of decimal places in the output string.

        Returns:
            Percentage string, e.g., "1.3%".
        """
        return ratio_to_percentage(ratio, decimals)

    @_make_tool
    def get_program_authorization_bn_tool(program_id: int) -> float:
        """Return the board-authorised buy-back ceiling for a programme.

        Args:
            program_id: Numeric identifier of the programme.

        Returns:
            Authorised limit expressed in **billions** of USD.
        """
        return get_program_authorization_bn(program_id)

    _wrapped_tools = [
        list_share_repurchase_program_names_tool,
        find_program_id_by_keyword_tool,
        get_cumulative_shares_mn_tool,
        get_cumulative_cash_bn_tool,
        convert_bn_to_mn_tool,
        compute_ratio_shares_per_usd_tool,
        ratio_to_percentage_tool,
        get_program_authorization_bn_tool,
    ]

# ---------------------------------------------------------------------------
# Build a *smolagents* ToolCallingAgent (only when an actual LLM is requested)
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate and return a ToolCallingAgent wired to all wrapped tools."""
    if _make_tool is None:
        raise RuntimeError("smolagents is not installed – cannot run online mode.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_wrapped_tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point – supports both *offline* deterministic mode and *online*
#                    LLM mode (requires smolagents + valid credentials).
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent (offline or online).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool call history")
    parser.add_argument("--model_name", default="offline", help="LLM model name; use 'offline' for deterministic run")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if any)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    out_path = Path(args.output)
    verbose_path = Path(args.output_verbose)

    # ------------------------------------------------------------
    # OFFLINE deterministic pathway  (no external LLM dependency)
    # ------------------------------------------------------------
    if args.model_name.strip().lower() == "offline":
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "reasoning": "computed deterministically – no LLM used",
        }

    # ------------------------------------------------------------
    # ONLINE –  delegate reasoning to an LLM via smolagents
    # ------------------------------------------------------------
    else:
        if _make_tool is None:
            raise RuntimeError("smolagents package not available – cannot run online mode.")

        system_prompt = Path(args.system_prompt_file).read_text().strip()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        # Convert ChatMessage objects to plain strings for JSON serialisation
        messages_serialisable = [str(m) for m in result.messages]

        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "online",
            "answer": answer,
            "messages": messages_serialisable,
        }

    # ------------------------------------------------------------
    # Persist artefacts expected by the evaluation harness
    # ------------------------------------------------------------
    out_path.write_text(answer)
    verbose_path.write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
