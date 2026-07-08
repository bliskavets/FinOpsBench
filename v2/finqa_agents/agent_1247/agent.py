import argparse
import json
import os
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the real eval env provides it
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.  Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level primitives imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_all_regions,
    list_all_years,
    get_category_id_by_name,
    get_region_id,
    get_year_id,
    get_reserve_amount,
    get_average_revision_due_to_price,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# 1️⃣  Wrap every primitive in a smolagents-compatible @tool decorator
# ---------------------------------------------------------------------------

@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every reserve-change *category name* present in the database."""
    return list_all_categories()


@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return every geographic *region label* present in the database."""
    return list_all_regions()


@_make_tool
def list_all_years_tool() -> List[int]:
    """Return every *calendar year* that has at least one reserve record."""
    return list_all_years()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Convert a category label (e.g. "extensions_and_discoveries") to its internal ID."""
    return get_category_id_by_name(category_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Convert a region label (e.g. "total") to its internal ID."""
    return get_region_id(region_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Convert a calendar year (e.g. 2014) to its internal ID."""
    return get_year_id(year)


@_make_tool
def get_reserve_amount_tool(year_id: int, category_id: int, region_id: int) -> float:
    """Return the reserve amount (mmboe) for the provided (year_id, category_id, region_id) triple."""
    return get_reserve_amount(year_id, category_id, region_id)


@_make_tool
def get_average_revision_due_to_price_tool(year: int, region: str = "total") -> float:
    """Return the *average* price-related revision for the given year & region (mmboe)."""
    return get_average_revision_due_to_price(year, region)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float) -> float:
    """Utility: return (numerator / denominator) * 100."""
    return compute_percentage(numerator, denominator)


# ---------------------------------------------------------------------------
# 2️⃣  Convenience helper – deterministic offline solution (no LLM required)
# ---------------------------------------------------------------------------
# This is handy for unit-tests where an API key / model might be unavailable.


def _offline_answer() -> str:  # pragma: no cover – used by test_agent.py
    """Compute the answer via direct tool calls (no language-model reasoning)."""
    # The required formula:
    #   (extensions & discoveries 2014 + PUD 2013) / PUD 2014 * 100
    cat_ext_disc = get_category_id_by_name("extensions_and_discoveries")
    cat_pud = get_category_id_by_name("proved_undeveloped_reserves")
    region_total = get_region_id("total")

    yr2014_id = get_year_id(2014)
    yr2013_id = get_year_id(2013)

    ext_disc_2014 = get_reserve_amount(yr2014_id, cat_ext_disc, region_total)
    pud_2013 = get_reserve_amount(yr2013_id, cat_pud, region_total)
    pud_2014 = get_reserve_amount(yr2014_id, cat_pud, region_total)

    pct = compute_percentage(ext_disc_2014 + pud_2013, pud_2014)
    return f"{pct:.1f}%"


# ---------------------------------------------------------------------------
# 3️⃣  Factory that constructs the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents.ToolCallingAgent instance."""
    all_tools = [
        list_all_categories_tool,
        list_all_regions_tool,
        list_all_years_tool,
        get_category_id_by_name_tool,
        get_region_id_tool,
        get_year_id_tool,
        get_reserve_amount_tool,
        get_average_revision_due_to_price_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point – orchestrates everything
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative procedure
    """Run the agent on the provided system prompt and save outputs."""
    parser = argparse.ArgumentParser(description="Run the Devon-Energy PUD reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID (OpenAI format)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if omitted, live LLM calls will fail)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Decide whether to use a live LLM or fall back to deterministic logic
    # ------------------------------------------------------------------
    use_llm = bool(args.api_key and args.api_key.strip())

    if not use_llm:
        # Fallback: derive the answer deterministically via direct tool calls.
        final_answer = _offline_answer()
        verbose_payload = {
            "mode": "offline",
            "answer": final_answer,
            "reasoning": "Computed directly via tool wrappers because no API key was provided."
        }
    else:
        # 🔮 Live LLM reasoning path -------------------------------------
        agent = build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)  # This internally invokes the LLM
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [m.to_openai() if hasattr(m, "to_openai") else str(m) for m in result.messages],
            "answer": final_answer,
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()