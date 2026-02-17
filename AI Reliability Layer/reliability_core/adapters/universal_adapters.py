"""
Cross-Project Integration Adapters
Plug-and-play SDK for heterogeneous AI systems
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime
from ..signal_schema import Signal, SignalType, Severity


class BaseAdapter(ABC):
    """Base adapter interface"""
    
    def __init__(self, system_name: str, model_version: str):
        self.system_name = system_name
        self.model_version = model_version
    
    @abstractmethod
    def capture_input(self, input_data: Any) -> Signal:
        """Capture input data signal"""
        pass
    
    @abstractmethod
    def capture_prediction(self, prediction: Any, metadata: Optional[Dict] = None) -> Signal:
        """Capture prediction signal"""
        pass
    
    @abstractmethod
    def capture_uncertainty(self, uncertainty_data: Dict) -> Signal:
        """Capture uncertainty signal"""
        pass


class MLModelAdapter(BaseAdapter):
    """Adapter for traditional ML models (sklearn, xgboost, etc.)"""
    
    def capture_input(self, input_data: Any) -> Signal:
        import numpy as np
        
        # Convert to dict with statistics
        if isinstance(input_data, np.ndarray):
            data = {
                "shape": input_data.shape,
                "mean": float(np.mean(input_data)),
                "std": float(np.std(input_data)),
                "min": float(np.min(input_data)),
                "max": float(np.max(input_data))
            }
        elif isinstance(input_data, dict):
            data = input_data
        else:
            data = {"value": str(input_data)}
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.INPUT_DATA,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_prediction(self, prediction: Any, metadata: Optional[Dict] = None) -> Signal:
        data = {"prediction": prediction}
        if metadata:
            data.update(metadata)
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_uncertainty(self, uncertainty_data: Dict) -> Signal:
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.UNCERTAINTY,
            source_system=self.system_name,
            model_version=self.model_version,
            data=uncertainty_data
        )


class LLMAdapter(BaseAdapter):
    """Adapter for LLM systems"""
    
    def capture_input(self, input_data: Any) -> Signal:
        # Capture prompt statistics
        prompt = input_data.get('prompt', '') if isinstance(input_data, dict) else str(input_data)
        
        data = {
            "prompt_length": len(prompt),
            "token_count": len(prompt.split()),  # Rough estimate
            "prompt_hash": hash(prompt) % 10000
        }
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.INPUT_DATA,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_prediction(self, prediction: Any, metadata: Optional[Dict] = None) -> Signal:
        response = prediction.get('response', '') if isinstance(prediction, dict) else str(prediction)
        
        data = {
            "response_length": len(response),
            "token_count": len(response.split()),
            "finish_reason": prediction.get('finish_reason') if isinstance(prediction, dict) else None
        }
        
        if metadata:
            data.update(metadata)
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_uncertainty(self, uncertainty_data: Dict) -> Signal:
        # LLM-specific: token probabilities, perplexity
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.UNCERTAINTY,
            source_system=self.system_name,
            model_version=self.model_version,
            data=uncertainty_data
        )


class TimeSeriesAdapter(BaseAdapter):
    """Adapter for time-series forecasting systems"""
    
    def capture_input(self, input_data: Any) -> Signal:
        import numpy as np
        
        # Assume input is time series array
        if isinstance(input_data, (list, np.ndarray)):
            series = np.array(input_data)
            data = {
                "length": len(series),
                "mean": float(np.mean(series)),
                "std": float(np.std(series)),
                "trend": "increasing" if series[-1] > series[0] else "decreasing"
            }
        else:
            data = {"value": str(input_data)}
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.INPUT_DATA,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_prediction(self, prediction: Any, metadata: Optional[Dict] = None) -> Signal:
        data = {
            "forecast": prediction if isinstance(prediction, (int, float)) else list(prediction),
            "horizon": metadata.get('horizon') if metadata else None
        }
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_uncertainty(self, uncertainty_data: Dict) -> Signal:
        # Time-series specific: prediction intervals
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.UNCERTAINTY,
            source_system=self.system_name,
            model_version=self.model_version,
            data=uncertainty_data
        )


class StreamingAdapter(BaseAdapter):
    """Adapter for streaming/real-time systems"""
    
    def __init__(self, system_name: str, model_version: str, batch_size: int = 100):
        super().__init__(system_name, model_version)
        self.batch_size = batch_size
        self.buffer = []
    
    def capture_input(self, input_data: Any) -> Signal:
        # Streaming: capture batch statistics
        self.buffer.append(input_data)
        
        if len(self.buffer) >= self.batch_size:
            data = {
                "batch_size": len(self.buffer),
                "timestamp_range": [self.buffer[0], self.buffer[-1]]
            }
            self.buffer.clear()
        else:
            data = {"buffered": len(self.buffer)}
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.INPUT_DATA,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_prediction(self, prediction: Any, metadata: Optional[Dict] = None) -> Signal:
        data = {"prediction": prediction}
        if metadata:
            data.update(metadata)
        
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.PREDICTION,
            source_system=self.system_name,
            model_version=self.model_version,
            data=data
        )
    
    def capture_uncertainty(self, uncertainty_data: Dict) -> Signal:
        return Signal(
            timestamp=datetime.now(),
            signal_type=SignalType.UNCERTAINTY,
            source_system=self.system_name,
            model_version=self.model_version,
            data=uncertainty_data
        )


def create_adapter(system_type: str, system_name: str, model_version: str) -> BaseAdapter:
    """Factory function to create appropriate adapter"""
    adapters = {
        "ml": MLModelAdapter,
        "llm": LLMAdapter,
        "timeseries": TimeSeriesAdapter,
        "streaming": StreamingAdapter
    }
    
    adapter_class = adapters.get(system_type.lower())
    if not adapter_class:
        raise ValueError(f"Unknown system type: {system_type}")
    
    return adapter_class(system_name, model_version)
