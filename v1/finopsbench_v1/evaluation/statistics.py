# %%
from collections import defaultdict, Counter
import random
from itertools import combinations
import numpy as np
from pydantic import BaseModel
from typing import List, Optional
from committee_reviewed_dataset.datatypes import DatasetItem, Message
import seaborn as sns
import matplotlib.pyplot as plt
# %%
class Evaluation(BaseModel):
    agent_dialog: List[Message]
    model: str | None = None
    judge_model: str | None = None
    correct: bool | None = None
    reasoning: str | None = None

class DatasetItemWithEvaluation(DatasetItem):
    evaluation: Optional[Evaluation] = None

# %%
valid_queries = set()
with open("committee_reviewed_dataset/exp/expand-10k/11_check_no_tools.jsonl", "r") as f:
    for line in f:
        item = DatasetItem.model_validate_json(line)
        valid_queries.add(item.query)

# %%
items = []
with open("committee_reviewed_dataset/exp/expand-10k/eval_sample_evaluated_gpt_5.jsonl", "r") as f:
    for line in f:
        item = DatasetItemWithEvaluation.model_validate_json(line)
        if item.query not in valid_queries:
            continue
        if item.evaluation is None:
            continue
        items.append(item)

# %%
len(items)

# %%
by_turns = defaultdict(list)
by_tool_calls = defaultdict(int)
by_turns_and_tool_calls = defaultdict(int)
for item in items:
    turns = 0
    tool_calls = 0
    for message in item.agent_dialog:
        if message.role == "assistant":
            turns += 1
            if message.tool_calls:
                tool_calls += len(message.tool_calls)
    by_turns[turns].append(item)
    by_tool_calls[tool_calls] += 1
    by_turns_and_tool_calls[turns, tool_calls] += 1

# %%
bins = list(range(2, max(by_turns.keys()) + 1))
values = [len(by_turns[turn]) for turn in bins]
plt.bar(bins, values)
plt.xlabel("Turns")
plt.ylabel("Number of items")
plt.title("Number of assistant turns per item")
plt.savefig("turns_per_item.png", dpi=300, bbox_inches="tight")
plt.show()
# %%

bins = list(range(1, max(by_tool_calls.keys()) + 1))
values = [by_tool_calls[tool_call] for tool_call in bins]
plt.bar(bins, values)
plt.xlabel("Tool calls")
plt.ylabel("Number of items")
plt.title("Number of tool calls per item")
plt.savefig("tool_calls_per_item.png", dpi=300, bbox_inches="tight")
plt.show()

# %%
def num_tools(dialog: List[Message]) -> int:
    return sum(1 for message in dialog if message.role == "assistant")
# %%
xcoords_true = [num_tools(item.evaluation.agent_dialog) for item in items if item.evaluation.correct]
ycoords_true = [num_tools(item.agent_dialog) for item in items if item.evaluation.correct]
xcoords_false = [num_tools(item.evaluation.agent_dialog) for item in items if not item.evaluation.correct]
ycoords_false = [num_tools(item.agent_dialog) for item in items if not item.evaluation.correct]

# Combine all coordinates for heatmap
xcoords_all = xcoords_true + xcoords_false
ycoords_all = ycoords_true + ycoords_false

import numpy as np
from matplotlib.colors import LogNorm

# Create bins that focus on the data-dense region
max_x = max(xcoords_all)
max_y = max(ycoords_all)
bins_x = np.arange(-0.5, max_x + 1.5, 1)  # Bin edges centered on integers
bins_y = np.arange(-0.5, max_y + 1.5, 1)

fig, ax = plt.subplots(figsize=(12, 8))

# Create 2D histogram with log normalization for better contrast
h = ax.hist2d(xcoords_all, ycoords_all, bins=[bins_x, bins_y],
              cmap='YlOrRd', norm=LogNorm(), cmin=1)

# Add colorbar with better label
cbar = plt.colorbar(h[3], ax=ax, label='Count (log scale)')

# Add diagonal reference line (where GPT-5 = GT)
max_val = max(max_x, max_y)
ax.plot([0, max_val], [0, max_val], 'b--', alpha=0.5, linewidth=2, label='Perfect agreement')

# Add grid for better readability
ax.grid(True, alpha=0.3, linestyle=':', linewidth=0.5)

# Labels and title
ax.set_xlabel("Tool calls (GPT-5)", fontsize=12, fontweight='bold')
ax.set_ylabel("Tool calls (GT)", fontsize=12, fontweight='bold')
ax.set_title("Tool calls: GPT-5 vs Ground Truth", fontsize=14, fontweight='bold', pad=20)

# Set integer ticks
ax.set_xticks(range(0, max_x + 1))
ax.set_yticks(range(0, max_y + 1))

# Add legend
ax.legend(loc='upper right', framealpha=0.9)

