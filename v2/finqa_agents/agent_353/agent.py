import argparse
import json
from pathlib import Path
from typing import Optional, List

###############################################################################
# Agent for answering the "S&P 500 growth" task                             #
# ---------------------------------------------------------------------------#
# Two execution modes are supported                                           #
# 1. "noop" model   – deterministic path without an LLM (used by the tests)  #
# 2. Any LLM model – routed through *smolagents* ToolCallingAgent             #
###############################################################################

def _solve_via_direct_plan() -> str:
    """Deterministic solution that bypasses the LLM and tools layer.

    This branch is selected when the script is invoked with
    ``--model_name noop``.  It enables the evaluation harness to run quickly
    without external API calls while still exercising the tool-chain logic.
    """

    from tools_augmented import (
        find_index_id,
        get_valuation_by_index_id,
        calculate_percentage_growth,
    )

    sp500_id = find_index_id("s&p 500")
    start_val = get_valuation_by_index_id(sp500_id, "2007-12-31")
    end_val = get_valuation_by_index_id(sp500_id, "2012-12-31")
    pct = calculate_percentage_growth(start_val, end_val)
    return f"{pct:.2f}%"


###############################################################################
# LLM mode – build a smolagents ToolCallingAgent                              #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a *smolagents* agent wired to our domain tools."""

    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    # Domain-specific back-end functions
    from tools_augmented import (
        find_index_id,
        get_valuation_by_index_id,
        calculate_percentage_growth,
        list_indices_by_category,
        get_latest_available_valuation,
    )

    # ---------------------------------------------------------------------
    # Tool wrappers – each must include *type hints* for smolagents         #
    # ---------------------------------------------------------------------

    @_tool
    def find_index_id_tool(index_name: str) -> int:  # noqa: D401
        """Return the internal numeric identifier for *index_name*.

        Args:
            index_name (str): Human-readable index name (case-insensitive).
        Returns:
            int: Primary-key of the index inside the DB.
        """
        return find_index_id(index_name)

    @_tool
    def get_valuation_by_index_id_tool(index_id: int, valuation_date: str) -> float:  # noqa: E501
        """Fetch the cumulative-return value for *(index_id, valuation_date)*.

        Args:
            index_id (int): Identifier obtained from ``find_index_id_tool``.
            valuation_date (str): Date in ``YYYY-MM-DD`` format.
        Returns:
            float: Cumulative-return figure stored in the DB.
        """
        return get_valuation_by_index_id(index_id, valuation_date)

    @_tool
    def calculate_percentage_growth_tool(start_value: float, end_value: float) -> float:  # noqa: E501
        """Compute percentage growth between *start_value* and *end_value*.

        Args:
            start_value (float): Value at the beginning of the period.
            end_value (float): Value at the end of the period.
        Returns:
            float: Percentage change ``((end − start) / start) * 100``.
        """
        return calculate_percentage_growth(start_value, end_value)

    @_tool
    def list_indices_by_category_tool(category: str) -> List[str]:
        """List all index names that belong to *category*.

        Args:
            category (str): Category label such as "equity" or "crypto".
        Returns:
            List[str]: Index names under the specified category.
        """
        return list_indices_by_category(category)

    @_tool
    def get_latest_available_valuation_tool(index_name: str) -> float:
        """Return the most recent valuation entry for *index_name*.

        Args:
            index_name (str): Human-readable index name.
        Returns:
            float: Latest valuation value stored for the index.
        """
        return get_latest_available_valuation(index_name)

    tool_objects = [
        find_index_id_tool,
        get_valuation_by_index_id_tool,
        calculate_percentage_growth_tool,
        list_indices_by_category_tool,  # distractor
        get_latest_available_valuation_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main():  # noqa: D401
    """Run the agent and write both the plain answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # Deterministic (non-LLM) path
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "noop":
        final_answer = _solve_via_direct_plan()
        verbose_payload = {
            "mode": "noop",
            "output": final_answer,
            "messages": [],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "output": final_answer,
            "messages": [str(m) for m in result.messages],
        }

    # ---------------------------------------------------------------------
    # Persist artefacts
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
