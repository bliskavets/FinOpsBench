import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_berths_at_year,
    list_ship_ids_delivered_between,
    get_ship_capacity_by_id,
    list_scrapped_ship_ids_between,   # distractor
    get_removed_berths_by_scrap_id,   # distractor
    get_parent_company,               # distractor
)

###############################################################################
# OFF-LINE (deterministic) SOLUTION – handy for local tests or when no API key
###############################################################################

def _solve_offline() -> str:
    """Return the numeric answer **without** calling an LLM.

    The computation mirrors the logic in *correct_plan_augmented.py*:

    1. Fetch total berths at year-end 2013.
    2. List ship IDs delivered 2014-2018 (inclusive).
    3. Sum the incremental berths for those ships.
    4. Express that addition as a percentage of the 2013 baseline and round
       to a single decimal place.
    """
    baseline = get_total_berths_at_year(2013)
    ship_ids = list_ship_ids_delivered_between(2014, 2018)
    added = sum(get_ship_capacity_by_id(sid) for sid in ship_ids)
    pct_increase = round(added / baseline * 100, 1)
    return f"{pct_increase}%"

###############################################################################
# LLM EXECUTION PATH  – implemented with *smolagents* ToolCallingAgent
###############################################################################

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> str:
    """Run an LLM-driven agent able to call tools and return its answer.

    Parameters
    ----------
    system_prompt : str
        Full prompt shown to the agent (scenario, tools, question).
    model_name : str
        Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
    api_key : Optional[str]
        OpenAI-compatible API key (``None`` if already set in env).
    api_base : Optional[str]
        Alternative base URL for the API.

    Returns
    -------
    str
        The agent’s final answer, stripped of whitespace.
    """
    # Lazy import so that offline mode works even if *smolagents* is absent.
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore

    # ---------------------------------------------------------------------
    # Tool wrappers with Google-style docstrings – required by *smolagents*
    # ---------------------------------------------------------------------

    @_make_tool
    def get_total_berths_at_year_tool(year: int) -> int:
        """Return global cruise-fleet berths at a specific year-end.

        Args:
            year: Calendar year whose year-end berth total is requested.

        Returns:
            Total number of berths available globally at the end of *year*.
        """
        return get_total_berths_at_year(year)

    @_make_tool
    def list_ship_ids_delivered_between_tool(start_year: int, end_year: int) -> List[int]:
        """List IDs of ships delivered within an inclusive year range.

        Args:
            start_year: First year of the window (inclusive).
            end_year: Last year of the window (inclusive).

        Returns:
            Sorted list of ship-ID integers scheduled for delivery in the
            specified period.
        """
        return list_ship_ids_delivered_between(start_year, end_year)

    @_make_tool
    def get_ship_capacity_by_id_tool(ship_id: int) -> int:
        """Return incremental berths contributed by a delivered ship.

        Args:
            ship_id: Primary-key ID of the ship in the *ship_deliveries* table.

        Returns:
            Additional berths that the ship adds to the fleet.
        """
        return get_ship_capacity_by_id(ship_id)

    # ---------------- Distractor tools (not required for correct answer) ----

    @_make_tool
    def list_scrapped_ship_ids_between_tool(start_year: int, end_year: int) -> List[int]:
        """Return IDs of ships scrapped within the given year range.

        Args:
            start_year: First year in range (inclusive).
            end_year: Last year in range (inclusive).

        Returns:
            IDs of scrapped ships.
        """
        return list_scrapped_ship_ids_between(start_year, end_year)

    @_make_tool
    def get_removed_berths_by_scrap_id_tool(scrap_id: int) -> int:
        """Return berths removed when a ship was retired.

        Args:
            scrap_id: ID from the *ship_scrappings* table.

        Returns:
            Number of berths removed from active service.
        """
        return get_removed_berths_by_scrap_id(scrap_id)

    @_make_tool
    def get_parent_company_tool(company: str) -> str:
        """Return the parent company of a cruise brand (pure distraction).

        Args:
            company: Brand / operating-company name (case sensitive).

        Returns:
            Name of the parent company.
        """
        return get_parent_company(company)

    # Bundle the wrapped callables for the agent
    tool_objs = [
        get_total_berths_at_year_tool,
        list_ship_ids_delivered_between_tool,
        get_ship_capacity_by_id_tool,
        list_scrapped_ship_ids_between_tool,  # distractor
        get_removed_berths_by_scrap_id_tool,  # distractor
        get_parent_company_tool,              # distractor
    ]

    # Build model + agent
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tool_objs, model=model, max_steps=10)

    result = agent.run(system_prompt)

    # smolagents returns different attrs depending on version
    answer_text = getattr(result, "output", getattr(result, "text", str(result)))
    return answer_text.strip()

###############################################################################
# CLI ENTRY-POINT
###############################################################################

def main() -> None:
    """Parse CLI args, run the agent (LLM or offline) and save outputs."""
    parser = argparse.ArgumentParser(description="Run the cruise-capacity QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    if args.model_name.lower() == "offline":
        final_answer = _solve_offline()
        verbose_payload = {"mode": "offline", "reasoning": "Deterministic arithmetic."}
    else:
        final_answer = _run_llm_agent(
            system_prompt=system_prompt,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        verbose_payload = {"mode": "llm", "model": args.model_name}

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload))


if __name__ == "__main__":
    main()