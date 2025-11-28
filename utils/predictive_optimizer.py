# utils/predictive_optimizer.py
# Lightweight predictive optimizer: uses historical request counts to suggest level.

import logging, statistics

logger = logging.getLogger("predictive")

class PredictiveOptimizer:
    """
    Dummy predictor: returns recommended optimization level 0..3
    - 0: no optimization
    - 1: light (image compression)
    - 2: medium (Muzeel pruning)
    - 3: heavy (MAML conversion)
    """

    def __init__(self):
        self.history = []  # store numeric indicators (e.g., traffic rate)

    def record(self, metric_value: float):
        self.history.append(metric_value)
        if len(self.history) > 1000:
            self.history.pop(0)

    def recommend_level(self):
        if not self.history:
            return 2
        avg = float(statistics.mean(self.history[-20:])) if len(self.history) >= 3 else float(self.history[-1])
        # map average to levels (simple mapping)
        if avg < 10:
            return 1
        if avg < 50:
            return 2
        return 3
