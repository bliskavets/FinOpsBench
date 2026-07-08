import streamlit as st
import json
from pathlib import Path
from typing import Dict, List, Set
import pandas as pd
from statsmodels.stats.contingency_tables import mcnemar


st.set_page_config(layout="wide", page_title="Evaluation Comparison Tool")


@st.cache_data
def load_queries(file_path: Path) -> Set[str]:
    """Load a text file of queries."""
    if not file_path.exists():
        return set()
    items = []
    with file_path.open() as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                items.append(item['query'])
    return set(items)


@st.cache_data
def load_eval_file(file_path: str, limit_to_queries: Set[str] = None) -> List[dict]:
    """Load a JSONL evaluation file, filtering items with evaluation data."""
    items = []
    with open(file_path, 'r') as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                # Only include items that have evaluation results
                # if 'evaluation' not in item:
                #     continue
                if limit_to_queries and item['query'] not in limit_to_queries:
                    continue
                items.append(item)
    return items


def get_query_key(item: dict) -> str:
    """Create a unique key for a query item."""
    return item['query']


def analyze_queries(files_data: Dict[str, List[dict]]) -> tuple:
    """
    Analyze queries across files to identify common and unique queries.

    Returns:
        tuple: (all_queries, queries_by_file, common_queries)
    """
    queries_by_file = {}
    all_queries = set()

    for file_name, items in files_data.items():
        queries = {get_query_key(item) for item in items}
        queries_by_file[file_name] = queries
        all_queries.update(queries)

    # Find queries common to all files
    if queries_by_file:
        common_queries = set.intersection(*queries_by_file.values())
    else:
        common_queries = set()

    return all_queries, queries_by_file, common_queries


def compute_correctness_stats(items: List[dict]) -> tuple:
    """Compute correctness statistics for a list of items."""
    total = len(items)
    correct = sum(1 for item in items if item.get('evaluation', {}).get('correct', False))
    percentage = (correct / total * 100) if total > 0 else 0
    return correct, total, percentage


def perform_mcnemar_test(file1_items: List[dict], file2_items: List[dict],
                         common_queries: Set[str]) -> tuple:
    """
    Perform McNemar's test on two evaluation files using only common queries.

    Returns:
        tuple: (p_value, contingency_table, n_common)
    """
    # Create query-keyed dictionaries
    file1_dict = {get_query_key(item): item for item in file1_items}
    file2_dict = {get_query_key(item): item for item in file2_items}

    # Count outcomes for common queries
    both_correct = 0
    file1_correct_file2_wrong = 0
    file1_wrong_file2_correct = 0
    both_wrong = 0

    for query in common_queries:
        correct1 = file1_dict[query].get('evaluation', {}).get('correct', False)
        correct2 = file2_dict[query].get('evaluation', {}).get('correct', False)

        if correct1 and correct2:
            both_correct += 1
        elif correct1 and not correct2:
            file1_correct_file2_wrong += 1
        elif not correct1 and correct2:
            file1_wrong_file2_correct += 1
        else:
            both_wrong += 1

    # McNemar's test contingency table
    contingency_table = [[both_correct, file1_correct_file2_wrong],
                        [file1_wrong_file2_correct, both_wrong]]

    # Perform test
    try:
        result = mcnemar(contingency_table, exact=False, correction=True)
        p_value = result.pvalue
    except Exception as e:
        st.error(f"Error performing McNemar test: {e}")
        p_value = None

    return p_value, contingency_table, len(common_queries)


