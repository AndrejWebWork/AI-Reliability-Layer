# AI Reliability Layer - Quick Reference

## 5-Minute Integration Guide

### Step 1: Install (30 seconds)
```bash
pip install -r requirements.txt
```

### Step 2: Initialize (1 line)
```python
from reliability_core import ReliabilityLayer
reliability = ReliabilityLayer()
```

### Step 3: Register System (3 lines)
```python
reliability.register_system(
    system_name="my_model",
    system_type="ml",  # or "llm", "timeseries", "streaming"
    model_version="v1.0"
)
```

### Step 4: Monitor Predictions (5 lines)
```python
result = reliability.monitor_prediction(
    system_name="my_model",
    input_data=features,
    prediction=model_output,
    uncertainty_data={'confidence': 0.85}
)
```

### Step 5: Act on Decisions (2 lines)
```python
if result['decision'].action == 'defer_to_human':
    escalate_to_human(result['decision'].reasoning)
```

**Total: 12 lines of code for world-class reliability**

---

## Common Patterns

### Pattern 1: ML Model with Drift Detection
```python
from reliability_core import ReliabilityLayer
import numpy as np

reliability = ReliabilityLayer()
reliability.register_system("fraud_model", "ml", "v2.0")

# In your prediction loop
features = np.array([...])
prediction = model.predict(features)
probabilities = model.predict_proba(features)

result = reliability.monitor_prediction(
    system_name="fraud_model",
    input_data=features,
    prediction=prediction,
    uncertainty_data={
        'probabilities': probabilities[0],
        'model_type': 'sklearn_proba'
    },
    metadata={'drift_score': drift_detector.score(features)}
)

# Check decision
if result['decision'].action != 'trust':
    print(f"⚠️ {result['decision'].reasoning}")
```

### Pattern 2: LLM with Uncertainty
```python
reliability.register_system("chatbot", "llm", "gpt-4")

response = llm.generate(prompt)
confidence = response.get('confidence', 0.8)

result = reliability.monitor_prediction(
    system_name="chatbot",
    input_data={'prompt': prompt},
    prediction={'response': response['text']},
    uncertainty_data={'confidence': confidence}
)
```

### Pattern 3: Time-Series Forecasting
```python
reliability.register_system("demand_forecast", "timeseries", "v1.5")

forecast = model.predict(historical_data)
prediction_interval = model.predict_interval(historical_data)

result = reliability.monitor_prediction(
    system_name="demand_forecast",
    input_data=historical_data,
    prediction=forecast,
    uncertainty_data={
        'prediction_interval': prediction_interval,
        'model_type': 'conformal'
    }
)
```

### Pattern 4: Automated Rollback
```python
def rollback_handler(version):
    """Called automatically on safety triggers"""
    model = load_model(version)
    deploy_model(model)
    notify_team(f"Rolled back to {version}")

reliability.register_system(
    system_name="credit_scoring",
    system_type="ml",
    model_version="v3.0",
    rollback_handler=rollback_handler
)

# System automatically rolls back on:
# - Severe drift (score > 0.8)
# - Sustained uncertainty (> 10 minutes)
# - Performance regression (> 15% drop)
```

### Pattern 5: Incident Analysis
```python
# After incident detected
correlations = reliability.detect_drift_anomaly_correlation(
    system_name="credit_scoring",
    lookback_hours=24
)

# Export forensic report
report = reliability.export_incident_report(
    system_name="credit_scoring",
    format="markdown"
)

# Save for compliance
with open("incident_report.md", "w") as f:
    f.write(report)
```

---

## Decision Actions Explained

| Action | Meaning | When to Use |
|--------|---------|-------------|
| **TRUST** | Prediction is reliable | Confidence > 0.9, Risk < 0.2 |
| **DEFER_TO_HUMAN** | Too risky, need human | Risk > 0.7 or Cost > $50 |
| **REQUEST_REVIEW** | Uncertain, get expert | Uncertainty > 0.5 |
| **FALLBACK** | Use baseline model | Confidence < 0.6 |
| **REJECT** | Don't use prediction | Critical failure detected |

---

## Uncertainty Methods

### Method 1: Probabilistic (sklearn, xgboost)
```python
uncertainty_data = {
    'probabilities': model.predict_proba(X)[0],
    'model_type': 'sklearn_proba'
}
```

### Method 2: Ensemble
```python
predictions = [m.predict(X) for m in ensemble]
uncertainty_data = {
    'predictions': predictions,
    'model_type': 'ensemble'
}
```

