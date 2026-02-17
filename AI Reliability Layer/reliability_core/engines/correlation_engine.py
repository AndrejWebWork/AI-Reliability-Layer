"""
Drift-Anomaly Correlation Engine
Correlates signals across time and generates causal hypotheses
"""
import numpy as np
from scipy import stats
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import networkx as nx


@dataclass
class Correlation:
    signal_a: str
    signal_b: str
    correlation_score: float
    lag_seconds: float
    confidence: float
    hypothesis: str


@dataclass
class CausalHypothesis:
    cause: str
    effect: str
    strength: float
    evidence: List[str]
    timestamp: datetime


class CorrelationEngine:
    """Cross-signal correlation with temporal awareness"""
    
    def __init__(self, max_lag_minutes: int = 30):
        self.max_lag_seconds = max_lag_minutes * 60
        self.correlation_history = []
        self.causal_graph = nx.DiGraph()
    
    def correlate_signals(self, signals_a: List[dict], signals_b: List[dict],
                          signal_a_name: str, signal_b_name: str) -> Optional[Correlation]:
        """Temporal cross-correlation between two signal streams"""
        if len(signals_a) < 3 or len(signals_b) < 3:
            return None
        
        # Extract time series
        ts_a = [(datetime.fromisoformat(s['timestamp']), s) for s in signals_a]
        ts_b = [(datetime.fromisoformat(s['timestamp']), s) for s in signals_b]
        
        # Align to common time grid
        values_a, values_b, lag = self._align_timeseries(ts_a, ts_b)
        
        if len(values_a) < 3:
            return None
        
        # Compute correlation
        corr, p_value = stats.pearsonr(values_a, values_b)
        
        if abs(corr) < 0.3 or p_value > 0.05:
            return None
        
        # Generate hypothesis
        hypothesis = self._generate_hypothesis(signal_a_name, signal_b_name, corr, lag)
        
        correlation = Correlation(
            signal_a=signal_a_name,
            signal_b=signal_b_name,
            correlation_score=corr,
            lag_seconds=lag,
            confidence=1 - p_value,
            hypothesis=hypothesis
        )
        
        self.correlation_history.append(correlation)
        self._update_causal_graph(correlation)
        
        return correlation
    
    def _align_timeseries(self, ts_a: List[Tuple], ts_b: List[Tuple]) -> Tuple[np.ndarray, np.ndarray, float]:
        """Align two time series with lag detection"""
        # Simple alignment: find overlapping time window
        start_a, start_b = ts_a[0][0], ts_b[0][0]
        end_a, end_b = ts_a[-1][0], ts_b[-1][0]
        
        start = max(start_a, start_b)
        end = min(end_a, end_b)
        
        # Extract numeric values (drift scores, uncertainty, etc.)
        values_a = []
        values_b = []
        
        for t, sig in ts_a:
            if start <= t <= end:
                val = self._extract_numeric_value(sig)
                if val is not None:
                    values_a.append(val)
        
        for t, sig in ts_b:
            if start <= t <= end:
                val = self._extract_numeric_value(sig)
                if val is not None:
                    values_b.append(val)
        
        # Truncate to same length
        min_len = min(len(values_a), len(values_b))
        values_a = values_a[:min_len]
        values_b = values_b[:min_len]
        
        lag = (start_b - start_a).total_seconds() if start_b > start_a else 0
        
        return np.array(values_a), np.array(values_b), lag
    
    def _extract_numeric_value(self, signal: dict) -> Optional[float]:
        """Extract numeric value from signal data"""
        data = signal.get('data', {})
        if isinstance(data, str):
            import json
            data = json.loads(data)
        
        # Try common numeric fields
        for key in ['drift_score', 'confidence', 'uncertainty', 'value', 'score']:
            if key in data:
                return float(data[key])
        
        # Try first numeric value
        for v in data.values():
            if isinstance(v, (int, float)):
                return float(v)
        
        return None
    
    def _generate_hypothesis(self, signal_a: str, signal_b: str, corr: float, lag: float) -> str:
        """Generate causal hypothesis from correlation"""
        direction = "increases" if corr > 0 else "decreases"
        
        if lag > 60:
            lag_desc = f"{lag/60:.1f} minutes after"
            return f"{signal_a} {direction} → {signal_b} {direction} ({lag_desc})"
        elif lag > 0:
            return f"{signal_a} {direction} → {signal_b} {direction} (lag: {lag:.0f}s)"
        else:
            return f"{signal_a} ↔ {signal_b} {direction} simultaneously"
    
    def _update_causal_graph(self, correlation: Correlation):
        """Build causal graph from correlations"""
        self.causal_graph.add_edge(
            correlation.signal_a,
            correlation.signal_b,
            weight=abs(correlation.correlation_score),
            lag=correlation.lag_seconds
        )
    
    def rank_root_causes(self, affected_signal: str) -> List[Tuple[str, float]]:
        """Rank potential root causes for an affected signal"""
        if affected_signal not in self.causal_graph:
            return []
        
        # Find all paths leading to affected signal
        root_causes = []
        for node in self.causal_graph.nodes():
            if node != affected_signal and nx.has_path(self.causal_graph, node, affected_signal):
                try:
                    path_length = nx.shortest_path_length(self.causal_graph, node, affected_signal)
                    # Weight by inverse path length (closer = more likely root cause)
                    score = 1.0 / (path_length + 1)
                    root_causes.append((node, score))
                except nx.NetworkXNoPath:
                    continue
        
        return sorted(root_causes, key=lambda x: x[1], reverse=True)
    
    def detect_correlation_patterns(self) -> Dict[str, List[str]]:
        """Detect recurring correlation patterns"""
        patterns = {
            "drift_before_anomaly": [],
            "uncertainty_spike": [],
            "performance_degradation": []
        }
        
        for corr in self.correlation_history:
            if "drift" in corr.signal_a.lower() and "anomaly" in corr.signal_b.lower():
                if corr.lag_seconds > 0:
                    patterns["drift_before_anomaly"].append(corr.hypothesis)
            
            if "uncertainty" in corr.signal_a.lower() or "uncertainty" in corr.signal_b.lower():
                if abs(corr.correlation_score) > 0.7:
                    patterns["uncertainty_spike"].append(corr.hypothesis)
            
            if "performance" in corr.signal_a.lower() or "latency" in corr.signal_a.lower():
                if corr.correlation_score < -0.5:
                    patterns["performance_degradation"].append(corr.hypothesis)
        
        return patterns