def main():
    st.title("📊 Evaluation Results Comparison Tool")
    st.markdown("Compare evaluation results across different model runs")

    # Sidebar for file selection
    st.sidebar.header("📁 Select Evaluation Files")

    # Default directory
    default_dir = Path("exp/expand-10k")

    # Get available eval files
    eval_files = []
    if default_dir.exists():
        eval_files = sorted([f for f in default_dir.glob("*.jsonl") if "eval" in f.name])

    eval_queries = load_queries(default_dir / "eval_sample.jsonl")
    st.sidebar.write(f"Found {len(eval_queries)} eval sample queries")

    # File selection
    selected_files = st.sidebar.multiselect(
        "Select evaluation files to compare:",
        options=eval_files,
        default=eval_files[0] if eval_files else None,
        format_func=lambda x: x.name
    )

    if not selected_files:
        st.info("👈 Please select at least one evaluation file from the sidebar")
        return

    # Load data
    files_data = {}
    with st.spinner("Loading evaluation files..."):
        for file_path in selected_files:
            try:
                items = load_eval_file(file_path, eval_queries)
                file_name = Path(file_path).name
                files_data[file_name] = items
            except Exception as e:
                st.error(f"Error loading {file_path}: {e}")

    if not files_data:
        st.error("No valid data loaded")
        return

    # Analyze queries
    all_queries, queries_by_file, common_queries = analyze_queries(files_data)

    # Display aggregate statistics
    st.header("📈 Aggregate Statistics")

    stats_data = []
    for file_name, items in files_data.items():
        correct, total, percentage = compute_correctness_stats(items)
        stats_data.append({
            "File": file_name,
            "Correct": correct,
            "Total": total,
            "Percentage": f"{percentage:.1f}%",
            "Queries": len(queries_by_file[file_name])
        })

    stats_df = pd.DataFrame(stats_data)
    st.dataframe(stats_df, width="stretch")

    # Coverage information
    st.subheader("📊 Query Coverage")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Unique Queries", len(all_queries))
    with col2:
        st.metric("Common Queries (in all files)", len(common_queries))

    # McNemar test for two-file comparison
    if len(files_data) == 2:
        st.header("📉 Statistical Significance Test (McNemar)")

        file_names = list(files_data.keys())
        items1 = files_data[file_names[0]]
        items2 = files_data[file_names[1]]

        unique_to_file1 = queries_by_file[file_names[0]] - queries_by_file[file_names[1]]
        unique_to_file2 = queries_by_file[file_names[1]] - queries_by_file[file_names[0]]

        st.markdown(f"""
        **Comparison Scope:**
        - Common queries: {len(common_queries)}
        - Unique to {file_names[0]}: {len(unique_to_file1)}
        - Unique to {file_names[1]}: {len(unique_to_file2)}
        """)

        if len(common_queries) > 0:
            p_value, contingency_table, n_common = perform_mcnemar_test(
                items1, items2, common_queries
            )

            if p_value is not None:
                st.markdown(f"**McNemar Test p-value:** `{p_value:.4f}`")

                if p_value < 0.05:
                    st.success("✅ The performance difference is **statistically significant** (p < 0.05)")
                else:
                    st.info("ℹ️ The performance difference is **not statistically significant** (p ≥ 0.05)")

                # Show contingency table
                with st.expander("View Contingency Table"):
                    ct_df = pd.DataFrame(
                        contingency_table,
                        columns=[f"{file_names[1]} Correct", f"{file_names[1]} Wrong"],
                        index=[f"{file_names[0]} Correct", f"{file_names[0]} Wrong"]
                    )
                    st.dataframe(ct_df)
        else:
            st.warning("No common queries found between the two files")

    # Per-query detail view
    st.header("🔍 Per-Query Details")

    # Filtering options
    filter_option = st.radio(
        "Filter queries:",
        ["Show all", "Disagreements only", "Failures only"],
        horizontal=True
    )

    # Build per-query comparison table
    query_results = []

    # Create item dictionaries for each file
    file_dicts = {
        file_name: {get_query_key(item): item for item in items}
        for file_name, items in files_data.items()
    }

    for query in sorted(all_queries):
        row = {"Query": query[:100] + "..." if len(query) > 100 else query}

        correctness_values = []
        has_failure = False

        for file_name in files_data.keys():
            if query in file_dicts[file_name]:
                item = file_dicts[file_name][query]
                correct = item.get('evaluation', {}).get('correct', False)
                row[file_name] = "✅" if correct else "❌"
                correctness_values.append(correct)
                if not correct:
                    has_failure = True
            else:
                row[file_name] = "N/A"
                correctness_values.append(None)

        # Check for disagreements (excluding N/A)
        non_na_values = [v for v in correctness_values if v is not None]
        has_disagreement = len(set(non_na_values)) > 1 if len(non_na_values) > 1 else False

        # Apply filters
        if filter_option == "Disagreements only" and not has_disagreement:
            continue
        if filter_option == "Failures only" and not has_failure:
            continue

        row["_full_query"] = query  # Store full query for expansion
        row["_disagreement"] = has_disagreement
        query_results.append(row)

    # Display table
    if query_results:
        display_cols = ["Query"] + list(files_data.keys())
        display_df = pd.DataFrame(query_results)[display_cols]

        st.dataframe(
            display_df,
            use_container_width=True,
            height=400
        )

        st.caption(f"Showing {len(query_results)} of {len(all_queries)} queries")

        # Query expansion
        st.subheader("🔬 Detailed Query View")

        if query_results:
            # Create a selectbox with query indices
            query_options = [f"{i+1}. {r['Query']}" for i, r in enumerate(query_results)]
            selected_idx = st.selectbox(
                "Select a query to view details:",
                range(len(query_results)),
                format_func=lambda i: query_options[i]
            )

            if selected_idx is not None:
                selected_query = query_results[selected_idx]["_full_query"]

                # Display full query
                st.markdown("**Full Query:**")
                st.text(selected_query)

                # Display results for each file
                for file_name, items in files_data.items():
                    if selected_query in file_dicts[file_name]:
                        item = file_dicts[file_name][selected_query]
                        eval_data = item.get('evaluation', {})
                        correct = eval_data.get('correct', False)

                        with st.expander(f"📄 {file_name}: {'✅' if correct else '❌'}", expanded=False):

                            # Show correctness and reasoning
                            st.markdown(f"**Correctness:** {'✅ Correct' if correct else '❌ Incorrect'}")

                            if 'reasoning' in eval_data:
                                st.markdown("**Judge Reasoning:**")
                                st.text_area(
                                    "Reasoning",
                                    eval_data['reasoning'],
                                    height=150,
                                    key=f"reasoning_{file_name}_{selected_idx}",
                                    label_visibility="collapsed"
                                )

                            # Show evaluation metadata
                            st.markdown(f"**Model:** `{eval_data.get('model', 'N/A')}`")
                            st.markdown(f"**Judge Model:** `{eval_data.get('judge_model', 'N/A')}`")

                            # Show expected output
                            if 'expected_output' in item:
                                st.markdown("**Expected Output:**")
                                st.code(item['expected_output'])

                            # Show full data in JSON format
                            with st.expander("View Full EvaluatedDatasetItem JSON"):
                                st.json(item)
                    else:
                        with st.expander(f"📄 {file_name}", expanded=False):
                            st.info("Query not present in this file")
    else:
        st.info("No queries match the selected filter")


if __name__ == "__main__":
    main()

