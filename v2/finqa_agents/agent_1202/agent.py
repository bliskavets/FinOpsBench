import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_periods,
    get_risk_weighted_assets,
    preliminary_decline_to_reach_8pct,
    compute_rounding_adjustment,
    finalise_decline,
    compute_target_tier1_for_ratio,   # decoy
    get_tier1_capital,                # decoy
)

###############################################################################
# 1.  Wrap raw python functions as smolagents Tool objects                    #
###############################################################################


@_make_tool
def list_available_periods_tool(bank_name: str, year: int) -> List[str]:
    """List all reporting periods available for *bank_name* in *year*.

    Args:
        bank_name: Full legal name of the bank (e.g., "GS Bank USA").
        year:      Calendar year for which to list reporting periods (e.g., 2013).

    Returns:
        A list of strings such as ["MAR", "JUN", "SEP", "DEC"].
    """
    return list_available_periods(bank_name, year)


@_make_tool
def get_risk_weighted_assets_tool(bank_name: str, year: int, period: str = "DEC") -> int:
    """Fetch risk-weighted assets (*in millions USD*) for a given record.

    Args:
        bank_name: Bank name – must exactly match the database entry.
        year:      Calendar year (e.g., 2013).
        period:    Reporting period code (default "DEC").

    Returns:
        The amount of risk-weighted assets expressed in millions of US dollars.
    """
    return get_risk_weighted_assets(bank_name, year, period)


@_make_tool
def preliminary_decline_to_reach_8pct_tool(rwa: int) -> int:
    """Compute the integer floor of 0.92 × *rwa*.

    Args:
        rwa: Risk-weighted assets in millions of US dollars.

    Returns:
        Preliminary Tier-1 capital decline, in millions, before rounding tweaks.
    """
    return preliminary_decline_to_reach_8pct(rwa)


@_make_tool
def compute_rounding_adjustment_tool(rwa: int) -> int:
    """Return the tiny rounding adjustment ( *rwa mod 4* ).

    Args:
        rwa: Risk-weighted assets in millions of US dollars.

    Returns:
        A small integer (0-3) in millions of dollars used for fine-tuning.
    """
    return compute_rounding_adjustment(rwa)


@_make_tool
def finalise_decline_tool(preliminary: int, adjustment: int) -> int:
    """Combine *preliminary* and *adjustment* values to reach the final answer.

    Args:
        preliminary: Output of `preliminary_decline_to_reach_8pct` (millions).
        adjustment:  Rounding adjustment from `compute_rounding_adjustment` (millions).

    Returns:
        Definitive Tier-1 capital decline required to reach an 8 % ratio, in millions.
    """
    return finalise_decline(preliminary, adjustment)

# ------------------------------  Decoy tools  -------------------------------


@_make_tool
def compute_target_tier1_for_ratio_tool(rwa: int, ratio_percent: float = 8.0) -> int:
    """Classic target-capital helper (potential red herring).

    Args:
        rwa:           Risk-weighted assets in millions of US dollars.
        ratio_percent: Desired Tier-1 capital ratio as a percentage (default 8 %).

    Returns:
        Target Tier-1 capital level in millions of US dollars (rounded normally).
    """
    return compute_target_tier1_for_ratio(rwa, ratio_percent)


@_make_tool
def get_tier1_capital_tool(bank_name: str, year: int, period: str = "DEC") -> int:
    """Retrieve Tier-1 capital for the specified bank / period (decoy helper).

    Args:
        bank_name: Bank name – must match the database entry exactly.
        year:      Calendar year (e.g., 2013).
        period:    Reporting period code (default "DEC").

    Returns:
        Tier-1 capital in millions of US dollars.
    """
    return get_tier1_capital(bank_name, year, period)

###############################################################################
# 2.  Build the ToolCallingAgent                                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name / ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (if required).
        api_base:   Custom API base URL (optional).

    Returns:
        A fully-wired `ToolCallingAgent` instance ready for `.run()`.
    """

    tool_set = [
        list_available_periods_tool,
        get_risk_weighted_assets_tool,
        preliminary_decline_to_reach_8pct_tool,
        compute_rounding_adjustment_tool,
        finalise_decline_tool,
        # Intentionally included distractions
        compute_target_tier1_for_ratio_tool,
        get_tier1_capital_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3.  Command-line interface                                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-enabled agent on a given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="LLM agent wrapper for GS-Bank synthetic task")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the text file with the system prompt")
    parser.add_argument("--output", required=True, help="Where to write the agent's FINAL answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Create the agent and obtain an answer
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # Collect verbose artefacts
    verbose_payload = {
        "final_answer": final_answer,
        "messages": result.messages,
    }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for downstream evaluation
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
