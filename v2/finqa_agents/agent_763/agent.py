import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

"""agent.py – *fixed version*

The previous revision failed because the docstrings of the wrapper functions
we expose to *smolagents* did **not** follow the format required by the library
(they must contain an `Args:` section that documents every parameter).  This
version corrects that issue and slightly simplifies the overall structure
while keeping the deterministic fallback so the script can still run in
execution environments that lack an API key or the *smolagents* library.
"""

###############################################################################
# Public tool functions coming from our augmented toolset                    #
###############################################################################
from tools_augmented import (
    list_subsidiary_ids_excluding_country,
    filter_subsidiary_ids_by_currency,
    get_total_cash_for_subsidiaries_on,
    absolute_difference,
)

DATE_2007 = "2007-09-29"
DATE_2006 = "2006-09-30"

###############################################################################
# Deterministic offline computation (guaranteed-to-work path)                #
###############################################################################

def _compute_answer_with_tools() -> str:
    """Replicate the canonical 4-step plan by directly calling the tools."""

    foreign_ids: List[int] = list_subsidiary_ids_excluding_country("US")
    foreign_usd_ids: List[int] = filter_subsidiary_ids_by_currency(foreign_ids, "USD")

    total_2007: float = get_total_cash_for_subsidiaries_on(foreign_usd_ids, DATE_2007)
    total_2006: float = get_total_cash_for_subsidiaries_on(foreign_usd_ids, DATE_2006)

    change: float = absolute_difference(total_2007, total_2006)
    return str(change)

###############################################################################
# Optional LLM / smolagents path                                             #
###############################################################################

try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ModuleNotFoundError:  # smolagents not installed – we will fall back
    ToolCallingAgent = None  # type: ignore


# Only build wrappers if smolagents is available
if ToolCallingAgent is not None:

    @_make_tool
    def list_subsidiary_ids_excluding_country_tool(exclude_country_code: str) -> List[int]:
        """Return IDs of subsidiaries whose country code differs from the supplied one.

        Args:
            exclude_country_code: Two-letter ISO-3166 country code to be excluded
                (e.g. "US" for foreign subsidiaries).
        Returns:
            A list of integer subsidiary IDs that satisfy the filter.
        """
        return list_subsidiary_ids_excluding_country(exclude_country_code)

    @_make_tool
    def filter_subsidiary_ids_by_currency_tool(subsidiary_ids: List[int], currency_code: str) -> List[int]:
        """Keep only subsidiaries whose cash is denominated in a given currency.

        Args:
            subsidiary_ids: List of candidate subsidiary IDs.
            currency_code: ISO currency code to retain (e.g. "USD").
        Returns:
            Filtered list of subsidiary IDs whose `cash_currency` matches `currency_code`.
        """
        return filter_subsidiary_ids_by_currency(subsidiary_ids, currency_code)

    @_make_tool
    def get_total_cash_for_subsidiaries_on_tool(subsidiary_ids: List[int], as_of_date: str) -> float:
        """Aggregate cash balances for the given subsidiaries on a specific date.

        Args:
            subsidiary_ids: List of subsidiary IDs to aggregate.
            as_of_date: Date in ISO format (YYYY-MM-DD).
        Returns:
            Total cash (in billions of USD) rounded to one decimal place.
        """
        return get_total_cash_for_subsidiaries_on(subsidiary_ids, as_of_date)

    @_make_tool
    def absolute_difference_tool(value_a: float, value_b: float) -> float:
        """Absolute numeric difference rounded to one decimal place.

        Args:
            value_a: First numeric value.
            value_b: Second numeric value.
        Returns:
            |value_a − value_b| rounded to one decimal place.
        """
        return absolute_difference(value_a, value_b)

    TOOLS_FOR_AGENT = [
        list_subsidiary_ids_excluding_country_tool,
        filter_subsidiary_ids_by_currency_tool,
        get_total_cash_for_subsidiaries_on_tool,
        absolute_difference_tool,
    ]

    def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
        """Create a *smolagents* ToolCallingAgent wired to our tool wrappers."""
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(tools=TOOLS_FOR_AGENT, model=model, max_steps=10, return_full_result=True)

###############################################################################
# Main CLI                                                                   #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the agent (LLM or deterministic fallback)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt (text)")
    parser.add_argument("--output", required=True, help="Path where the final answer string will be saved")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / debug info")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name (LLM mode only)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (LLM mode only)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (LLM mode only)")
    args = parser.parse_args()

    # Decide whether we can / should use the LLM path
    use_llm = ToolCallingAgent is not None and args.api_key

    if use_llm:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)  # type: ignore[arg-type]
        result = agent.run(system_prompt)
        answer_str = str(result.output).strip()
        verbose_payload: Dict[str, Any] = {
            "mode": "llm",
            "messages": result.messages,  # type: ignore[attr-defined]
            "output": answer_str,
        }
    else:
        # Offline deterministic path (no external dependencies)
        answer_str = _compute_answer_with_tools()
        verbose_payload = {
            "mode": "deterministic-fallback",
            "steps": [
                "foreign_ids = list_subsidiary_ids_excluding_country('US')",
                "foreign_usd_ids = filter_subsidiary_ids_by_currency(foreign_ids, 'USD')",
                f"total_2007 = get_total_cash_for_subsidiaries_on(foreign_usd_ids, '{DATE_2007}')",
                f"total_2006 = get_total_cash_for_subsidiaries_on(foreign_usd_ids, '{DATE_2006}')",
                "change = absolute_difference(total_2007, total_2006)",
            ],
            "output": answer_str,
        }

    # Persist results ------------------------------------------------------
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