# Adjust layout
plt.tight_layout()
plt.savefig("tool_calls_heatmap.png", bbox_inches="tight")
plt.show()
# %%

# Comparison visualization: Correct vs Incorrect
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

# Determine common bins and scales for both plots
all_max_x = max(max(xcoords_true) if xcoords_true else 0, max(xcoords_false) if xcoords_false else 0)
all_max_y = max(max(ycoords_true) if ycoords_true else 0, max(ycoords_false) if ycoords_false else 0)
bins_x_common = np.arange(-0.5, all_max_x + 1.5, 1)
bins_y_common = np.arange(-0.5, all_max_y + 1.5, 1)

all_max = max(all_max_x, all_max_y)

# Determine common vmin/vmax for consistent color scale
all_counts = []
if xcoords_true:
    hist_true, _, _ = np.histogram2d(xcoords_true, ycoords_true, bins=[bins_x_common, bins_y_common])
    all_counts.extend(hist_true[hist_true > 0])
if xcoords_false:
    hist_false, _, _ = np.histogram2d(xcoords_false, ycoords_false, bins=[bins_x_common, bins_y_common])
    all_counts.extend(hist_false[hist_false > 0])

vmin = 1
vmax = max(all_counts) if all_counts else 10

# Plot for CORRECT predictions
if xcoords_true:
    h1 = ax1.hist2d(xcoords_true, ycoords_true, bins=[bins_x_common, bins_y_common],
                    cmap='Greens', norm=LogNorm(vmin=vmin, vmax=vmax), cmin=1)
    ax1.plot([0, all_max], [0, all_max], 'b--', alpha=0.5, linewidth=2)
    cbar1 = plt.colorbar(h1[3], ax=ax1, label='Count (log scale)')

ax1.grid(True, alpha=0.3, linestyle=':', linewidth=0.5)
ax1.set_xlabel("Assistant turns (GPT-5)", fontsize=12, fontweight='bold')
ax1.set_ylabel("Assistant turns (GT)", fontsize=12, fontweight='bold')
ax1.set_title(f"Correct Predictions (n={len(xcoords_true)})", fontsize=13, fontweight='bold', color='darkgreen')
ax1.set_xticks(range(0, all_max_x + 1))
ax1.set_yticks(range(0, all_max_y + 1))

# Plot for INCORRECT predictions
if xcoords_false:
    h2 = ax2.hist2d(xcoords_false, ycoords_false, bins=[bins_x_common, bins_y_common],
                    cmap='Reds', norm=LogNorm(vmin=vmin, vmax=vmax), cmin=1)
    ax2.plot([0, all_max], [0, all_max], 'b--', alpha=0.5, linewidth=2)
    cbar2 = plt.colorbar(h2[3], ax=ax2, label='Count (log scale)')

ax2.grid(True, alpha=0.3, linestyle=':', linewidth=0.5)
ax2.set_xlabel("Assistant turns (GPT-5)", fontsize=12, fontweight='bold')
ax2.set_ylabel("Assistant turns (GT)", fontsize=12, fontweight='bold')
ax2.set_title(f"Incorrect Predictions (n={len(xcoords_false)})", fontsize=13, fontweight='bold', color='darkred')
ax2.set_xticks(range(0, all_max_x + 1))
ax2.set_yticks(range(0, all_max_y + 1))

plt.suptitle("Assistant turns Distribution: Correct vs Incorrect Predictions (model=gpt-5)",
             fontsize=15, fontweight='bold', y=1.00)
plt.tight_layout()
plt.savefig("assistant_turns_correct_vs_incorrect.png", bbox_inches="tight")
plt.show()
# %%
from llama_index.embeddings.ollama import OllamaEmbedding
embedder = OllamaEmbedding(model_name="nomic-embed-text")

# %%
embeddings = []
for item in items:
    embeddings.append(embedder.get_text_embedding(item.query))
embeddings = np.array(embeddings)
# %%
embeddings.shape
# %%
import umap.umap_ as umap
# %%
reducer = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, metric='cosine', random_state=42)
# %%
reduced_embeddings = reducer.fit_transform(embeddings)
# %%
plt.scatter(reduced_embeddings[:, 0], reduced_embeddings[:, 1])

# %%
def num_tables(item: DatasetItemWithEvaluation) -> int:
    return len(("xxx\n" + item.schema_sql).split("CREATE TABLE")) - 1
# %%
num_tables_list = [num_tables(item) for item in items]
# %%
plt.hist(num_tables_list, bins=range(max(num_tables_list) + 1))
plt.xlabel("Number of tables")
plt.ylabel("Number of items")
plt.title("Number of tables per item")
plt.savefig("num_tables_per_item.png", dpi=300, bbox_inches="tight")
plt.show()
# %%
import re
# %%
def remove_comments(sql: str) -> str:
    return re.sub(r"\s*--.*?(\n|$)", "\n", sql, 0, re.IGNORECASE)


