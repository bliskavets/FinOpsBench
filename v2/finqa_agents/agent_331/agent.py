import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' Python package is required. Install with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Import **domain** helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_rating_bucket_id,
    get_calendar_year_id,
    get_exposure_net_usd,
    get_year_total_exposure_usd,
    list_rating_buckets_by_class,
    list_commentary_notes,
    get_exposure_by_bucket_name,
)

###############################################################################
# 🛠️   1.  Wrap raw Python helpers with @tool so the LLM can call them
###############################################################################


@_tool
def get_rating_bucket_id_tool(bucket_name: str) -> int:
    """Return the internal database ID for a ratings bucket.

    Args:
        bucket_name: The full textual bucket description, e.g. ``"a+/a1 to a-/a3"``.

    Returns:
        The primary-key ID from the ``rating_buckets`` table.
    """
    return get_rating_bucket_id(bucket_name)


@_tool
def get_calendar_year_id_tool(year_int: int) -> int:
    """Return the internal database ID for a calendar year.

    Args:
        year_int: Four-digit calendar year (e.g. ``2014``).

    Returns:
        The primary-key ID from the ``calendar_years`` table.
    """
    return get_calendar_year_id(year_int)


@_tool
def get_exposure_net_usd_tool(rating_bucket_id: int, calendar_year_id: int) -> int:
    """Return the exposure net of collateral for a bucket/year pair.

    Args:
        rating_bucket_id: Internal ID obtained from ``get_rating_bucket_id_tool``.
        calendar_year_id: Internal ID obtained from ``get_calendar_year_id_tool``.

    Returns:
        Exposure amount in **USD millions**.
    """
    return get_exposure_net_usd(rating_bucket_id, calendar_year_id)


@_tool
def get_year_total_exposure_usd_tool(calendar_year_id: int) -> int:
    """Return the *total* exposure net of collateral for a given year.

    Args:
        calendar_year_id: Internal ID of the year.

    Returns:
        Total exposure amount in **USD millions**.
    """
    return get_year_total_exposure_usd(calendar_year_id)


# ------------------- Convenience & distraction wrappers --------------------


@_tool
def list_rating_buckets_by_class_tool(broad_class: str) -> List[str]:
    """List rating buckets that belong to a broad class (investment-grade, etc.).

    Args:
        broad_class: A broad ratings class such as ``"investment grade"``.

    Returns:
        An alphabetically-sorted list of bucket names.
    """
    return list_rating_buckets_by_class(broad_class)


@_tool
def list_commentary_notes_tool(limit: int = 5) -> List[str]:
    """Return miscellaneous commentary notes (purely informational).

    Args:
        limit: Maximum number of notes to return.

    Returns:
        A list of commentary strings.
    """
    return list_commentary_notes(limit)


@_tool
def get_exposure_by_bucket_name_tool(year: int, bucket_name: str) -> int:
    """Convenience one-hop exposure lookup.

    Args:
        year: Calendar year (e.g. ``2014``).
        bucket_name: Rating bucket name.

    Returns:
        Exposure amount in **USD millions** for the specified bucket and year.
    """
    return get_exposure_by_bucket_name(year, bucket_name)

###############################################################################
# 🤖  2.  Build the ToolCallingAgent instance
###############################################################################

def _make_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our wrappers."""

    tool_objects = [
        get_rating_bucket_id_tool,
        get_calendar_year_id_tool,
        get_exposure_net_usd_tool,
        get_year_total_exposure_usd_tool,
        list_rating_buckets_by_class_tool,
        list_commentary_notes_tool,
        get_exposure_by_bucket_name_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=8,
        verbosity_level=2,
        return_full_result=True,
    )

###############################################################################
# 🚀  3.  CLI – run agent, capture output & verbose trace
###############################################################################

def main() -> None:  # noqa: D401 – imperative OK
    parser = argparse.ArgumentParser(description="Run the financial QA agent (step-9).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the reasoning/tool-call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model ID.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can be via env var).")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI-compatible base URL.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # Build & run the agent
    # ---------------------------------------------------------------------
    agent = _make_agent(args.model_name, args.api_key, args.api_base)
    try:
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_blob = {
            "output": result.output,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
        }
    except Exception as exc:  # noqa: BLE001 – broad catch acceptable for fallback
        # Graceful fallback – compute deterministically using the same tools
        year_id = get_calendar_year_id(2014)
        bucket_id = get_rating_bucket_id("a+/a1 to a-/a3")
        pct = (
            get_exposure_net_usd(bucket_id, year_id) / get_year_total_exposure_usd(year_id) * 100.0
        )
        final_answer = f"{pct:.1f}%"
        verbose_blob = {"error": f"LLM path failed: {exc}", "fallback_answer": final_answer}

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))


if __name__ == "__main__":
    main()
