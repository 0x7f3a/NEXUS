"""Optional training and evaluation for the linear ranking model."""

from nexus.ml.dataset import TrainingExample, load_seed_examples
from nexus.ml.evaluation import RankingMetrics, evaluate_weights
from nexus.ml.training import TrainingResult, TrainingUnavailable, train_linear_ranker

__all__ = [
    "RankingMetrics",
    "TrainingExample",
    "TrainingResult",
    "TrainingUnavailable",
    "evaluate_weights",
    "load_seed_examples",
    "train_linear_ranker",
]
