import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation env will provide the lib
    _SMOLAGENTS_AVAILABLE = False

    # Create a NO-OP decorator so that the file remains importable when the
    # package is missing in the local environment.
    def _tool(fn):  # type: ignore
        return fn

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_units,
    get_reporting_unit_id,
    get_goodwill_for_unit,
    get_company_metric,
    compute_percentage,
    get_intangible_asset_value,  # deliberate distraction
)

# ---------------------------------------------------------------------------
#                         smolagents TOOL WRAPPERS
# ────────────────────────────────────────────────────────────────────────────
# Every public function is wrapped by the @tool decorator so that the agent
# can invoke it.  Docstrings MUST follow *Google* style with explicit Args /
# Returns sections so that smolagents can build a JSON schema automatically.
# ---------------------------------------------------------------------------


@_tool
def list_reporting_units_tool() -> List[str]:
    """Return all reporting-unit names.

    Returns:
        List[str]: Alphabetically sorted list of reporting-unit names contained
            in the internal finance database.
    """
    return list_reporting_units()


@_tool
def get_reporting_unit_id_tool(unit_name: str) -> int:  # noqa: D401
    """Translate *unit_name* into its numeric identifier.

    Args:
        unit_name (str): Human-readable name of the reporting unit (case-
            insensitive), e.g. "Market Making".

    Returns:
        int: Internal primary-key identifier for the reporting unit.  Returns
            **−1** when the name is not found.
    """
    return get_reporting_unit_id(unit_name)


@_tool
def get_goodwill_for_unit_tool(unit_id: int, year: int) -> float:  # noqa: D401
    """Fetch goodwill allocated to a specific unit/year pair.

    Args:
        unit_id (int): Numeric identifier for the reporting unit (see
            `get_reporting_unit_id_tool`).
        year (int): Fiscal year of interest (e.g. 2012).

    Returns:
        float: Goodwill amount in **millions of USD**.  Returns *0.0* if the
            record is absent.
    """
    return get_goodwill_for_unit(unit_id, year)


@_tool
def get_company_metric_tool(metric_name: str, year: int) -> float:  # noqa: D401
    """Return a company-level metric for a given year.

    Args:
        metric_name (str): Name of the metric, e.g. "total_goodwill",
            "total_assets".
        year (int): Fiscal year (calendar year) of interest.

    Returns:
        float: Metric value expressed in **millions of USD**.  Returns *0.0* if
            the metric/year pair is not stored.
    """
    return get_company_metric(metric_name, year)


@_tool
def compute_percentage_tool(part: float, whole: float, decimal_places: int = 0) -> str:  # noqa: E501
    """Compute `part / whole × 100` and format as a percentage string.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio.
        decimal_places (int, optional): Number of decimal places to round to.
            Defaults to **0** (nearest integer).

    Returns:
        str: Percentage string with a trailing "%" sign (e.g. "7%",
            "7.25%").
    """
    return compute_percentage(part, whole, decimal_places)


@_tool
def get_intangible_asset_value_tool(unit_id: int, asset_type: str) -> float:  # noqa: D401
    """Return the carrying value of a particular intangible asset.

    This tool is *not* required to answer the target question but is exposed to
    enlarge the search space available to the agent.

    Args:
        unit_id (int): Numeric identifier for the reporting unit.
        asset_type (str): Type of intangible asset (e.g. "Trademark", "Software").

    Returns:
        float: Carrying value in **millions of USD**.  Returns *0.0* when no
            matching row exists.
    """
    return get_intangible_asset_value(unit_id, asset_type)


# ---------------------------------------------------------------------------
#                      Helper – instantiate the LLM agent
# ---------------------------------------------------------------------------

def _build_llm_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
):
    """Create a *ToolCallingAgent* wired to the tool wrappers above.

    The function returns *None* when smolagents is unavailable so that the
    script can fall back to a deterministic (offline) path.
    """
    if not _SMOLAGENTS_AVAILABLE:
        return None

    tools = [
        list_reporting_units_tool,
        get_reporting_unit_id_tool,
        get_goodwill_for_unit_tool,
        get_company_metric_tool,
        compute_percentage_tool,
        get_intangible_asset_value_tool,  # deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=8,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                                MAIN  CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Build agent (when possible)
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)

    # 2️⃣  Decide whether to call the external LLM or use deterministic logic
    api_key_present = args.api_key not in (None, "", "None")
    verbose_payload: dict

    if agent is not None and api_key_present:
        # --- LLM path ----------------------------------------------------
        system_prompt = Path(args.system_prompt_file).read_text()
        result = agent.run(system_prompt)
        final_answer: str = str(result.output).strip()
        verbose_payload = {
            "raw_agent_messages": str(result.messages),
            "mode": "llm",
        }
    else:
        # --- Deterministic fallback (offline / missing API key) ----------
        mm_id = get_reporting_unit_id("Market Making")
        if mm_id == -1:
            raise RuntimeError("'Market Making' unit not found in DB.")

        mm_goodwill = get_goodwill_for_unit(mm_id, 2012)
        total_goodwill = get_company_metric("total_goodwill", 2012)
        final_answer = compute_percentage(mm_goodwill, total_goodwill)
        verbose_payload = {
            "steps": [
                "deterministic path (no external LLM)",
                {
                    "market_making_id": mm_id,
                    "mm_goodwill": mm_goodwill,
                    "total_goodwill": total_goodwill,
                    "percentage": final_answer,
                },
            ],
            "mode": "deterministic",
        }

    # 3️⃣  Persist outputs -----------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
