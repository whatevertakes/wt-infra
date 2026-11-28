"""Shared read-only observation gate for deferred checks."""
import importlib.util
from pathlib import Path


def require_completed_observation(path, reviewed):
    if not reviewed:
        raise ValueError('inspect the observation and supply --observation-reviewed')
    module_path = Path(__file__).resolve().parents[1] / 'review_stability.py'
    spec = importlib.util.spec_from_file_location('review_stability', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.review(path)
    if not result['completion_marker_valid']:
        raise ValueError('24-hour completion marker is absent or invalid')
    return result
