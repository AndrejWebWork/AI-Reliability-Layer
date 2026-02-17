"""
Confidence & Uncertainty Framework
Standardizes uncertainty across heterogeneous models
"""
import numpy as np
from scipy import stats
from typing import Optional, List, Dict, Any
from dataclasses import dataclass


@dataclass
class UncertaintyEstimate:
    confidence: float  # 0-1
    uncertainty_type: str
    prediction_interval: Optional[tuple] = None
    entropy: Optional[float] = None
    ensemble_variance: Optional[float] = None
    calibration_score: Optional[float] = None


class UncertaintyQuantifier:
    """Universal uncertainty quantification"""
    
    def __init__(self):
        self.calibration_history = []
    
    def probabilistic_confidence(self, probabilities: np.ndarray) -> UncertaintyEstimate:
        """Extract confidence from probabilistic predictions"""
        max_prob = np.max(probabilities)
        entropy = -np.sum(probabilities * np.log(probabilities + 1e-10))
        
        return UncertaintyEstimate(
            confidence=float(max_prob),
            uncertainty_type="probabilistic",
            entropy=float(entropy)
        )
    
    def ensemble_uncertainty(self, predictions: List[Any]) -> UncertaintyEstimate:
        """Uncertainty from ensemble disagreement"""
        predictions = np.array(predictions)
        
        if predictions.ndim == 1:
            # Regression or single-class
            mean_pred = np.mean(predictions)
            variance = np.var(predictions)
            std = np.std(predictions)
            
            # 95% confidence interval
            interval = (mean_pred - 1.96 * std, mean_pred + 1.96 * std)
            
            # Confidence inversely proportional to variance
            confidence = 1.0 / (1.0 + variance)
            
            return UncertaintyEstimate(
                confidence=float(confidence),
                uncertainty_type="ensemble",
                prediction_interval=interval,
                ensemble_variance=float(variance)
            )
        else:
            # Classification - measure agreement
            # Variance across ensemble members
            variance = np.mean(np.var(predictions, axis=0))
            confidence = 1.0 / (1.0 + variance)
            
            return UncertaintyEstimate(
                confidence=float(confidence),
                uncertainty_type="ensemble",
                ensemble_variance=float(variance)
            )
    
    def conformal_prediction(self, calibration_scores: np.ndarray, 
                            new_score: float, alpha: float = 0.1) -> UncertaintyEstimate:
        """Conformal prediction intervals (distribution-free)"""
        n = len(calibration_scores)
        quantile = np.ceil((n + 1) * (1 - alpha)) / n
        threshold = np.quantile(calibration_scores, quantile)
        
        # Confidence based on how far new_score is from threshold
        confidence = 1.0 - (new_score / (threshold + 1e-10))
        confidence = np.clip(confidence, 0, 1)
        
        return UncertaintyEstimate(
            confidence=float(confidence),
            uncertainty_type="conformal",
            calibration_score=float(new_score)
        )
    
    def entropy_based(self, logits: np.ndarray) -> UncertaintyEstimate:
        """Entropy-based uncertainty for neural networks"""
        probabilities = self._softmax(logits)
        entropy = -np.sum(probabilities * np.log(probabilities + 1e-10))
        max_entropy = np.log(len(probabilities))
        
        # Normalized entropy
        normalized_entropy = entropy / max_entropy
        confidence = 1.0 - normalized_entropy
        
        return UncertaintyEstimate(
            confidence=float(confidence),
            uncertainty_type="entropy",
            entropy=float(entropy)
        )
    
    def model_specific_adapter(self, model_output: Dict[str, Any], 
                               model_type: str) -> UncertaintyEstimate:
        """Adapter for model-specific uncertainty"""
        if model_type == "sklearn_proba":
            return self.probabilistic_confidence(np.array(model_output['probabilities']))
        
        elif model_type == "ensemble":
            return self.ensemble_uncertainty(model_output['predictions'])
        
        elif model_type == "neural_network":
            return self.entropy_based(np.array(model_output['logits']))
        
        elif model_type == "conformal":
            return self.conformal_prediction(
                np.array(model_output['calibration_scores']),
                model_output['new_score']
            )
        
        else:
            # Default: assume single confidence value
            conf = model_output.get('confidence', 0.5)
            return UncertaintyEstimate(
                confidence=float(conf),
                uncertainty_type="model_native"
            )
    
    def aggregate_reliability_score(self, uncertainty_estimates: List[UncertaintyEstimate]) -> float:
        """Aggregate multiple uncertainty estimates into single reliability score"""
        if not uncertainty_estimates:
            return 0.5
        
        confidences = [est.confidence for est in uncertainty_estimates]
        
        # Weighted geometric mean (conservative)
        product = np.prod(confidences)
        score = product ** (1.0 / len(confidences))
        
        return float(score)
    
    def decision_confidence_bands(self, confidence: float) -> str:
        """Map confidence to decision bands"""
        if confidence >= 0.95:
            return "VERY_HIGH"
        elif confidence >= 0.85:
            return "HIGH"
        elif confidence >= 0.70:
            return "MEDIUM"
        elif confidence >= 0.50:
            return "LOW"
        else:
            return "VERY_LOW"
    
    @staticmethod
    def _softmax(logits: np.ndarray) -> np.ndarray:
        exp_logits = np.exp(logits - np.max(logits))
        return exp_logits / np.sum(exp_logits)
