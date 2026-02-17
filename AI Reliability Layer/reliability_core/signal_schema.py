"""
Universal Signal Schema - Model-Agnostic Monitoring
Supports ML, LLM, time-series, streaming, IoT systems
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
from enum import Enum


class SignalType(Enum):
    INPUT_DATA = "input_data"
    PREDICTION = "prediction"
    UNCERTAINTY = "uncertainty"
    PERFORMANCE = "performance"
    RESOURCE = "resource"
    ALERT = "alert"
    OPERATOR_ACTION = "operator_action"


class Severity(Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Signal:
    """Universal signal container - schema-flexible"""
    timestamp: datetime
    signal_type: SignalType
    source_system: str
    data: Dict[str, Any]
    model_version: Optional[str] = None
    request_id: Optional[str] = None
    session_id: Optional[str] = None
    severity: Optional[Severity] = None
    tags: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)
        if isinstance(self.signal_type, str):
            self.signal_type = SignalType(self.signal_type)
        if isinstance(self.severity, str):
            self.severity = Severity(self.severity)


@dataclass
class DriftSignal(Signal):
    drift_score: float = 0.0
    drift_method: str = ""
    affected_features: List[str] = field(default_factory=list)
    baseline_window: str = ""
    
    def __post_init__(self):
        super().__post_init__()
        self.signal_type = SignalType.INPUT_DATA


@dataclass
class UncertaintySignal(Signal):
    confidence: float = 0.0
    uncertainty_type: str = ""
    prediction_interval: Optional[tuple] = None
    ensemble_variance: Optional[float] = None
    
    def __post_init__(self):
        super().__post_init__()
        self.signal_type = SignalType.UNCERTAINTY
