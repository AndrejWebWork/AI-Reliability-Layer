"""
Complete Example: AI Reliability Layer in Action
Demonstrates all features across multiple AI systems
"""
import numpy as np
from datetime import datetime, timedelta
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from reliability_core.reliability_layer import ReliabilityLayer


def simulate_ml_model_monitoring():
    """Example: Traditional ML model with drift detection"""
    print("=" * 60)
    print("EXAMPLE 1: ML Model Monitoring with Drift Detection")
    print("=" * 60)
    
    reliability = ReliabilityLayer(db_path="example_reliability.db")
    
    def rollback_handler(version):
        print(f"  → Rolling back to version {version}")
    
    reliability.register_system(
        system_name="fraud_detector",
        system_type="ml",
        model_version="v2.1",
        rollback_handler=rollback_handler
    )
    
    print("\n[DATA] Simulating 10 predictions with gradual drift...")
    
    for i in range(10):
        input_data = np.random.randn(20) + (i * 0.1)
        prediction = 1 if np.mean(input_data) > 0.5 else 0
        confidence = max(0.5, 0.95 - (i * 0.05))
        
        result = reliability.monitor_prediction(
            system_name="fraud_detector",
            input_data=input_data,
            prediction=prediction,
            uncertainty_data={
                'probabilities': [1 - confidence, confidence],
                'model_type': 'sklearn_proba'
            },
            metadata={
                'drift_score': i * 0.1,
                'accuracy': 0.92,
                'model_type': 'sklearn_proba'
            }
        )
        
        if result['decision']:
            print(f"  Prediction {i+1}: {prediction} | "
                  f"Confidence: {confidence:.2f} | "
                  f"Action: {result['decision'].action.value}")
    
    print("\n[HEALTH] System Health Report:")
    health = reliability.get_system_health("fraud_detector")
    for key, value in health.items():
        print(f"  {key}: {value}")
    
    reliability.shutdown()
    print("\n[OK] Example 1 complete\n")


def simulate_llm_monitoring():
    """Example: LLM system with uncertainty quantification"""
    print("=" * 60)
    print("EXAMPLE 2: LLM Monitoring with Uncertainty")
    print("=" * 60)
    
    reliability = ReliabilityLayer(db_path="example_reliability.db")
    
    reliability.register_system(
        system_name="chatbot_llm",
        system_type="llm",
        model_version="gpt-3.5-turbo"
    )
    
    prompts = [
        "What is machine learning?",
        "Explain quantum computing in simple terms",
        "How do I build a rocket?",
    ]
    
    print("\n[LLM] Simulating LLM interactions...")
    
    for i, prompt in enumerate(prompts):
        response = f"Response to: {prompt[:30]}..."
        confidence = 0.9 if i < 2 else 0.6
        
        result = reliability.monitor_prediction(
            system_name="chatbot_llm",
            input_data={'prompt': prompt},
            prediction={'response': response},
            uncertainty_data={
                'confidence': confidence,
                'model_type': 'default'
            },
            metadata={
                'model_type': 'default',
                'accuracy': 0.88
            }
        )
        
        if result['decision']:
            print(f"  Query {i+1}: {result['decision'].action.value} | "
                  f"Risk: {result['decision'].risk_score:.2f}")
            if result['decision'].action.value != 'trust':
                print(f"    → {result['decision'].reasoning}")
    
    reliability.shutdown()
    print("\n[OK] Example 2 complete\n")


def main():
    """Run all examples"""
    print("\n" + "=" * 60)
    print("AI RELIABILITY LAYER - COMPREHENSIVE DEMONSTRATION")
    print("100% Free, Open-Source, Production-Ready")
    print("=" * 60 + "\n")
    
    simulate_ml_model_monitoring()
    simulate_llm_monitoring()
    
    print("=" * 60)
    print("[SUCCESS] ALL EXAMPLES COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
