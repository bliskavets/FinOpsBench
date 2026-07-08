import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_fiscal_year_id,
    get_component_amount,
    compute_difference,
    list_company_tickers,
    get_full_balance_breakdown,
    random_nonfinancial_fact,
)


###############################################################################
# OFFLINE "MOCK" EXECUTION PATH (no LLM required)                             #
###############################################################################

def _mock_answer() -> str:
    """Return the correct answer via direct function calls (no LLM used)."""

    ticker = "SNPS"
    fy_2010 = find_fiscal_year_id(ticker, 2010)
    fy_2011 = find_fiscal_year_id(ticker, 2011)
    bal_2010 = get_component_amount(fy_2010, "closing_balance")
    bal_2011 = get_component_amount(fy_2011, "closing_balance")
    return str(compute_difference(bal_2011, bal_2010))


###############################################################################
# LLM EXECUTION PATH – uses smolagents.ToolCallingAgent                       #
###############################################################################

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
):
    """Build a ToolCallingAgent and run it on the given *system_prompt*.

    Parameters
    ----------
    system_prompt : str
        The full prompt supplied to the LLM-backed agent.
    model_name : str
        Model identifier understood by smolagents.models.OpenAIModel.
    api_key : str | None
        Provider API key (if required by the runtime environment).
    api_base : str | None
        Optional custom API base URL.

    Returns
    -------
    smolagents.agents.AgentRunResult
        The object returned by `agent.run(...)`.
    """

    # Lazy import so the file can still be executed in mock mode when the
    # smolagents package is not installed.
    try:
        from smolagents.tools import tool as _tool  # noqa: WPS433 (dynamic import)
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required for LLM execution. "
            "Install it with `pip install smolagents` or run with --model_name mock."
        ) from exc

    # ---------------------------------------------------------------------
    # ░░░ Wrap domain functions with the @tool decorator ░░░
    # ---------------------------------------------------------------------

    @_tool
    def find_fiscal_year_id_tool(ticker: str, year: int) -> int:  # noqa: D401
        """Return the internal fiscal-year identifier.

        Args:
            ticker: Stock ticker symbol (e.g., "SNPS").
            year:   Fiscal year that ends on 31-Oct-<year>.
        Returns:
            The primary-key *fy_id* corresponding to *(ticker, year)*.
        """
        return find_fiscal_year_id(ticker, year)

    @_tool
    def get_component_amount_tool(fy_id: int, component_name: str) -> int:  # noqa: D401
        """Fetch a balance-sheet *component* amount in thousands of USD.

        Args:
            fy_id:          Internal fiscal-year identifier.
            component_name: Component label (e.g., "closing_balance").
        Returns:
            Monetary amount (in thousands of USD) for the requested component.
        """
        return get_component_amount(fy_id, component_name)

    @_tool
    def compute_difference_tool(minuend: int, subtrahend: int) -> int:  # noqa: D401
        """Return *minuend − subtrahend*.

        Args:
            minuend:    The value to subtract *from*.
            subtrahend: The value that will be subtracted.
        Returns:
            Arithmetic difference *minuend − subtrahend*.
        """
        return compute_difference(minuend, subtrahend)

    # ––––––––––––––– Distractor utilities (not needed for optimal plan) ––––––
    @_tool
    def list_company_tickers_tool() -> List[str]:  # noqa: D401
        """List all ticker symbols present in the database.

        Returns:
            A list of stock ticker strings (e.g., ["ACME", "SNPS", ...]).
        """
        return list_company_tickers()

    @_tool
    def get_full_balance_breakdown_tool(ticker: str, year: int) -> Dict[str, int]:  # noqa: D401
        """Return every balance component for *ticker*, *year*.

        Args:
            ticker: Stock ticker symbol.
            year:   Fiscal reporting year.
        Returns:
            Mapping from component names to amounts (in thousands USD).
        """
        return get_full_balance_breakdown(ticker, year)

    @_tool
    def random_nonfinancial_fact_tool() -> str:  # noqa: D401
        """Return an unrelated fun fact (pure distraction)."""
        return random_nonfinancial_fact()

    tools = [
        find_fiscal_year_id_tool,
        get_component_amount_tool,
        compute_difference_tool,
        list_company_tickers_tool,
        get_full_balance_breakdown_tool,
        random_nonfinancial_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)
    return agent.run(system_prompt)


###############################################################################
# MAIN CLI ENTRY-POINT                                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the financial Q&A agent and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the Synopsys goodwill Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file with the agent's reasoning steps & tool calls",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="LLM model identifier (‘mock’ to run without an LLM)",
    )
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution path ------------------------------------------------
    if args.model_name.lower() == "mock":
        final_answer = _mock_answer()
        verbose_payload = {
            "mode": "mock",
            "steps": [
                "find_fiscal_year_id → fy_2010 & fy_2011",
                "get_component_amount → bal_2010 & bal_2011",
                "compute_difference → net_change",
            ],
            "output": final_answer,
        }
    else:
        run_result = _run_llm_agent(
            system_prompt=system_prompt,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        final_answer = str(run_result.output).strip()

        # Guarantee JSON serialisability of messages
        try:
            json.dumps(run_result.messages)
            messages_serialisable = run_result.messages
        except TypeError:
            messages_serialisable = [str(m) for m in run_result.messages]

        verbose_payload = {
            "mode": "llm",
            "messages": messages_serialisable,
            "output": final_answer,
        }

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
