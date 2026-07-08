import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers (always available, zero heavy deps)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_segment_sales,
    get_business_unit_id,
    get_business_unit_sales,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
#  💡 Deterministic, dependency-free solver (used when --model_name dummy)
# ---------------------------------------------------------------------------

def _deterministic_solver() -> str:
    """Return the ground-truth answer ("60%") via direct helper calls."""
    seg_id = get_segment_id("Specialty Businesses & Other")
    specialty_sales_2004 = get_segment_sales(seg_id, 2004)

    chem_unit_id = get_business_unit_id(seg_id, "Chemicals")
    chemicals_sales_2004 = get_business_unit_sales(chem_unit_id, 2004)

    return calculate_percentage(chemicals_sales_2004, specialty_sales_2004)


# ---------------------------------------------------------------------------
#  🛠️  Build smolagents ToolCallingAgent (only when real LLM requested)
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create a smolagents.ToolCallingAgent wired to our finance helpers."""
    # Local import keeps the heavyweight deps optional.
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore

    # -------------------------------------------------------------------
    # Each helper is wrapped with @tool.  For JSON-schema generation to
    # succeed, *every argument must be documented* in a Google-style Args:
    # section – this fixes the previous crash.
    # -------------------------------------------------------------------

    @_tool
    def list_all_segment_names() -> list:
        """Return a list of all corporate segment names present in the DB."""
        from tools_augmented import list_all_segment_names as _impl
        return _impl()

    @_tool
    def search_segment_by_keyword(keyword: str) -> list:
        """Return (id, name) pairs for segments whose name contains a keyword.

        Args:
            keyword: Sub-string to look for (case-insensitive).
        """
        from tools_augmented import search_segment_by_keyword as _impl
        return _impl(keyword)

    @_tool
    def get_segment_id_tool(name: str) -> int:
        """Return the numeric segment id for a given segment name.

        Args:
            name: Exact segment name (case-insensitive).
        """
        return get_segment_id(name)

    @_tool
    def get_segment_sales_tool(segment_id: int, year: int) -> float:
        """Return sales (in millions USD) for a segment in a given year.

        Args:
            segment_id: Primary-key of the segment.
            year: Fiscal year (e.g., 2004).
        """
        return get_segment_sales(segment_id, year)

    @_tool
    def list_business_units_in_segment_tool(segment_id: int) -> list:
        """List (id, name) tuples for business units inside a segment.

        Args:
            segment_id: Segment primary-key.
        """
        from tools_augmented import list_business_units_in_segment as _impl
        return _impl(segment_id)

    @_tool
    def get_business_unit_id_tool(segment_id: int, unit_name: str) -> int:
        """Return the id of a business unit located in a specific segment.

        Args:
            segment_id: Owning segment id.
            unit_name: Business-unit name (exact, case-insensitive).
        """
        return get_business_unit_id(segment_id, unit_name)

    @_tool
    def get_business_unit_sales_tool(business_unit_id: int, year: int) -> float:
        """Return sales for a business unit in a given year.

        Args:
            business_unit_id: Business unit primary-key.
            year: Fiscal year.
        """
        return get_business_unit_sales(business_unit_id, year)

    @_tool
    def calculate_percentage_tool(numerator: float, denominator: float) -> str:
        """Return rounded percentage string (e.g., "60%").

        Args:
            numerator: Part value.
            denominator: Whole value; must be non-zero.
        """
        return calculate_percentage(numerator, denominator)

    @_tool  # Noise helper (not required, but exposed per prompt)
    def segment_average_sales_over_years_tool(segment_id: int) -> float:
        """Return average historical sales for a segment (distractor).

        Args:
            segment_id: Segment primary-key.
        """
        from tools_augmented import segment_average_sales_over_years as _impl
        return _impl(segment_id)

    @_tool  # Another distractor
    def list_years_with_segment_sales_above_tool(segment_id: int, threshold: float) -> list:
        """Years where segment sales exceeded a threshold (noise).

        Args:
            segment_id: Segment primary-key.
            threshold: Sales threshold in millions USD.
        """
        from tools_augmented import list_years_with_segment_sales_above as _impl
        return _impl(segment_id, threshold)

    tools = [
        list_all_segment_names,
        search_segment_by_keyword,
        get_segment_id_tool,
        get_segment_sales_tool,
        list_business_units_in_segment_tool,
        get_business_unit_id_tool,
        get_business_unit_sales_tool,
        calculate_percentage_tool,
        segment_average_sales_over_years_tool,
        list_years_with_segment_sales_above_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)


# ---------------------------------------------------------------------------
#  🚀 CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Read system prompt (even in dummy mode so path is validated)
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # Decide execution path ------------------------------------------------
    if args.model_name.lower() == "dummy":
        final_answer = _deterministic_solver()
        verbose_payload = {
            "mode": "dummy",
            "answer": final_answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)
                for m in agent_result.messages
            ],
        }

    # Persist results ------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()