### Method 3: Neural Network
```python
logits = model(X)
uncertainty_data = {
    'logits': logits.numpy(),
    'model_type': 'neural_network'
}
```

### Method 4: Conformal Prediction
```python
from mapie.regression import MapieRegressor
mapie = MapieRegressor(model)
y_pred, y_interval = mapie.predict(X, alpha=0.1)

uncertainty_data = {
    'calibration_scores': mapie.conformity_scores_,
    'new_score': abs(y_true - y_pred),
    'model_type': 'conformal'
}
```

---

## Configuration

### Safety Thresholds
```python
reliability.safety_controller.safety_thresholds = {
    'drift_score_critical': 0.8,        # Trigger rollback
    'uncertainty_threshold': 0.3,       # High uncertainty
    'uncertainty_sustained_minutes': 10, # Duration
    'performance_regression_pct': 0.15, # 15% drop
    'anomaly_count_threshold': 5        # Count
}
```

### Alert Fatigue Prevention
```python
reliability.decision_intelligence.alert_fatigue_threshold = 10  # per hour
```

### Risk-Aware Thresholds
```python
context = {
    'critical_system': True,      # +30% threshold
    'regulatory_compliance': True, # +20% threshold
    'high_cost_of_error': True,   # +50% threshold
    'low_impact': False           # -20% threshold
}
```

---

## Monitoring & Observability

### System Health
```python
health = reliability.get_system_health("my_model")
print(f"Status: {health['health_status']}")
print(f"Avg Confidence: {health['avg_confidence']:.2%}")
print(f"Signals (1h): {health['signal_count_1h']}")
```

### Prometheus Metrics
```
# Exposed on port 8000
http://localhost:8000/metrics

# Key metrics:
- reliability_prediction_confidence
- reliability_drift_score
- reliability_uncertainty
- reliability_decision_action
- reliability_rollback_count
```

### Grafana Dashboards
```
http://localhost:3000

Dashboards:
- System Health Overview
- Drift & Anomaly Correlation
- Decision Intelligence
- Incident Timeline
```

---

## Troubleshooting

### Issue: "System not registered"
```python
# Solution: Register before monitoring
reliability.register_system("my_model", "ml", "v1.0")
```

### Issue: High memory usage
```python
# Solution: Reduce buffer size
reliability.ingestion.buffer_size = 500
reliability.ingestion.flush()  # Manual flush
```

### Issue: Too many alerts
```python
# Solution: Increase thresholds
reliability.decision_intelligence.alert_fatigue_threshold = 5
reliability.safety_controller.safety_thresholds['drift_score_critical'] = 0.9
```

### Issue: Slow correlation analysis
```python
# Solution: Reduce lookback window
correlations = reliability.detect_drift_anomaly_correlation(
    system_name="my_model",
    lookback_hours=6  # Instead of 24
)
```

---

## Best Practices

### ✅ DO
- Always provide uncertainty data
- Include drift scores in metadata
- Implement rollback handlers
- Monitor system health regularly
- Export incident reports for compliance

### ❌ DON'T
- Ignore decision recommendations
- Skip uncertainty quantification
- Disable safety triggers in production
- Ignore alert fatigue signals
- Deploy without rollback handlers

---

## Performance Tips

### High-Throughput Systems
```python
# Batch ingestion
signals = [adapter.capture_input(x) for x in batch]
reliability.ingestion.ingest_batch(signals)

# Increase buffer size
reliability.ingestion.buffer_size = 5000
```

### Low-Latency Requirements
```python
# Async monitoring (future enhancement)
# For now: monitor in background thread
import threading

def monitor_async(system_name, input_data, prediction):
    threading.Thread(
        target=reliability.monitor_prediction,
        args=(system_name, input_data, prediction)
    ).start()
```

### Large-Scale Deployments
```python
# Use DuckDB for analytics
import duckdb
conn = duckdb.connect('analytics.duckdb')

# Export signals to DuckDB
reliability.ingestion.flush()
# Then query with SQL for fast analytics
```

---

## Examples

See `examples/complete_demo.py` for comprehensive demonstrations:
- ML model monitoring with drift
- LLM uncertainty quantification
- Correlation detection
- Incident reconstruction

Run:
```bash
python examples/complete_demo.py
```

---

## Support

- **Documentation**: DOCUMENTATION.md
- **System Summary**: SYSTEM_SUMMARY.md
- **Tests**: tests/test_reliability_core.py
- **Issues**: GitHub Issues

---

**Quick Start → Production in 5 minutes**
