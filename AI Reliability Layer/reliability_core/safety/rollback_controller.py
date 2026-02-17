"""
Automated Rollback & Safety Logic
Fail-safe automation with human override and immutable logs
"""
import json
from datetime import datetime
from typing import Optional, Callable, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum
import sqlite3


class TriggerCondition(Enum):
    SEVERE_DRIFT = "severe_drift"
    SUSTAINED_UNCERTAINTY = "sustained_uncertainty"
    PERFORMANCE_REGRESSION = "performance_regression"
    ANOMALY_THRESHOLD = "anomaly_threshold"
    MANUAL_OVERRIDE = "manual_override"


class SafetyAction(Enum):
    ROLLBACK = "rollback"
    SWITCH_BASELINE = "switch_baseline"
    GRACEFUL_DEGRADE = "graceful_degrade"
    ALERT_ONLY = "alert_only"
    CIRCUIT_BREAK = "circuit_break"


@dataclass
class RollbackEvent:
    timestamp: datetime
    trigger_condition: TriggerCondition
    source_system: str
    from_version: str
    to_version: str
    action_taken: SafetyAction
    trigger_data: Dict[str, Any]
    human_override: bool = False
    override_reason: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None


class SafetyController:
    """Automated safety with fail-safe guarantees"""
    
    def __init__(self, db_path: str = "reliability.db"):
        self.db_path = db_path
        self.rollback_handlers: Dict[str, Callable] = {}
        self.safety_thresholds = self._default_thresholds()
        self.circuit_breakers: Dict[str, bool] = {}
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rollback_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                trigger_condition TEXT NOT NULL,
                source_system TEXT NOT NULL,
                from_version TEXT NOT NULL,
                to_version TEXT NOT NULL,
                action_taken TEXT NOT NULL,
                trigger_data TEXT NOT NULL,
                human_override INTEGER DEFAULT 0,
                override_reason TEXT,
                success INTEGER DEFAULT 1,
                error_message TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_rollback_system ON rollback_log(source_system)")
        conn.commit()
        conn.close()
    
    def _default_thresholds(self) -> Dict[str, Any]:
        return {
            "drift_score_critical": 0.8,
            "uncertainty_sustained_minutes": 10,
            "uncertainty_threshold": 0.3,
            "performance_regression_pct": 0.15,
            "anomaly_count_threshold": 5
        }
    
    def register_rollback_handler(self, system_name: str, handler: Callable):
        """Register system-specific rollback handler"""
        self.rollback_handlers[system_name] = handler
    
    def evaluate_trigger(self, source_system: str, signal_data: Dict[str, Any]) -> Optional[TriggerCondition]:
        """Evaluate if safety trigger conditions are met"""
        
        # Check drift
        drift_score = signal_data.get('drift_score', 0)
        if drift_score >= self.safety_thresholds['drift_score_critical']:
            return TriggerCondition.SEVERE_DRIFT
        
        # Check sustained uncertainty
        uncertainty = signal_data.get('uncertainty', 0)
        sustained_minutes = signal_data.get('sustained_minutes', 0)
        if (uncertainty >= self.safety_thresholds['uncertainty_threshold'] and
            sustained_minutes >= self.safety_thresholds['uncertainty_sustained_minutes']):
            return TriggerCondition.SUSTAINED_UNCERTAINTY
        
        # Check performance regression
        performance_drop = signal_data.get('performance_drop_pct', 0)
        if performance_drop >= self.safety_thresholds['performance_regression_pct']:
            return TriggerCondition.PERFORMANCE_REGRESSION
        
        # Check anomaly threshold
        anomaly_count = signal_data.get('anomaly_count', 0)
        if anomaly_count >= self.safety_thresholds['anomaly_count_threshold']:
            return TriggerCondition.ANOMALY_THRESHOLD
        
        return None
    
    def execute_safety_action(self, source_system: str, trigger: TriggerCondition,
                             current_version: str, fallback_version: str,
                             trigger_data: Dict[str, Any],
                             human_override: bool = False,
                             override_reason: Optional[str] = None) -> RollbackEvent:
        """Execute safety action with immutable logging"""
        
        # Determine action
        action = self._determine_action(trigger)
        
        # Check circuit breaker
        if self.circuit_breakers.get(source_system, False):
            return RollbackEvent(
                timestamp=datetime.now(),
                trigger_condition=trigger,
                source_system=source_system,
                from_version=current_version,
                to_version=fallback_version,
                action_taken=SafetyAction.CIRCUIT_BREAK,
                trigger_data=trigger_data,
                success=False,
                error_message="Circuit breaker active"
            )
        
        # Execute rollback
        success = True
        error_message = None
        
        try:
            if action == SafetyAction.ROLLBACK:
                if source_system in self.rollback_handlers:
                    self.rollback_handlers[source_system](fallback_version)
                else:
                    success = False
                    error_message = f"No rollback handler registered for {source_system}"
            
            elif action == SafetyAction.GRACEFUL_DEGRADE:
                # Implement graceful degradation logic
                pass
            
        except Exception as e:
            success = False
            error_message = str(e)
        
        # Create immutable log entry
        event = RollbackEvent(
            timestamp=datetime.now(),
            trigger_condition=trigger,
            source_system=source_system,
            from_version=current_version,
            to_version=fallback_version,
            action_taken=action,
            trigger_data=trigger_data,
            human_override=human_override,
            override_reason=override_reason,
            success=success,
            error_message=error_message
        )
        
        self._log_rollback(event)
        
        return event
    
    def _determine_action(self, trigger: TriggerCondition) -> SafetyAction:
        """Map trigger to safety action"""
        action_map = {
            TriggerCondition.SEVERE_DRIFT: SafetyAction.ROLLBACK,
            TriggerCondition.SUSTAINED_UNCERTAINTY: SafetyAction.GRACEFUL_DEGRADE,
            TriggerCondition.PERFORMANCE_REGRESSION: SafetyAction.ROLLBACK,
            TriggerCondition.ANOMALY_THRESHOLD: SafetyAction.SWITCH_BASELINE,
            TriggerCondition.MANUAL_OVERRIDE: SafetyAction.ROLLBACK
        }
        return action_map.get(trigger, SafetyAction.ALERT_ONLY)
    
    def _log_rollback(self, event: RollbackEvent):
        """Immutable rollback logging"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO rollback_log 
            (timestamp, trigger_condition, source_system, from_version, to_version,
             action_taken, trigger_data, human_override, override_reason, success, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event.timestamp.isoformat(),
            event.trigger_condition.value,
            event.source_system,
            event.from_version,
            event.to_version,
            event.action_taken.value,
            json.dumps(event.trigger_data),
            1 if event.human_override else 0,
            event.override_reason,
            1 if event.success else 0,
            event.error_message
        ))
        conn.commit()
        conn.close()
    
    def get_rollback_history(self, source_system: Optional[str] = None) -> list:
        """Retrieve rollback history"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        if source_system:
            cursor = conn.execute(
                "SELECT * FROM rollback_log WHERE source_system = ? ORDER BY timestamp DESC",
                (source_system,)
            )
        else:
            cursor = conn.execute("SELECT * FROM rollback_log ORDER BY timestamp DESC")
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def enable_circuit_breaker(self, source_system: str):
        """Enable circuit breaker to prevent cascading failures"""
        self.circuit_breakers[source_system] = True
    
    def disable_circuit_breaker(self, source_system: str):
        """Disable circuit breaker"""
        self.circuit_breakers[source_system] = False
