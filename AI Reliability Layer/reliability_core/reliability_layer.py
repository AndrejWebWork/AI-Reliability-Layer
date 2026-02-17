"""
AI Reliability Layer - Main Orchestrator
Integrates all components into unified system
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from .signal_schema import Signal, SignalType, Severity
from .ingestion import SignalIngestion
from .engines.correlation_engine import CorrelationEngine
from .engines.uncertainty_engine import UncertaintyQuantifier
from .engines.decision_intelligence import DecisionIntelligence
from .safety.rollback_controller import SafetyController, TriggerCondition
from .incident.timeline_reconstructor import IncidentReconstructor, TimelineEvent
from .adapters.universal_adapters import create_adapter


class ReliabilityLayer:
    """Main orchestrator for AI Reliability Layer"""
    
    def __init__(self, db_path: str = "reliability.db"):
        self.ingestion = SignalIngestion(db_path)
        self.correlation_engine = CorrelationEngine()
        self.uncertainty_quantifier = UncertaintyQuantifier()
        self.decision_intelligence = DecisionIntelligence()
        self.safety_controller = SafetyController(db_path)
        self.incident_reconstructor = IncidentReconstructor(db_path)
        
        self.active_incidents: Dict[str, str] = {}  # system -> incident_id
        self.adapters: Dict[str, Any] = {}
    
    def register_system(self, system_name: str, system_type: str, 
                       model_version: str, rollback_handler: Optional[callable] = None):
        """Register new AI system"""
        adapter = create_adapter(system_type, system_name, model_version)
        self.adapters[system_name] = adapter
        
        if rollback_handler:
            self.safety_controller.register_rollback_handler(system_name, rollback_handler)
    
    def monitor_prediction(self, system_name: str, input_data: Any, 
                          prediction: Any, uncertainty_data: Optional[Dict] = None,
                          metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Monitor single prediction with full reliability analysis"""
        
        if system_name not in self.adapters:
            raise ValueError(f"System {system_name} not registered")
        
        adapter = self.adapters[system_name]
        
        # Capture signals
        input_signal = adapter.capture_input(input_data)
        pred_signal = adapter.capture_prediction(prediction, metadata)
        
        self.ingestion.ingest(input_signal)
        self.ingestion.ingest(pred_signal)
        
        # Uncertainty quantification
        uncertainty_estimate = None
        if uncertainty_data:
            uncertainty_estimate = self.uncertainty_quantifier.model_specific_adapter(
                uncertainty_data,
                metadata.get('model_type', 'default') if metadata else 'default'
            )
            
            unc_signal = adapter.capture_uncertainty({
                'confidence': uncertainty_estimate.confidence,
                'uncertainty_type': uncertainty_estimate.uncertainty_type,
                'entropy': uncertainty_estimate.entropy
            })
            self.ingestion.ingest(unc_signal)
        
        # Decision intelligence
        decision = None
        if uncertainty_estimate:
            decision = self.decision_intelligence.evaluate_decision(
                prediction_confidence=uncertainty_estimate.confidence,
                uncertainty_estimate=1 - uncertainty_estimate.confidence,
                drift_score=metadata.get('drift_score', 0) if metadata else 0,
                historical_accuracy=metadata.get('accuracy', 0.9) if metadata else 0.9,
                context=metadata
            )
        
        # Check for safety triggers
        self._check_safety_triggers(system_name, {
            'drift_score': metadata.get('drift_score', 0) if metadata else 0,
            'uncertainty': 1 - uncertainty_estimate.confidence if uncertainty_estimate else 0,
            'performance_drop_pct': metadata.get('performance_drop', 0) if metadata else 0
        })
        
        return {
            'uncertainty': uncertainty_estimate,
            'decision': decision,
            'timestamp': datetime.now().isoformat()
        }
    
    def detect_drift_anomaly_correlation(self, system_name: str, 
                                        lookback_hours: int = 24) -> List[Dict]:
        """Detect correlations between drift and anomalies"""
        from datetime import timedelta
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=lookback_hours)
        
        # Query drift signals
        drift_signals = self.ingestion.query(
            source_system=system_name,
            start_time=start_time,
            end_time=end_time,
            signal_type=SignalType.INPUT_DATA.value
        )
        
        # Query anomaly/uncertainty signals
        anomaly_signals = self.ingestion.query(
            source_system=system_name,
            start_time=start_time,
            end_time=end_time,
            signal_type=SignalType.UNCERTAINTY.value
        )
        
        # Correlate
        correlation = self.correlation_engine.correlate_signals(
            drift_signals,
            anomaly_signals,
            f"{system_name}_drift",
            f"{system_name}_uncertainty"
        )
        
        results = []
        if correlation:
            results.append({
                'correlation': correlation,
                'root_causes': self.correlation_engine.rank_root_causes(f"{system_name}_uncertainty")
            })
        
        return results
    
    def _check_safety_triggers(self, system_name: str, signal_data: Dict):
        """Check if safety triggers are met"""
        trigger = self.safety_controller.evaluate_trigger(system_name, signal_data)
        
        if trigger:
            # Create incident if not already active
            if system_name not in self.active_incidents:
                incident_id = self.incident_reconstructor.create_incident(
                    system_name,
                    {
                        'description': f'Safety trigger: {trigger.value}',
                        'severity': 'HIGH',
                        'trigger_data': signal_data
                    }
                )
                self.active_incidents[system_name] = incident_id
            
            # Log to incident timeline
            incident_id = self.active_incidents[system_name]
            self.incident_reconstructor.add_timeline_event(
                incident_id,
                TimelineEvent(
                    timestamp=datetime.now(),
                    event_type="SAFETY_TRIGGER",
                    source_system=system_name,
                    description=f"Trigger: {trigger.value}",
                    severity="HIGH",
                    data=signal_data
                )
            )
    
    def get_system_health(self, system_name: str) -> Dict[str, Any]:
        """Get comprehensive system health report"""
        from datetime import timedelta
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=1)
        
        signals = self.ingestion.query(
            source_system=system_name,
            start_time=start_time,
            end_time=end_time
        )
        
        # Aggregate metrics
        uncertainty_signals = [s for s in signals if s['signal_type'] == SignalType.UNCERTAINTY.value]
        
        avg_confidence = 0
        if uncertainty_signals:
            import json
            confidences = []
            for s in uncertainty_signals:
                data = json.loads(s['data']) if isinstance(s['data'], str) else s['data']
                if 'confidence' in data:
                    confidences.append(data['confidence'])
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        return {
            'system_name': system_name,
            'timestamp': datetime.now().isoformat(),
            'signal_count_1h': len(signals),
            'avg_confidence': avg_confidence,
            'active_incident': self.active_incidents.get(system_name),
            'health_status': 'HEALTHY' if avg_confidence > 0.8 else 'DEGRADED'
        }
    
    def export_incident_report(self, system_name: str, format: str = "markdown") -> str:
        """Export incident report for system"""
        if system_name not in self.active_incidents:
            return "No active incidents"
        
        incident_id = self.active_incidents[system_name]
        return self.incident_reconstructor.export_incident(incident_id, format)
    
    def shutdown(self):
        """Graceful shutdown - flush all buffers"""
        self.ingestion.flush()
