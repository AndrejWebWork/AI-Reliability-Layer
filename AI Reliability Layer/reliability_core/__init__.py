"""
AI Reliability Layer
World-class AI reliability system - 100% free & open-source
"""

__version__ = "1.0.0"
__author__ = "AI Reliability Engineering Team"

from .reliability_layer import ReliabilityLayer
from .signal_schema import Signal, SignalType, Severity

__all__ = [
    'ReliabilityLayer',
    'Signal',
    'SignalType',
    'Severity'
]
