"""
Test Suite for AI Reliability Layer
Validates core functionality and edge cases
"""
import pytest
import numpy as np
from datetime import datetime
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from reliability_core.signal_schema import Signal, SignalType, Severity
from reliability_core.ingestion import SignalIngestion
from reliability_core.engines.uncertainty_engine import UncertaintyQuantifier
from reliability_core.engines.decision_intelligence import DecisionIntelligence, DecisionAction
from reliability_core.safety.rollback_controller import SafetyController, TriggerCondition


class TestSignalSchema:
    def test_signal_creation(self):
        signal = Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system="test_system",
            data={"prediction": 1}
        )
        assert signal.source_system == "test_system"
        assert signal.signal_type == SignalType.PREDICTION
    
    def test_signal_from_string(self):
        signal = Signal(
            timestamp=datetime.now().isoformat(),
            signal_type="prediction",
            source_system="test",
            data={}
        )
        assert isinstance(signal.timestamp, datetime)
        assert signal.signal_type == SignalType.PREDICTION


class TestUncertaintyQuantifier:
    def setup_method(self):
        self.quantifier = UncertaintyQuantifier()
    
    def test_probabilistic_confidence(self):
        probs = np.array([0.1, 0.2, 0.7])
        estimate = self.quantifier.probabilistic_confidence(probs)
        assert estimate.confidence == 0.7
        assert estimate.uncertainty_type == "probabilistic"
        assert estimate.entropy is not None
    
    def test_ensemble_uncertainty(self):
        predictions = [0.8, 0.85, 0.75, 0.9]
        estimate = self.quantifier.ensemble_uncertainty(predictions)
        assert 0 < estimate.confidence < 1
        assert estimate.uncertainty_type == "ensemble"
        assert estimate.ensemble_variance is not None
    
    def test_entropy_based(self):
        logits = np.array([2.0, 1.0, 0.5])
        estimate = self.quantifier.entropy_based(logits)
        assert 0 <= estimate.confidence <= 1
        assert estimate.uncertainty_type == "entropy"
    
    def test_aggregate_reliability_score(self):
        from reliability_core.engines.uncertainty_engine import UncertaintyEstimate
        estimates = [
            UncertaintyEstimate(confidence=0.9, uncertainty_type="test"),
            UncertaintyEstimate(confidence=0.8, uncertainty_type="test"),
            UncertaintyEstimate(confidence=0.85, uncertainty_type="test")
        ]
        score = self.quantifier.aggregate_reliability_score(estimates)
        assert 0.8 <= score <= 0.9


class TestDecisionIntelligence:
    def setup_method(self):
        self.decision_intel = DecisionIntelligence()
    
    def test_high_confidence_low_risk(self):
        decision = self.decision_intel.evaluate_decision(
            prediction_confidence=0.95,
            uncertainty_estimate=0.05,
            drift_score=0.1,
            historical_accuracy=0.92
        )
        assert decision.action == DecisionAction.TRUST
        assert decision.risk_score < 0.3
    
    def test_low_confidence_high_risk(self):
        decision = self.decision_intel.evaluate_decision(
            prediction_confidence=0.5,
            uncertainty_estimate=0.7,
            drift_score=0.8,
            historical_accuracy=0.7
        )
        assert decision.action in [DecisionAction.DEFER_TO_HUMAN, DecisionAction.FALLBACK]
        assert decision.risk_score > 0.5
    
    def test_risk_aware_threshold(self):
        base = 0.8
        threshold = self.decision_intel.risk_aware_threshold(
            base,
            {'critical_system': True, 'regulatory_compliance': True}
        )
        assert threshold > base
    
    def test_alert_fatigue_prevention(self):
        # Simulate many alerts
        for _ in range(15):
            self.decision_intel._should_alert(DecisionAction.REQUEST_REVIEW, 0.5)
        
        # Should suppress low-risk alerts
        should_alert = self.decision_intel._should_alert(DecisionAction.REQUEST_REVIEW, 0.5)
        assert not should_alert
        
        # Should still alert on high risk
        should_alert = self.decision_intel._should_alert(DecisionAction.DEFER_TO_HUMAN, 0.9)
        assert should_alert


class TestSafetyController:
    def setup_method(self):
        self.controller = SafetyController(db_path=":memory:")
    
    def test_severe_drift_trigger(self):
        trigger = self.controller.evaluate_trigger(
            "test_system",
            {'drift_score': 0.85}
        )
        assert trigger == TriggerCondition.SEVERE_DRIFT
    
    def test_sustained_uncertainty_trigger(self):
        trigger = self.controller.evaluate_trigger(
            "test_system",
            {'uncertainty': 0.4, 'sustained_minutes': 15}
        )
        assert trigger == TriggerCondition.SUSTAINED_UNCERTAINTY
    
    def test_rollback_execution(self):
        rollback_called = []
        
        def test_rollback(version):
            rollback_called.append(version)
        
        self.controller.register_rollback_handler("test_system", test_rollback)
        
        event = self.controller.execute_safety_action(
            source_system="test_system",
            trigger=TriggerCondition.SEVERE_DRIFT,
            current_version="v2.0",
            fallback_version="v1.9",
            trigger_data={'drift_score': 0.9}
        )
        
        assert event.success
        assert "v1.9" in rollback_called
    
    def test_circuit_breaker(self):
        self.controller.enable_circuit_breaker("test_system")
        
        event = self.controller.execute_safety_action(
            source_system="test_system",
            trigger=TriggerCondition.SEVERE_DRIFT,
            current_version="v2.0",
            fallback_version="v1.9",
            trigger_data={}
        )
        
        assert not event.success
        assert "circuit breaker" in event.error_message.lower()


class TestSignalIngestion:
    def setup_method(self):
        self.ingestion = SignalIngestion(db_path=":memory:", buffer_size=5)
    
    def test_ingest_and_flush(self):
        signals = [
            Signal(
                timestamp=datetime.now(),
                signal_type=SignalType.PREDICTION,
                source_system="test",
                data={"value": i}
            )
            for i in range(10)
        ]
        
        for sig in signals:
            self.ingestion.ingest(sig)
        
        # Should auto-flush at buffer_size
        results = self.ingestion.query(source_system="test")
        assert len(results) >= 5
    
    def test_query_filters(self):
        signal = Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system="system_a",
            data={"value": 1}
        )
        self.ingestion.ingest(signal)
        self.ingestion.flush()
        
        results = self.ingestion.query(source_system="system_a")
        assert len(results) == 1
        assert results[0]['source_system'] == "system_a"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
