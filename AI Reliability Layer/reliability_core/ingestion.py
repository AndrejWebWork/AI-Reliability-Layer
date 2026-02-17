"""
Signal Ingestion Pipeline - Low Overhead, Schema-Flexible
"""
import sqlite3
from datetime import datetime
from typing import List, Optional
from collections import deque
import json
from pathlib import Path
from .signal_schema import Signal


class SignalIngestion:
    """Buffered signal ingestion with SQLite persistence"""
    
    def __init__(self, db_path: str = "reliability.db", buffer_size: int = 1000):
        self.db_path = db_path
        self.buffer = deque(maxlen=buffer_size)
        self.buffer_size = buffer_size
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                signal_type TEXT NOT NULL,
                source_system TEXT NOT NULL,
                model_version TEXT,
                request_id TEXT,
                session_id TEXT,
                severity TEXT,
                data TEXT NOT NULL,
                tags TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON signals(timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_source ON signals(source_system)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_type ON signals(signal_type)")
        conn.commit()
        conn.close()
    
    def ingest(self, signal: Signal):
        """Ingest single signal with buffering"""
        self.buffer.append(signal)
        if len(self.buffer) >= self.buffer_size:
            self.flush()
    
    def ingest_batch(self, signals: List[Signal]):
        """Batch ingestion for high-throughput scenarios"""
        self.buffer.extend(signals)
        if len(self.buffer) >= self.buffer_size:
            self.flush()
    
    def flush(self):
        """Persist buffer to SQLite"""
        if not self.buffer:
            return
        
        conn = sqlite3.connect(self.db_path)
        records = []
        for sig in self.buffer:
            records.append((
                sig.timestamp.isoformat(),
                sig.signal_type.value,
                sig.source_system,
                sig.model_version,
                sig.request_id,
                sig.session_id,
                sig.severity.value if sig.severity else None,
                json.dumps(sig.data),
                json.dumps(sig.tags)
            ))
        
        conn.executemany("""
            INSERT INTO signals 
            (timestamp, signal_type, source_system, model_version, request_id, 
             session_id, severity, data, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)
        conn.commit()
        conn.close()
        self.buffer.clear()
    
    def query(self, source_system: Optional[str] = None, 
              start_time: Optional[datetime] = None,
              end_time: Optional[datetime] = None,
              signal_type: Optional[str] = None,
              limit: int = 1000) -> List[dict]:
        """Query signals with filters"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        query = "SELECT * FROM signals WHERE 1=1"
        params = []
        
        if source_system:
            query += " AND source_system = ?"
            params.append(source_system)
        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time.isoformat())
        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time.isoformat())
        if signal_type:
            query += " AND signal_type = ?"
            params.append(signal_type)
        
        query += f" ORDER BY timestamp DESC LIMIT {limit}"
        
        cursor = conn.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
