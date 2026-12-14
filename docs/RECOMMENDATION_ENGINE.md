# Recommendation engine

NEXUS recommends tools for one assessment stage at a time. Every recommendation is local, explainable
and advisory.

## Inputs

From the stage: name, category, description, objectives, operating system, environment, ATT&CK
techniques, notes, evidence and the categories of connected stages.

From the catalog: category, capabilities, description, platforms, relevant stage categories,
input requirements, dependencies, limitations, ATT&CK mappings and environments.

## Features

`nexus/recommender/features.py` builds one `FeatureVector` per (stage, tool) pair. All values are
0–1 and inspectable.

| Feature | Definition |
| --- | --- |
| `category_match` | 1 if the stage category is in `tool.node_categories`, else 0 |
| `platform_match` | 1 if `tool.platforms` includes the OS that runs NEXUS (or the tool supports all), else 0. The stage OS is the target, not the host |
| `environment_match` | Token overlap between stage environment and tool environments; 0.5 when the stage gives none |
| `technique_overlap` | `|stage techniques ∩ tool techniques| / |stage techniques|` |
| `objective_similarity` | IDF-weighted cosine between objectives + description and tool capabilities |
| `capability_similarity` | Same cosine using all stage text |
| `neighbour_affinity` | Share of connected stage categories inside the tool's scope |
| `context_depth` | 1 when both objectives and description exist, 0.5 for one, 0 for neither |

Text is lowercased, stop-word filtered and lightly stemmed (`-s`, `-ing`, `-ed`, `-ies`). IDF is
computed over the catalog documents at engine construction.

## Scoring

The deterministic baseline is a normalised weighted sum:

| Feature | Weight |
| --- | --- |
| `category_match` | 0.30 |
| `platform_match` | 0.12 |
| `environment_match` | 0.06 |
| `technique_overlap` | 0.14 |
| `objective_similarity` | 0.16 |
| `capability_similarity` | 0.14 |
| `neighbour_affinity` | 0.05 |
| `context_depth` | 0.03 |

```
score = Σ(weight_i × feature_i) / Σ(weight_i)
```

Results below `min_recommendation_score` (default 0.30) are dropped; the remaining list is sorted and
limited to `max_recommendations_per_node` (default 5). Both are configurable in Settings.

Scores are relative to the curated catalog, not a measurement of real-world effectiveness. The
report and UI say so.

## Explanations

`nexus/recommender/explanations.py` writes reasons from the actual feature values:

- whether the stage category is inside or outside the tool's documented scope,
- which documented capabilities overlap the objectives,
- which ATT&CK techniques the tool lists that this stage also uses,
- whether the tool is listed for the machine that runs NEXUS, with an explicit warning when it is not,
- environment fit when the stage provides one,
- connected stages that also fall inside the tool's scope,
- a note when the stage provides too little context.

Each card also shows prerequisites, limitations, alternatives and the official documentation link.
No confidence values are fabricated.

## Trained ranker (optional)

`nexus/recommender/ranking.py` loads a JSON artifact with non-negative linear weights:

```json
{
  "model_type": "linear-weights",
  "version": "v1",
  "method": "logistic-regression",
  "weights": {"category_match": 0.155, "...": 0.0},
  "metrics": {"training_auc": 0.9701}
}
```

If the file is missing, invalid, or has negative/unknown weights, NEXUS falls back to the baseline and
adds a note that says so. A loaded artifact changes the label to
`Trained linear ranker <version> (logistic-regression)`.

A shipped artifact exists at `nexus/recommender/models/ranking-v1.json`. **It is not enabled by
default.** Enable it in Settings → Ranking model.

### Training

```bash
pip install -e ".[ml]"
python scripts/train_model.py --output nexus/recommender/models/ranking-v1.json
python scripts/evaluate_model.py
```

The seed dataset is `nexus/ml/data/training_examples.json`: 22 analyst-labelled stage descriptions
with preferred tools, producing 462 rows against 21 tools. Scikit-learn logistic regression is
trained with balanced classes. Absolute coefficients are clipped at zero and normalised to sum to 1.

### Honest evaluation

Measured on the same 22-example seed set used for training, so these are fit diagnostics, not
generalisation estimates:

| Metric | Baseline | Trained v1 |
| --- | --- | --- |
| Precision@3 | 0.4242 | 0.4697 |
| Mean reciprocal rank | 0.9205 | 0.9545 |
| Coverage | 0.9545 | 1.0000 |
| Training AUC | — | 0.9701 |

The dataset is small. Treat the trained ranker as experimental; the baseline remains the default.


## Semantic backend

`SemanticModel` defaults to deterministic token overlap. Selecting **Sentence Transformers** in
Settings attempts a lazy, local load of `all-MiniLM-L6-v2`; if the optional dependency or model is
unavailable, the engine falls back to token overlap and records that in the method notes. No model
is downloaded at start-up and no cloud inference is used.

## Alternatives

For each recommended tool, alternatives are the next highest-scoring tools from the same catalog that
are not the tool itself. They are informational, not ranked recommendations.

## Limitations

- The catalog is curated, not exhaustive; absence of a tool is not a statement about it.
- Text similarity rewards shared vocabulary, not assessment quality.
- Platform filtering checks the machine that runs NEXUS, not the target OS; it uses documented support, not tested installations.
- Graph context is a simple neighbour-category affinity, not path analysis.
- LightGBM is not used in the shipped inference path; see the architecture trade-offs.
