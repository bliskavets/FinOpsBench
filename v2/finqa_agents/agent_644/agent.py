import argparse
import json
from pathlib import Path
from typing import List, Optional

#############################
#  Optional – LLM back-end  #
#############################
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    SMOLAGENTS_OK = True
except Exception:  # pragma: no cover – smolagents might be absent in CI
    SMOLAGENTS_OK = False

#########################################
#  Domain–specific low-level functions  #
#########################################
# Import ONLY the tools actually defined in our augmented toolset
from tools_augmented import (
    get_country_ids_by_type,
    sites_built_for_country,
    total_sites_for_countries,
    list_regions,
    get_countries_in_region,
    is_country_domestic,
)

#################################################
#  Tool wrappers (with exhaustive doc-strings)   #
#################################################
# NOTE:  smolagents insists that every parameter appearing in the Python
#        signature is *also* documented in the doc-string (Google-style or
#        NumPy-style).  Otherwise a DocstringParsingException is raised when
#        the package tries to auto-generate a JSON schema for the function.

if SMOLAGENTS_OK:

    @_make_tool
    def get_country_ids_by_type_tool(domestic_type: str) -> List[int]:
        """Return the IDs of countries that match the requested category.

        Args:
            domestic_type: Either the string ``"domestic"`` (United States) or
                ``"international"`` (all non-US countries).  Comparison is
                case-insensitive.

        Returns:
            A list of integer country IDs sorted in ascending order.
        """
        return get_country_ids_by_type(domestic_type)

    @_make_tool
    def sites_built_for_country_tool(year: int, country_id: int) -> int:
        """Number of new sites for a single (year, country) combination.

        Args:
            year:  Calendar year of interest (e.g., ``2010``).
            country_id:  Numeric identifier of the country (see ``countries``
                table in the database).

        Returns:
            The integer count of new communications sites that were acquired or
            constructed in the specified *year* for the given *country_id*.
        """
        return sites_built_for_country(year, country_id)

    @_make_tool
    def total_sites_for_countries_tool(year: int, country_ids: List[int]) -> int:
        """Aggregate site counts across multiple countries for a year.

        Args:
            year:  Calendar year to aggregate for (e.g., ``2010``).
            country_ids:  A list of country IDs whose site counts should be
                included in the aggregation.

        Returns:
            The total number of sites built across all supplied *country_ids*
            during the specified *year*.
        """
        return total_sites_for_countries(year, country_ids)

    @_make_tool
    def list_regions_tool() -> List[str]:
        """List all geographic regions present in the database.

        Returns:
            Alphabetically-sorted list of region names (strings).
        """
        return list_regions()

    @_make_tool
    def get_countries_in_region_tool(region_name: str) -> List[str]:
        """Return the names of countries that belong to a specific region.

        Args:
            region_name: Name of the region (case-insensitive), e.g. ``"Asia"``.

        Returns:
            A list of country names that are part of the supplied *region_name*.
        """
        return get_countries_in_region(region_name)

    @_make_tool
    def is_country_domestic_tool(country_name: str) -> bool:
        """Determine whether the given country is the company’s domestic market.

        Args:
            country_name: Country name (case-insensitive), e.g. ``"United States"``.

        Returns:
            ``True`` if the country is domestic (United States), ``False`` otherwise.
        """
        return is_country_domestic(country_name)

############################################################
#  Deterministic fall-back (used when smolagents is absent) #
############################################################
from correct_plan_augmented import compute_intl_share  # noqa: E402

def _run_offline() -> str:
    """Compute the answer via deterministic logic (no LLM or tools)."""
    return compute_intl_share(2010)

####################################
#    Helper to build the agent     #
####################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a ToolCallingAgent with all wrappers registered."""
    tool_objs = [
        get_country_ids_by_type_tool,
        sites_built_for_country_tool,
        total_sites_for_countries_tool,
        list_regions_tool,
        get_countries_in_region_tool,
        is_country_domestic_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        return_full_result=True,
    )

#############################
#       CLI entry-point     #
#############################

def main():  # noqa: D401
    """Run the agent (or deterministic fall-back) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the tower-sites QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # If smolagents is unavailable *or* a dummy model has been requested → offline.
    if (not SMOLAGENTS_OK) or args.model_name.lower() == "dummy":
        final_answer = _run_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": final_answer,
            "rationale": "Computed via deterministic fall-back – no LLM used.",
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "raw": str(run_result),
        }

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
