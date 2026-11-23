"""Validation-only score cutoffs for bounded review capacity."""

import numpy as np


def quota_threshold(scores, fraction):
    """Return a cutoff that excludes boundary ties and stays within floor(N*fraction)."""
    scores = np.asarray(scores, dtype=float)
    if not len(scores) or not np.isfinite(scores).all() or not 0 <= fraction < 1:
        raise ValueError("Expected finite scores and a fraction in [0, 1)")
    count = int(np.floor(len(scores) * fraction))
    first_excluded = np.partition(scores, len(scores) - count - 1)[len(scores) - count - 1]
    return float(np.nextafter(first_excluded, np.inf))