def num_data_rows(item: DatasetItemWithEvaluation) -> int:
    sql = remove_comments(item.data_sql)
    insert_statement = r"INSERT(.*?)VALUES(.*?)(;\n|$)"
    statements = re.findall(insert_statement, sql, re.DOTALL | re.IGNORECASE)

    total_rows = 0
    for statement in statements:
        data_items = r"\([^\)]*?\)"
        for item in re.findall(data_items, statement[1]):
            total_rows += 1
    return total_rows

# %%
num_data_rows_list = [num_data_rows(item) for item in items]
# %%
plt.hist(num_data_rows_list, bins=range(max(num_data_rows_list) + 1))
plt.xlabel("Number of data rows")
plt.ylabel("Number of items")
plt.title("Number of data rows per item")
plt.savefig("num_data_rows_per_item.png", dpi=300, bbox_inches="tight")
plt.show()
# %%
query_lengths = [len(item.query) for item in items]
# %%
minlen = min(query_lengths)
maxlen = max(query_lengths)
bins = list(range(minlen, maxlen + 1, 5))
plt.hist(query_lengths, bins=bins)
plt.xlabel("Query length, characters")
plt.ylabel("Number of items")
plt.title("Query length per item")
plt.savefig("query_length_per_item.png", dpi=300, bbox_inches="tight")
plt.show()
# %%

################ compute judge stats ##############
full_dataset = []
with open("committee_reviewed_dataset/exp/expand-10k/11_check_no_tools.jsonl", "r") as f:
    for line in f:
        item = DatasetItem.model_validate_json(line)
        full_dataset.append(item)


# %%
full_dataset[0].judgements
# %%

# %%
FACETS = [
    "data_is_natural",
    "trace_is_reasonable",
    "trace_is_sound",
    "reasoning_is_grounded",
    "answer_is_sound",
]

judged_items = [item for item in full_dataset if item.judgements]
total_judged = len(judged_items)

judgement_counts = Counter(len(item.judgements) for item in judged_items)
print("Judgements per item (count -> #items):")
for count in sorted(judgement_counts):
    share = judgement_counts[count] / total_judged if total_judged else 0.0
    print(f"  {count}: {judgement_counts[count]} items ({share:.1%})")

# Portion of items with 0/1/2/3+ favorable votes per facet
facet_positive_hist = {facet: Counter() for facet in FACETS}
for item in judged_items:
    for facet in FACETS:
        positives = sum(1 for j in item.judgements if getattr(j, facet) == 1)
        facet_positive_hist[facet][positives] += 1

for facet, counter in facet_positive_hist.items():
    print(f"\nFacet: {facet}")
    for count in sorted(counter):
        share = counter[count] / total_judged if total_judged else 0.0
        print(f"  {count} favorable: {counter[count]} items ({share:.1%})")
    ge2 = sum(v for k, v in counter.items() if k >= 2)
    ge3 = sum(v for k, v in counter.items() if k >= 3)
    if total_judged:
        print(f"  >=2 favorable: {ge2} items ({ge2/total_judged:.1%})")
        print(f"  >=3 favorable: {ge3} items ({ge3/total_judged:.1%})")

# %%
# Pairwise judge agreement/correlation per facet
judgements_by_model = defaultdict(dict)
for idx, item in enumerate(judged_items):
    for judgement in item.judgements:
        if judgement.model is None:
            continue
        judgements_by_model[judgement.model][idx] = judgement

models = sorted(judgements_by_model.keys())
pairwise_stats = {facet: {} for facet in FACETS}

for m1, m2 in combinations(models, 2):
    overlap = set(judgements_by_model[m1]) & set(judgements_by_model[m2])
    if not overlap:
        continue
    for facet in FACETS:
        vals = []
        for idx in overlap:
            j1 = judgements_by_model[m1][idx]
            j2 = judgements_by_model[m2][idx]
            vals.append((getattr(j1, facet), getattr(j2, facet)))
        matches = sum(1 for a, b in vals if a == b)
        agreement = matches / len(vals)
        arr1 = np.array([a for a, _ in vals], dtype=float)
        arr2 = np.array([b for _, b in vals], dtype=float)
        if arr1.std() == 0 or arr2.std() == 0:
            corr = None
        else:
            corr = float(np.corrcoef(arr1, arr2)[0, 1])
        pairwise_stats[facet][(m1, m2)] = {
            "overlap": len(vals),
            "agreement": agreement,
            "corr": corr,
        }

for facet in FACETS:
    print(f"\nPairwise judge alignment for facet '{facet}':")
    for (m1, m2), stats in sorted(pairwise_stats[facet].items()):
        corr_str = f"{stats['corr']:.3f}" if stats["corr"] is not None else "n/a"
        print(
            f"  {m1} vs {m2}: overlap={stats['overlap']}, "
            f"match_rate={stats['agreement']:.1%}, corr={corr_str}"
        )

# %%
