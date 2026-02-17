# AI Reliability Layer - Technical Documentation

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Core Concepts](#core-concepts)
3. [API Reference](#api-reference)
4. [Advanced Features](#advanced-features)
5. [Deployment Guide](#deployment-guide)
6. [Best Practices](#best-practices)

---

## System Architecture

### Design Principles

1. **Correlation-First Monitoring**
   - Traditional monitoring: Isolated alerts → Alert fatigue
   - Our approach: Correlated signals → Root-cause insights
   - Benefit: Predictive intervention before user impact

2. **Universal Adapter Pattern**
   - Single interface for all AI systems
   - Minimal integration code (3-5 lines)
   - Backward compatible with existing systems

3. **Decision Intelligence Over Automation**
   - System recommends, humans decide
   - Risk-aware thresholds
   - Cost-of-error modeling

4. **Forensic-Grade Auditing**
   - Immutable event logs
   - Complete incident timelines
   - Regulatory compliance ready

---

## Core Concepts

### Signal Types

**INPUT_DATA**: Input feature statistics
- Distribution metrics (mean, std, min, max)
- Drift detection baseline
- Data quality indicators

**PREDICTION**: Model outputs
- Prediction values
- Confidence scores
- Latency metrics

**UNCERTAINTY**: Confidence quantification
- Probabilistic confidence
- Ensemble disagreement
- Conformal prediction intervals

**PERFORMANCE**: System metrics
- Accuracy, precision, recall
- Latency, throughput
- Resource utilization

**ALERT**: System alerts
- Drift warnings
- Anomaly detections
- Safety triggers

**OPERATOR_ACTION**: Human interventions
- Manual overrides
- Rollback decisions
- Configuration changes

### Uncertainty Quantification Methods

1. **Probabilistic Confidence**
   ```python
   # From model probabilities
   confidence = max(probabilities)
   entropy = -sum(p * log(p) for p in probabilities)
   ```

2. **Ensemble Disagreement**
   ```python
   # Variance across ensemble members
   predictions = [model.predict(x) for model in ensemble]
   variance = np.var(predictions)
   confidence = 1.0 / (1.0 + variance)
   ```

3. **Conformal Prediction**
   ```python
   # Distribution-free prediction intervals
   from mapie.regression import MapieRegressor
   mapie = MapieRegressor(estimator=model)
   y_pred, y_interval = mapie.predict(X, alpha=0.1)
   ```

4. **Entropy-Based**
   ```python
   # For neural networks
   entropy = -sum(p * log(p) for p in softmax(logits))
   confidence = 1.0 - (entropy / max_entropy)
   ```

### Correlation Analysis

**Temporal Cross-Correlation**
- Detects lagged relationships between signals
- Example: Drift at T → Anomalies at T+5min

**Causal Graph Construction**
- Nodes: Signal types (drift, uncertainty, performance)
- Edges: Correlation strength and lag
- Analysis: Shortest path to root cause

**Root-Cause Ranking**
```python
# Rank potential root causes
causes = correlation_engine.rank_root_causes("performance_drop")
# Returns: [("data_drift", 0.85), ("model_staleness", 0.62), ...]
```

---

## API Reference

### ReliabilityLayer

Main orchestrator class.

```python
from reliability_core import ReliabilityLayer

reliability = ReliabilityLayer(db_path="reliability.db")
```

#### Methods

**register_system(system_name, system_type, model_version, rollback_handler=None)**

Register AI system for monitoring.

Parameters:
- `system_name` (str): Unique system identifier
- `system_type` (str): "ml", "llm", "timeseries", "streaming"
- `model_version` (str): Model version identifier
- `rollback_handler` (callable, optional): Rollback function

Example:
```python
def rollback(version):
    model.load_version(version)

reliability.register_system(
    system_name="fraud_detector",
    system_type="ml",
    model_version="v2.1",
    rollback_handler=rollback
)
```

**monitor_prediction(system_name, input_data, prediction, uncertainty_data=None, metadata=None)**

Monitor single prediction with full analysis.

Parameters:
- `system_name` (str): System identifier
- `input_data` (Any): Input features/data
- `prediction` (Any): Model prediction
- `uncertainty_data` (dict, optional): Uncertainty information
- `metadata` (dict, optional): Additional context

Returns:
- `dict`: Contains uncertainty estimate and decision recommendation

Example:
```python
result = reliability.monitor_prediction(
    system_name="fraud_detector",
    input_data=features,
    prediction=model_output,
    uncertainty_data={
        'probabilities': [0.2, 0.8],
        'model_type': 'sklearn_proba'
    },
    metadata={
        'drift_score': 0.15,
        'accuracy': 0.92
    }
)

if result['decision'].action == 'defer_to_human':
    escalate_to_human(result['decision'].reasoning)
```

**detect_drift_anomaly_correlation(system_name, lookback_hours=24)**

Detect correlations between drift and anomalies.

Returns:
- `list`: Correlation results with root causes

**get_system_health(system_name)**

Get comprehensive health report.

Returns:
- `dict`: Health metrics and status

**export_incident_report(system_name, format="markdown")**

Export incident report for auditing.

Parameters:
- `format` (str): "markdown" or "json"

Returns:
- `str`: Formatted incident report

---

## Advanced Features

### Meta-Monitoring

Monitor the reliability system itself:

```python
# Check correlation engine accuracy
patterns = correlation_engine.detect_correlation_patterns()

# Calibrate decision thresholds
decision_intelligence.calibrate_thresholds(historical_decisions)
```

### Drift-Aware Alert Thresholds

Dynamic thresholds based on drift:

```python
# Base threshold: 0.8
# With high drift: threshold increases to 0.96
threshold = decision_intelligence.risk_aware_threshold(
    base_threshold=0.8,
    context={
        'critical_system': True,
        'regulatory_compliance': True
    }
)
```

### Confidence-Calibrated Alerts

Adjust alert severity:

```python
if confidence > 0.9 and anomaly_detected:
    severity = "CRITICAL"
elif confidence > 0.7 and anomaly_detected:
    severity = "HIGH"
else:
    severity = "MEDIUM"
```

### Circuit Breakers

Prevent cascading failures:

```python
# Enable circuit breaker
safety_controller.enable_circuit_breaker("fraud_detector")

# All rollback attempts will be blocked
# Manual intervention required
```

---

## Deployment Guide

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run examples
python examples/complete_demo.py

# Database created at: reliability.db
```

### Docker Deployment

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f reliability-layer

# Stop
docker-compose down
```

### Production Deployment

1. **Database**: Use PostgreSQL for production
2. **Metrics**: Configure Prometheus retention
3. **Backup**: Regular database backups
4. **Monitoring**: Set up Grafana alerts
5. **Scaling**: Horizontal scaling with load balancer

---

## Best Practices

### 1. Uncertainty Quantification

Always provide uncertainty data:
```python
# Good
uncertainty_data = {
    'probabilities': model.predict_proba(X),
    'model_type': 'sklearn_proba'
}

# Better
uncertainty_data = {
    'probabilities': model.predict_proba(X),
    'ensemble_predictions': [m.predict(X) for m in ensemble],
    'model_type': 'ensemble'
}
```

### 2. Metadata Enrichment

Provide context for better decisions:
```python
metadata = {
    'drift_score': drift_detector.score(X),
    'accuracy': recent_accuracy,
    'critical_system': True,
    'user_facing': True,
    'cost_of_error': 1000.0
}
```

### 3. Rollback Handlers

Implement safe rollback:
```python
def safe_rollback(version):
    try:
        # Validate version exists
        if version not in available_versions:
            raise ValueError(f"Version {version} not found")
        
        # Load model
        model = load_model(version)
        
        # Validate model
        test_prediction = model.predict(test_data)
        
        # Deploy
        deploy_model(model)
        
    except Exception as e:
        log_error(f"Rollback failed: {e}")
        raise
```

### 4. Alert Fatigue Prevention

Configure alert thresholds:
```python
decision_intelligence.alert_fatigue_threshold = 10  # per hour

# Only critical alerts during high-alert periods
if recent_alert_count > threshold:
    only_alert_if_risk_score > 0.8
```

### 5. Incident Response

Establish clear procedures:
1. Incident detected → Create timeline
2. Analyze correlations → Identify root cause
3. Execute safety action → Rollback/degrade
4. Monitor recovery → Verify stability
5. Generate postmortem → Learn and improve

---

## Performance Optimization

### Signal Ingestion

```python
# Batch ingestion for high throughput
signals = [adapter.capture_input(x) for x in batch]
ingestion.ingest_batch(signals)

# Adjust buffer size
ingestion = SignalIngestion(buffer_size=5000)
```

### Database Optimization

```python
# Use DuckDB for analytics
import duckdb
conn = duckdb.connect('analytics.duckdb')

# Query with SQL
results = conn.execute("""
    SELECT source_system, AVG(confidence) 
    FROM signals 
    WHERE timestamp > NOW() - INTERVAL 1 HOUR
    GROUP BY source_system
""").fetchall()
```

### Correlation Analysis

```python
# Limit lookback window
correlations = detect_drift_anomaly_correlation(
    system_name="fraud_detector",
    lookback_hours=6  # Instead of 24
)
```

---

## Troubleshooting

### Issue: High Memory Usage

**Solution**: Reduce buffer size and flush more frequently
```python
ingestion = SignalIngestion(buffer_size=500)
ingestion.flush()  # Manual flush
```

### Issue: Slow Correlation Analysis

**Solution**: Reduce signal count or use sampling
```python
# Sample signals
signals = ingestion.query(limit=1000)
```

### Issue: Alert Fatigue

**Solution**: Increase thresholds and enable smart alerting
```python
decision_intelligence.alert_fatigue_threshold = 5
safety_controller.safety_thresholds['drift_score_critical'] = 0.9
```

---

## Contributing

See CONTRIBUTING.md for guidelines.

## License

MIT License - See LICENSE file.
