import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents                                           
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)                         
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after dependency guard
    list_years_with_official_maturity_data,
    get_official_maturity_amount,
    list_debt_instruments_maturing_in_year,
    get_instrument_maturity_amount,
    get_instrument_overview,
    get_raw_total_maturity_amount,
    get_total_coupon_payments_for_year,
)

###############################################################################
# 1️⃣  Wrap toolbox functions so *smolagents* can introspect their signatures  #
###############################################################################


@_make_tool
def list_years_with_official_maturity_data_tool() -> List[int]:
    """Return the fiscal years covered by management's official maturity table.

    Returns:
        A sorted list of fiscal years, for example ``[2018, 2019, 2020, ...]``.
    """

    return list_years_with_official_maturity_data()


@_make_tool
def get_official_maturity_amount_tool(year: int) -> float:
    """Fetch the **official** long-term-debt maturity amount for *year*.

    Args:
        year: Fiscal year for which the aggregate maturity figure is requested
            (e.g., ``2021``).

    Returns:
        Amount in USD *millions* that is scheduled to mature in the given year
        according to management's disclosure.
    """

    return get_official_maturity_amount(year)


@_make_tool
def list_debt_instruments_maturing_in_year_tool(year: int) -> List[Tuple[int, str]]:
    """List individual debt instruments whose principal is due in *year*.

    Args:
        year: Fiscal year of interest (e.g., ``2022``).

    Returns:
        A list of ``(debt_id, instrument_name)`` tuples identifying each
        instrument that matures in the specified year.
    """

    return list_debt_instruments_maturing_in_year(year)


@_make_tool
def get_instrument_maturity_amount_tool(debt_id: int) -> float:
    """Return the principal amount repaid by a specific debt instrument at maturity.

    Args:
        debt_id: Internal identifier of the debt instrument.

    Returns:
        Principal amount (USD millions) that the instrument will repay at
        maturity.
    """

    return get_instrument_maturity_amount(debt_id)


@_make_tool
def get_instrument_overview_tool(debt_id: int) -> Dict[str, Any]:
    """Provide descriptive metadata about a debt instrument.

    Args:
        debt_id: Internal identifier of the debt instrument.

    Returns:
        Dictionary containing keys such as ``instrument_name``, ``coupon_rate``,
        ``issue_year`` and ``maturity_year``.
    """

    return get_instrument_overview(debt_id)


@_make_tool
def get_raw_total_maturity_amount_tool(year: int) -> float:
    """Return the **raw** (unadjusted) sum of all maturities scheduled in *year*.

    Args:
        year: Fiscal year (e.g., ``2021``).

    Returns:
        Sum of principal amounts (USD millions) scheduled to mature in the
        specified year *without* management's disclosure adjustments.
    """

    return get_raw_total_maturity_amount(year)


@_make_tool
def get_total_coupon_payments_for_year_tool(year: int) -> float:
    """Return the total coupon cash payments the company expects to make in *year*.

    This is a distractor tool – it is not needed for the current question.

    Args:
        year: Calendar year (e.g., ``2023``).

    Returns:
        Total coupon payments (USD millions) payable during the year.
    """

    return get_total_coupon_payments_for_year(year)


###############################################################################
# 2️⃣  Deterministic fall-back path – useful for CI / local tests             #
###############################################################################

def _run_rule_based_agent() -> str:
    """Compute the answer deterministically via the exposed tools (no LLM).

    Returns:
        ``"yes"`` if the 2021 maturity amount exceeds the 2022 amount, else
        ``"no"``.
    """

    years = list_years_with_official_maturity_data()
    if 2021 not in years or 2022 not in years:
        raise RuntimeError("Required years missing from official disclosure.")

    amt_2021 = get_official_maturity_amount(2021)
    amt_2022 = get_official_maturity_amount(2022)

    return "yes" if amt_2021 > amt_2022 else "no"


###############################################################################
# 3️⃣  Build an LLM-backed *smolagents* ToolCallingAgent                      #
###############################################################################

def _build_llm_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:  # type: ignore
    """Instantiate a ToolCallingAgent wired to our wrapped tools."""

    wrapped_tools = [
        list_years_with_official_maturity_data_tool,
        get_official_maturity_amount_tool,
        list_debt_instruments_maturing_in_year_tool,
        get_instrument_maturity_amount_tool,
        get_instrument_overview_tool,
        get_raw_total_maturity_amount_tool,
        get_total_coupon_payments_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore

    return ToolCallingAgent(  # type: ignore
        tools=wrapped_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# 4️⃣  JSON-serialisation helper                                             #
###############################################################################

def _to_serialisable(obj: Any) -> Any:  # noqa: ANN401
    """Best-effort conversion so that *obj* can be fed to ``json.dumps``."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "dict"):
        try:
            return obj.dict()
        except Exception:  # pragma: no cover
            pass
    return str(obj)


###############################################################################
# 5️⃣  CLI entry point                                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (rule-based or LLM) and persist outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the long-term-debt QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt txt file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="rule", help="LLM model name or 'rule' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt (not used by rule-based path but read for parity)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Decide execution mode
    if args.model_name.lower() == "rule":
        answer = _run_rule_based_agent()
        verbose_blob: Dict[str, Any] = {
            "mode": "rule",
            "reasoning": (
                "Fetched official maturity amounts for 2021 & 2022 via tools and compared them."
            ),
            "answer": answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose_blob = {
            "mode": "llm",
            "messages": [_to_serialisable(m) for m in result.messages],  # type: ignore
            "answer": answer,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
