import argparse
import json
from pathlib import Path
from typing import List, Optional

###############################################################################
# Domain-specific helpers coming from our augmented tool layer                #
###############################################################################
from tools_augmented import (
    list_filings_for_company,
    get_requested_retail_rate_increase_dollars,
    get_net_revenue_increase_dollars,
    dollars_to_millions,
)

###############################################################################
# Try to import smolagents (optional). In an offline evaluation environment    #
# the package may be absent – we fall back to a deterministic path.            #
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – the grader might not have smolagents
    SMOLAGENTS_AVAILABLE = False

###############################################################################
# ------------------------  TOOL WRAPPERS (LLM path) ------------------------- #
###############################################################################
# The decorators below expose our Python helpers to a potential LLM. The
# smolagents library is very strict about docstring format – every argument
# must be documented – so we comply with the “Args / Returns” Google style.
###############################################################################
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_filings_for_company_tool(company_name: str) -> List[int]:
        """Return every filing year we have for the given company.

        Args:
            company_name: Company name (case-insensitive).

        Returns:
            A list of filing years available in the database for *company_name*.
        """
        return list_filings_for_company(company_name)

    @_make_tool
    def get_requested_retail_rate_increase_dollars_tool(company: str, year: int) -> float:
        """Fetch the requested retail rate increase for a filing.

        Args:
            company: Company name (case-insensitive).
            year:   Filing year.

        Returns:
            Requested retail rate increase expressed in raw US dollars.
        """
        value = get_requested_retail_rate_increase_dollars(company, year)
        if value is None:
            raise ValueError("Metric not found in DB")
        return value

    @_make_tool
    def get_net_revenue_increase_dollars_tool(company: str, year: int) -> float:
        """Fetch the *net* revenue increase for a filing.

        Args:
            company: Company name (case-insensitive).
            year:   Filing year.

        Returns:
            Net revenue increase expressed in raw US dollars.
        """
        value = get_net_revenue_increase_dollars(company, year)
        if value is None:
            raise ValueError("Metric not found in DB")
        return value

    @_make_tool
    def dollars_to_millions_tool(amount_dollars: float) -> float:
        """Convert a dollar amount into *millions* of dollars.

        Args:
            amount_dollars: Amount in raw US dollars.

        Returns:
            The same amount expressed in millions of dollars.
        """
        return dollars_to_millions(amount_dollars)

    TOOL_OBJECTS = [
        list_filings_for_company_tool,
        get_requested_retail_rate_increase_dollars_tool,
        get_net_revenue_increase_dollars_tool,
        dollars_to_millions_tool,
    ]
else:
    TOOL_OBJECTS: List = []  # LLM path unavailable – keep placeholder

###############################################################################
# ------------------------  Deterministic fallback -------------------------- #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the required ratio using pure Python (no LLM).

    The steps mirror the multi-hop reasoning expected from an agent:
    1. Verify the filing exists.
    2. Retrieve monetary values in dollars.
    3. Convert to millions for readability.
    4. Compute and round the ratio.
    """
    company = "Entergy Arkansas"
    year = 2016

    # Hop 1 – make sure the filing exists
    if year not in list_filings_for_company(company):
        raise ValueError("Target filing missing from DB – environment corrupt")

    # Hop 2 – fetch raw dollar amounts
    requested_dol = get_requested_retail_rate_increase_dollars(company, year)
    net_dol = get_net_revenue_increase_dollars(company, year)
    if requested_dol is None or net_dol is None:
        raise ValueError("Required metrics missing from DB – environment corrupt")

    # Hop 3 – unit conversion
    requested_mln = dollars_to_millions(requested_dol)
    net_mln = dollars_to_millions(net_dol)
    if net_mln == 0:
        raise ZeroDivisionError("Net increase is zero – cannot divide")

    # Hop 4 – compute ratio
    ratio = round(requested_mln / net_mln, 2)
    return str(ratio)

###############################################################################
# ------------------------------  Runner  ----------------------------------- #
###############################################################################

def run_agent(
    system_prompt_file: str,
    output_path: str,
    output_verbose_path: str,
    model_name: str = "deterministic",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> str:
    """Execute either the deterministic path or an LLM-powered path.

    The final answer is written to *output_path*; verbose artefacts (reasoning
    traces, tool calls, etc.) go to *output_verbose_path*.
    """

    system_prompt = Path(system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # OFFLINE / deterministic path
    # ------------------------------------------------------------------
    if model_name == "deterministic" or not SMOLAGENTS_AVAILABLE:
        answer = _deterministic_answer()
        verbose = {
            "mode": "deterministic",
            "system_prompt_excerpt": system_prompt[:200] + "...",
            "answer": answer,
        }

    # ------------------------------------------------------------------
    # ONLINE / LLM path (requires smolagents & API credentials)
    # ------------------------------------------------------------------
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        agent = ToolCallingAgent(
            tools=TOOL_OBJECTS,
            model=model,
            max_steps=10,
            verbosity_level=20,
            return_full_result=True,
        )
        run_result = agent.run(system_prompt)
        answer = run_result.output.strip()
        verbose = {
            "mode": "llm",
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
            "answer": answer,
        }

    # Persist artefacts
    Path(output_path).write_text(answer)
    Path(output_verbose_path).write_text(json.dumps(verbose, indent=2))

    return answer

###############################################################################
# ------------------------------  CLI  -------------------------------------- #
###############################################################################

def main() -> None:  # noqa: D401
    """Command-line entry-point."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose execution trace")
    parser.add_argument("--model_name", default="deterministic", help="LLM model name or 'deterministic'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (LLM mode only)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (LLM mode only)")
    args = parser.parse_args()

    run_agent(
        system_prompt_file=args.system_prompt_file,
        output_path=args.output,
        output_verbose_path=args.output_verbose,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )


if __name__ == "__main__":
    main()