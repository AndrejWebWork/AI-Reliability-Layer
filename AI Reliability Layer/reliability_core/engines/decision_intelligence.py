"""
Decision Intelligence Layer
Risk-aware decision making with human deferral logic
"""
import numpy as np
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class DecisionAction(Enum):
    TRUST = "trust"
    DEFER_TO_HUMAN = "defer_to_human"
    REQUEST_REVIEW = "request_review"
    REJECT = "reject"
    FALLBACK = "fallback"


@dataclass
class DecisionRecommendation:
    action: DecisionAction
    confidence: float
    reasoning: str
    risk_score: float
    cost_of_error: float
    should_alert: bool


class DecisionIntelligence:
    """When to trust predictions, when to defer to humans"""
    
    def __init__(self):
        self.cost_matrix = self._default_cost_matrix()
        self.alert_history = []
        self.alert_fatigue_threshold = 10  # alerts per hour
    
    def _default_cost_matrix(self) -> Dict[str, float]:
        """Cost of different error types"""
        return {
            "false_positive": 1.0,
            "false_negative": 10.0,
            "human_review": 5.0,
            "system_downtime": 100.0
        }
    
    def evaluate_decision(self, 
                         prediction_confidence: float,
                         uncertainty_estimate: float,
                         drift_score: float,
                         historical_accuracy: float,
                         context: Optional[Dict] = None) -> DecisionRecommendation:
        """Evaluate whether to trust a prediction"""
        
        # Calculate risk score
        risk_score = self._calculate_risk(
            prediction_confidence,
            uncertainty_estimate,
            drift_score,
            historical_accuracy
        )
        
        # Calculate cost of error
        cost_of_error = self._estimate_cost_of_error(risk_score, context)
        
        # Determine action
        action, reasoning = self._determine_action(
            prediction_confidence,
            uncertainty_estimate,
            risk_score,
            cost_of_error
        )
        
        # Check alert fatigue
        should_alert = self._should_alert(action, risk_score)
        
        return DecisionRecommendation(
            action=action,
            confidence=prediction_confidence,
            reasoning=reasoning,
            risk_score=risk_score,
            cost_of_error=cost_of_error,
            should_alert=should_alert
        )
    
    def _calculate_risk(self, confidence: float, uncertainty: float,
                       drift: float, accuracy: float) -> float:
        """Composite risk score"""
        # Weighted combination of risk factors
        risk = (
            (1 - confidence) * 0.3 +
            uncertainty * 0.3 +
            drift * 0.2 +
            (1 - accuracy) * 0.2
        )
        return np.clip(risk, 0, 1)
    
    def _estimate_cost_of_error(self, risk_score: float, 
                                context: Optional[Dict]) -> float:
        """Estimate expected cost of making wrong decision"""
        base_cost = self.cost_matrix["false_negative"]
        
        # Adjust based on context
        if context:
            if context.get("critical_system", False):
                base_cost *= 2.0
            if context.get("user_facing", False):
                base_cost *= 1.5
        
        # Expected cost = risk * cost
        return risk_score * base_cost
    
    def _determine_action(self, confidence: float, uncertainty: float,
                         risk_score: float, cost_of_error: float) -> Tuple[DecisionAction, str]:
        """Determine recommended action"""
        
        # High confidence, low risk → Trust
        if confidence >= 0.9 and risk_score < 0.2:
            return DecisionAction.TRUST, "High confidence, low risk"
        
        # Very high risk → Defer to human
        if risk_score >= 0.7 or cost_of_error >= 50:
            return DecisionAction.DEFER_TO_HUMAN, f"High risk ({risk_score:.2f}) or cost ({cost_of_error:.1f})"
        
        # High uncertainty → Request review
        if uncertainty >= 0.5:
            return DecisionAction.REQUEST_REVIEW, f"High uncertainty ({uncertainty:.2f})"
        
        # Medium confidence, medium risk → Request review
        if 0.6 <= confidence < 0.9 and 0.3 <= risk_score < 0.7:
            return DecisionAction.REQUEST_REVIEW, "Medium confidence and risk"
        
        # Low confidence → Fallback
        if confidence < 0.6:
            return DecisionAction.FALLBACK, f"Low confidence ({confidence:.2f})"
        
        # Default: Trust with monitoring
        return DecisionAction.TRUST, "Acceptable confidence and risk"
    
    def _should_alert(self, action: DecisionAction, risk_score: float) -> bool:
        """Prevent alert fatigue"""
        from datetime import datetime, timedelta
        
        # Always alert on critical actions
        if action in [DecisionAction.DEFER_TO_HUMAN, DecisionAction.REJECT]:
            return True
        
        # Check alert rate
        now = datetime.now()
        recent_alerts = [
            a for a in self.alert_history
            if (now - a).total_seconds() < 3600
        ]
        
        if len(recent_alerts) >= self.alert_fatigue_threshold:
            # Only alert on high risk
            if risk_score >= 0.8:
                self.alert_history.append(now)
                return True
            return False
        
        # Normal alerting
        if action != DecisionAction.TRUST:
            self.alert_history.append(now)
            return True
        
        return False
    
    def calibrate_thresholds(self, historical_decisions: list):
        """Calibrate decision thresholds based on outcomes"""
        # Analyze false positives/negatives
        false_positives = sum(1 for d in historical_decisions if d.get('false_positive'))
        false_negatives = sum(1 for d in historical_decisions if d.get('false_negative'))
        
        # Adjust cost matrix
        if false_negatives > false_positives * 2:
            self.cost_matrix["false_negative"] *= 1.2
        elif false_positives > false_negatives * 2:
            self.cost_matrix["false_positive"] *= 1.2
    
    def explain_decision(self, recommendation: DecisionRecommendation) -> str:
        """Human-readable explanation"""
        lines = [
            f"Decision: {recommendation.action.value.upper()}",
            f"Confidence: {recommendation.confidence:.2%}",
            f"Risk Score: {recommendation.risk_score:.2%}",
            f"Estimated Cost of Error: ${recommendation.cost_of_error:.2f}",
            f"",
            f"Reasoning: {recommendation.reasoning}",
            f""
        ]
        
        if recommendation.action == DecisionAction.TRUST:
            lines.append("✓ Safe to proceed with prediction")
        elif recommendation.action == DecisionAction.DEFER_TO_HUMAN:
            lines.append("⚠ Human review required before proceeding")
        elif recommendation.action == DecisionAction.REQUEST_REVIEW:
            lines.append("⚠ Request expert review")
        elif recommendation.action == DecisionAction.FALLBACK:
            lines.append("⚠ Use fallback/baseline model")
        else:
            lines.append("✗ Reject prediction")
        
        return "\n".join(lines)
    
    def risk_aware_threshold(self, base_threshold: float, 
                            context: Dict) -> float:
        """Adjust decision threshold based on risk context"""
        threshold = base_threshold
        
        # Increase threshold (more conservative) for high-risk scenarios
        if context.get("critical_system"):
            threshold *= 1.3
        if context.get("regulatory_compliance"):
            threshold *= 1.2
        if context.get("high_cost_of_error"):
            threshold *= 1.5
        
        # Decrease threshold (more permissive) for low-risk scenarios
        if context.get("low_impact"):
            threshold *= 0.8
        
        return min(threshold, 1.0)
