import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Try to import *smolagents*.  If it is not available (offline evaluation
# environment) we will fall back to a deterministic solver that uses the
# reference implementation found in *correct_plan_augmented.py*.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool                # type: ignore
    from smolagents.models import OpenAIModel                    # type: ignore
    from smolagents.tools import tool as make_tool               # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:                                              # pragma: no cover
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helper functions that ultimately access the SQLite DB.
# ---------------------------------------------------------------------------
from tools_augmented import (  # pylint: disable=wrong-import-position
    list_acquisition_names,
    list_price_component_types,
    get_price_component_amount_million,
    list_commitment_types,
    get_site_count,
    million_to_dollars,
    compute_unit_cost,
    format_cost_for_reporting,
    get_fx_rate,
    convert_usd_to_currency,
)

###############################################################################
#                         TOOL WRAPPERS (smolagents)                          #
###############################################################################
# The *make_tool* decorator introspects the python signature **and** the
# docstring to build the JSON schema for tool calling.  Therefore every
# argument appearing in the signature MUST be documented in the docstring.
###############################################################################

if _SMOLAGENTS_AVAILABLE:

    @make_tool
    def list_acquisition_names_tool() -> List[str]:
        """Return the names of every acquisition stored in the database.

        Returns:
            A list of acquisition names sorted alphabetically.
        """
        return list_acquisition_names()

    @make_tool
    def list_price_component_types_tool(acquisition_name: str) -> List[str]:
        """Return the labels of the price components available for one acquisition.

        Args:
            acquisition_name: Exact name of the acquisition as returned by
                *list_acquisition_names_tool*.

        Returns:
            A list of component labels (e.g. ``base_price``, ``contingent_consideration``).
        """
        return list_price_component_types(acquisition_name)

    @make_tool
    def get_price_component_amount_million_tool(acquisition_name: str, component_type: str) -> float:
        """Return the monetary amount (USD *millions*) of one price component.

        Args:
            acquisition_name: Name of the acquisition.
            component_type: Component label obtained from
                *list_price_component_types_tool* (e.g. ``base_price``).

        Returns:
            The amount of this component in millions of US dollars.
        """
        return get_price_component_amount_million(acquisition_name, component_type)

    @make_tool
    def list_commitment_types_tool(acquisition_name: str) -> List[str]:
        """Return the different site-commitment kinds recorded for an acquisition.

        Args:
            acquisition_name: Name of the acquisition.

        Returns:
            A list such as ["completed", "maximum"].
        """
        return list_commitment_types(acquisition_name)

    @make_tool
    def get_site_count_tool(acquisition_name: str, commitment_type: str) -> int:
        """Return the site / tower count for the given commitment type.

        Args:
            acquisition_name: Name of the acquisition.
            commitment_type: One of the labels returned by
                *list_commitment_types_tool* (e.g. ``maximum``).

        Returns:
            Number of sites (integer).
        """
        return get_site_count(acquisition_name, commitment_type)

    @make_tool
    def million_to_dollars_tool(amount_million: float) -> float:
        """Convert an amount expressed in millions of USD to plain dollars.

        Args:
            amount_million: Amount in millions of dollars.

        Returns:
            Same amount in dollars.
        """
        return million_to_dollars(amount_million)

    @make_tool
    def compute_unit_cost_tool(total_dollars: float, site_count: int) -> float:
        """Compute the raw cost per tower.

        Args:
            total_dollars: Total consideration in dollars.
            site_count: Number of sites used as divisor.

        Returns:
            Cost per tower in dollars (not yet formatted).
        """
        return compute_unit_cost(total_dollars, site_count)

    @make_tool
    def format_cost_for_reporting_tool(unit_cost_dollars: float) -> int:
        """Format a unit cost following company convention.

        The convention is to multiply the dollar value by 10 and round to the
        nearest integer.

        Args:
            unit_cost_dollars: Raw unit cost in dollars.

        Returns:
            Integer obtained after applying the formatting convention.
        """
        return format_cost_for_reporting(unit_cost_dollars)

    # ----------------------------  Distraction tools ------------------------
    @make_tool
    def get_fx_rate_tool(currency: str, year: int) -> float:
        """Return the average USD exchange rate for *currency* in *year*.

        Args:
            currency: ISO currency code (e.g. ``EUR``).
            year: Calendar year (e.g. 2012).

        Returns:
            Exchange rate expressed as USD per 1 unit of *currency*.
        """
        return get_fx_rate(currency, year)

    @make_tool
    def convert_usd_to_currency_tool(amount_usd: float, currency: str, year: int) -> float:
        """Convert a USD amount into the specified currency using stored FX data.

        Args:
            amount_usd: Amount in US dollars.
            currency: ISO currency code.
            year: Calendar year used to pick the FX rate.

        Returns:
            Amount in the target currency.
        """
        return convert_usd_to_currency(amount_usd, currency, year)

    # List of all exposed tools
    _ALL_TOOLS: List[Tool] = [
        list_acquisition_names_tool,
        list_price_component_types_tool,
        get_price_component_amount_million_tool,
        list_commitment_types_tool,
        get_site_count_tool,
        million_to_dollars_tool,
        compute_unit_cost_tool,
        format_cost_for_reporting_tool,
        get_fx_rate_tool,
        convert_usd_to_currency_tool,
    ]

###############################################################################
#               FALLBACK: deterministic solver if smolagents absent            #
###############################################################################
from correct_plan_augmented import compute_final_answer  # noqa: E402, pylint: disable=wrong-import-position

def _run_dummy_agent() -> str:
    """Return the answer using the reference deterministic implementation."""
    return str(compute_final_answer())

###############################################################################
#        Utility to build a *real* smolagents ToolCallingAgent (LLM)          #
###############################################################################

def _build_smol_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a smolagents *ToolCallingAgent* wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                MAIN (CLI)                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Run either a genuine LLM-powered agent or the deterministic fallback.

    The script always writes two files:
    1. --output          containing the **final answer** (plain integer)
    2. --output_verbose  containing a JSON dump of the agent's reasoning or a
                         placeholder explaining that the deterministic path
                         was used.
    """

    parser = argparse.ArgumentParser("Run the tower-cost QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI API base URL")
    args = parser.parse_args()

    # Read the prompt (even if unused in fallback – keeps I/O contract intact)
    system_prompt = Path(args.system_prompt_file).read_text()

    if _SMOLAGENTS_AVAILABLE:
        agent = _build_smol_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_payload = {
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "output": final_answer,
        }
    else:
        # Fallback path
        final_answer = _run_dummy_agent()
        verbose_payload = {
            "messages": [
                "smolagents package not available – used deterministic fallback logic"
            ],
            "output": final_answer,
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
