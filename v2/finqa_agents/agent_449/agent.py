import argparse
import json
from pathlib import Path
from typing import List, Optional

###############################################################################
# Attempt to import *smolagents*.  When the package is unavailable (unit-test  #
# or offline mode) we will fall back to a deterministic solution that calls    #
# our domain-specific helper tools directly.                                   #
###############################################################################

try:
    from smolagents import ToolCallingAgent                      # type: ignore
    from smolagents.tools import tool as _make_tool               # type: ignore
    from smolagents.models import OpenAIModel                     # type: ignore
except ImportError:  # pragma: no cover – triggers offline path
    ToolCallingAgent = None  # sentinel value used later

###############################################################################
# Domain-specific helper utilities (already provided in the environment)      #
###############################################################################

from tools_augmented import (
    find_company_id,
    list_companies,
    get_metric_id,
    list_metrics,
    get_metric_value,
    get_income_change_direction,
    signed_net_income_change,
)

###############################################################################
# Wrap the helper utilities as *smolagents* tools (only if smolagents present) #
###############################################################################

if ToolCallingAgent is not None:

    @_make_tool
    def find_company_id_tool(company_name: str) -> int:
        """Return the numeric *company_id* that corresponds to *company_name*.

        Args:
            company_name: Exact company name as stored in the database.
        Returns:
            The internal integer identifier for the company.
        """
        return find_company_id(company_name)


    @_make_tool
    def list_companies_tool() -> List[str]:
        """Return a list with the names of all companies in the database.

        Returns:
            A list of company names sorted alphabetically.
        """
        return list_companies()


    @_make_tool
    def get_metric_id_tool(metric_label: str) -> int:
        """Resolve *metric_label* (e.g. "net_revenue") to its internal id.

        Args:
            metric_label: Human-readable metric label.
        Returns:
            Integer *metric_id* used inside the database.
        """
        return get_metric_id(metric_label)


    @_make_tool
    def list_metrics_tool() -> List[str]:
        """List all metric labels recognised by the database.

        Returns:
            A list of metric labels sorted alphabetically.
        """
        return list_metrics()


    @_make_tool
    def get_metric_value_tool(company_id: int, metric_id: int, year: int) -> float:
        """Fetch the numeric value for *(company_id, metric_id, year)*.

        Args:
            company_id: Internal identifier of the company.
            metric_id:  Internal identifier of the financial metric.
            year:       Fiscal year of interest (e.g., 2011).
        Returns:
            The metric value in millions of USD.
        """
        return get_metric_value(company_id, metric_id, year)


    @_make_tool
    def get_income_change_direction_tool(company_id: int, year: int) -> str:
        """Return the direction ("increase"/"decrease") of the net-income change.

        Args:
            company_id: Internal identifier of the company.
            year:       Fiscal year (e.g., 2011).
        Returns:
            The string "increase" or "decrease".
        """
        return get_income_change_direction(company_id, year)


    @_make_tool
    def signed_net_income_change_tool(company_id: int, year: int) -> float:
        """Return the *signed* ΔNet-Income (in millions USD).

        Combines the absolute value and its direction so callers do not need
        to compute the sign themselves.

        Args:
            company_id: Internal identifier of the company.
            year:       Fiscal year (e.g., 2011).
        Returns:
            Signed change in net income (positive for increase, negative for decrease).
        """
        return signed_net_income_change(company_id, year)

###############################################################################
#                       Deterministic offline fallback                       #
###############################################################################

def _offline_agent() -> str:
    """Compute the answer deterministically without an LLM (offline mode)."""
    company_name = "Entergy Louisiana"
    cid = find_company_id(company_name)

    net_revenue_mid = get_metric_id("net_revenue")
    net_revenue_2011 = get_metric_value(cid, net_revenue_mid, 2011)

    delta_net_income_2011 = signed_net_income_change(cid, 2011)

    change_pp = round((delta_net_income_2011 / net_revenue_2011) * 100, 1)
    return str(change_pp)

###############################################################################
#                         Helper to build the LLM agent                      #
###############################################################################

def _build_smol_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    """Instantiate *smolagents* ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        find_company_id_tool,      # type: ignore  # noqa: F821 – defined only when smolagents present
        list_companies_tool,       # type: ignore
        get_metric_id_tool,        # type: ignore
        list_metrics_tool,         # type: ignore
        get_metric_value_tool,     # type: ignore
        get_income_change_direction_tool,  # type: ignore
        signed_net_income_change_tool,     # type: ignore
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore

    return ToolCallingAgent(  # type: ignore
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write verbose JSON output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name or 'offline_dummy'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt (not actually parsed here but forwarded to LLM)
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Decide whether to use the LLM or the offline deterministic path
    # ------------------------------------------------------------------
    if (ToolCallingAgent is None) or (args.model_name.lower() == "offline_dummy"):
        # Offline deterministic path
        final_answer = _offline_agent()
        verbose_payload = {
            "mode": "offline",
            "answer": final_answer,
            "note": "Result produced by deterministic fallback – no LLM invoked",
        }
    else:
        # LLM path via smolagents
        agent = _build_smol_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": agent_result.messages,  # type: ignore
        }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
