import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must be available in the runtime environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`.\n"
        + str(e)
    )

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_asset_allocations,
    get_acquisition_jurisdiction,
    is_asset_category_deductible_in_jurisdiction,
    get_currency_to_usd_rate,
    list_company_segments_for_acquisition,
    list_all_acquisitions,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################
# smolagents inspects the function *signature* **and** its docstring to build
# the JSON schema that is sent to the model for tool calling.  The docstring
# therefore **must** include a short description of every argument and of the
# return value.  We use the "Google" docstring style which the library is able
# to parse reliably.
###############################################################################


@_make_tool
def list_acquisition_asset_allocations_tool(acquisition_name: str) -> List[Dict]:
    """Return detailed asset allocations for an acquisition.

    Args:
        acquisition_name: Exact (case-insensitive) name of the acquisition, e.g. "PayPros".

    Returns:
        A list where each element is a dictionary with the keys:
        * ``category`` – asset-category name (str)
        * ``amount``   – numeric amount expressed in the *original* currency (float)
        * ``currency`` – ISO currency code of that amount (str)
    """

    return list_acquisition_asset_allocations(acquisition_name)


@_make_tool
def get_acquisition_jurisdiction_tool(acquisition_name: str) -> str:
    """Return the jurisdiction (country) that governs an acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        The jurisdiction name, e.g. "USA".
    """

    return get_acquisition_jurisdiction(acquisition_name)


@_make_tool
def is_asset_category_deductible_in_jurisdiction_tool(
    category_name: str, jurisdiction_name: str
) -> bool:
    """Check whether an asset category is tax-deductible in a jurisdiction.

    Args:
        category_name: Asset-category name (e.g. "goodwill").
        jurisdiction_name: Jurisdiction / country name (e.g. "USA").

    Returns:
        ``True`` if the category is deductible for tax purposes in the given
        jurisdiction, otherwise ``False``.
    """

    return is_asset_category_deductible_in_jurisdiction(category_name, jurisdiction_name)


@_make_tool
def get_currency_to_usd_rate_tool(currency_code: str) -> float:
    """Return the FX rate to convert *currency_code* amounts into USD.

    Args:
        currency_code: ISO currency code (e.g. "USD", "BRL").

    Returns:
        Multiplicative factor that converts an amount in the given currency to
        U.S. dollars.
    """

    return get_currency_to_usd_rate(currency_code)


# ---------------------------- supplementary tools ---------------------------


@_make_tool
def list_company_segments_for_acquisition_tool(acquisition_name: str) -> List[str]:
    """Return company segments linked to an acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        A list of company-segment names associated with the acquisition.  This
        information is *not* required to solve the tax-deductibility task but
        may provide additional context.
    """

    return list_company_segments_for_acquisition(acquisition_name)


@_make_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions stored in the database.

    Returns:
        Alphabetically-sorted list of acquisition names available in the DB.  
        Mainly provided as distraction.
    """

    return list_all_acquisitions()


TOOLS = [
    list_acquisition_asset_allocations_tool,
    get_acquisition_jurisdiction_tool,
    is_asset_category_deductible_in_jurisdiction_tool,
    get_currency_to_usd_rate_tool,
    list_company_segments_for_acquisition_tool,
    list_all_acquisitions_tool,
]

###############################################################################
# Deterministic fallback path (offline mode) – useful for automated tests    #
###############################################################################
from tools_augmented import (
    list_acquisition_asset_allocations as _allocs,
    get_acquisition_jurisdiction as _jur,
    is_asset_category_deductible_in_jurisdiction as _ded,
    get_currency_to_usd_rate as _fx,
)

def _deterministic_answer(acquisition_name: str = "PayPros") -> str:
    """Compute the answer without an LLM – used when *model_name* == "offline"."""

    allocations = _allocs(acquisition_name)
    total_usd = 0.0
    deductible_usd = 0.0
    jurisdiction = _jur(acquisition_name)

    for row in allocations:
        usd_amt = row["amount"] * _fx(row["currency"])
        total_usd += usd_amt
        if _ded(row["category"], jurisdiction):
            deductible_usd += usd_amt

    pct = (deductible_usd / total_usd) * 100 if total_usd else 0.0
    return f"{pct:.1f}%"


###############################################################################
# Helper to build the smolagents ToolCallingAgent                            #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=10, return_full_result=True)


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the PayPros tax-deductibility agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # OFFLINE deterministic path – bypass the LLM entirely
    if args.model_name.lower() in {"offline", "offline_deterministic", "dummy"}:
        final_answer = _deterministic_answer()
        verbose_payload = {
            "mode": "offline_deterministic",
            "reasoning": "Computed with built-in deterministic solver; no LLM used.",
            "answer": final_answer,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_payload = {
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
            ],
            "answer": final_answer,
        }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
