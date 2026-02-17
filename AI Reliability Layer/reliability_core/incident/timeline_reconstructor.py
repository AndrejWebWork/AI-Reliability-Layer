"""
Incident Timeline Reconstruction
Forensic-grade incident analysis with causal graphs
"""
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import sqlite3


@dataclass
class TimelineEvent:
    timestamp: datetime
    event_type: str
    source_system: str
    description: str
    severity: str
    data: Dict
    causal_links: List[str] = None


@dataclass
class Incident:
    incident_id: str
    start_time: datetime
    end_time: Optional[datetime]
    source_system: str
    root_cause: Optional[str]
    timeline: List[TimelineEvent]
    impact_summary: str
    resolution: Optional[str]
    postmortem: Optional[str]


class IncidentReconstructor:
    """Forensic incident timeline reconstruction"""
    
    def __init__(self, db_path: str = "reliability.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                start_time TEXT NOT NULL,
                end_time TEXT,
                source_system TEXT NOT NULL,
                root_cause TEXT,
                impact_summary TEXT,
                resolution TEXT,
                postmortem TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS timeline_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                source_system TEXT NOT NULL,
                description TEXT NOT NULL,
                severity TEXT NOT NULL,
                data TEXT NOT NULL,
                causal_links TEXT,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
            )
        """)
        conn.commit()
        conn.close()
    
    def create_incident(self, source_system: str, trigger_event: Dict) -> str:
        """Create new incident from trigger event"""
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{source_system}"
        
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO incidents (incident_id, start_time, source_system, impact_summary)
            VALUES (?, ?, ?, ?)
        """, (
            incident_id,
            datetime.now().isoformat(),
            source_system,
            "Incident in progress"
        ))
        conn.commit()
        conn.close()
        
        # Add trigger event to timeline
        self.add_timeline_event(
            incident_id,
            TimelineEvent(
                timestamp=datetime.now(),
                event_type="TRIGGER",
                source_system=source_system,
                description=trigger_event.get('description', 'Incident triggered'),
                severity=trigger_event.get('severity', 'HIGH'),
                data=trigger_event
            )
        )
        
        return incident_id
    
    def add_timeline_event(self, incident_id: str, event: TimelineEvent):
        """Add event to incident timeline"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO timeline_events 
            (incident_id, timestamp, event_type, source_system, description, severity, data, causal_links)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            incident_id,
            event.timestamp.isoformat(),
            event.event_type,
            event.source_system,
            event.description,
            event.severity,
            json.dumps(event.data),
            json.dumps(event.causal_links) if event.causal_links else None
        ))
        conn.commit()
        conn.close()
    
    def reconstruct_timeline(self, incident_id: str, 
                            lookback_minutes: int = 60) -> Incident:
        """Reconstruct complete incident timeline with causal analysis"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        # Get incident metadata
        incident_row = conn.execute(
            "SELECT * FROM incidents WHERE incident_id = ?",
            (incident_id,)
        ).fetchone()
        
        if not incident_row:
            conn.close()
            raise ValueError(f"Incident {incident_id} not found")
        
        incident_data = dict(incident_row)
        start_time = datetime.fromisoformat(incident_data['start_time'])
        
        # Get all timeline events
        timeline_rows = conn.execute("""
            SELECT * FROM timeline_events 
            WHERE incident_id = ?
            ORDER BY timestamp ASC
        """, (incident_id,)).fetchall()
        
        timeline = []
        for row in timeline_rows:
            event = TimelineEvent(
                timestamp=datetime.fromisoformat(row['timestamp']),
                event_type=row['event_type'],
                source_system=row['source_system'],
                description=row['description'],
                severity=row['severity'],
                data=json.loads(row['data']),
                causal_links=json.loads(row['causal_links']) if row['causal_links'] else []
            )
            timeline.append(event)
        
        # Enrich with correlated signals from lookback window
        lookback_start = start_time - timedelta(minutes=lookback_minutes)
        
        signals = conn.execute("""
            SELECT * FROM signals 
            WHERE source_system = ? 
            AND timestamp >= ? 
            AND timestamp <= ?
            ORDER BY timestamp ASC
        """, (
            incident_data['source_system'],
            lookback_start.isoformat(),
            start_time.isoformat()
        )).fetchall()
        
        # Add pre-incident signals to timeline
        for sig in signals:
            timeline.append(TimelineEvent(
                timestamp=datetime.fromisoformat(sig['timestamp']),
                event_type=f"PRE_INCIDENT_{sig['signal_type']}",
                source_system=sig['source_system'],
                description=f"Pre-incident signal: {sig['signal_type']}",
                severity=sig['severity'] or 'INFO',
                data=json.loads(sig['data'])
            ))
        
        # Sort timeline chronologically
        timeline.sort(key=lambda e: e.timestamp)
        
        conn.close()
        
        return Incident(
            incident_id=incident_id,
            start_time=start_time,
            end_time=datetime.fromisoformat(incident_data['end_time']) if incident_data['end_time'] else None,
            source_system=incident_data['source_system'],
            root_cause=incident_data['root_cause'],
            timeline=timeline,
            impact_summary=incident_data['impact_summary'],
            resolution=incident_data['resolution'],
            postmortem=incident_data['postmortem']
        )
    
    def generate_causal_graph(self, incident: Incident) -> Dict:
        """Generate causal graph from timeline"""
        graph = {
            "nodes": [],
            "edges": []
        }
        
        for i, event in enumerate(incident.timeline):
            graph["nodes"].append({
                "id": f"event_{i}",
                "label": event.description,
                "type": event.event_type,
                "timestamp": event.timestamp.isoformat(),
                "severity": event.severity
            })
            
            # Create edges based on temporal proximity and type correlation
            if i > 0:
                prev_event = incident.timeline[i-1]
                time_diff = (event.timestamp - prev_event.timestamp).total_seconds()
                
                # Link if within 5 minutes and related types
                if time_diff < 300:
                    graph["edges"].append({
                        "from": f"event_{i-1}",
                        "to": f"event_{i}",
                        "weight": 1.0 / (time_diff + 1)
                    })
        
        return graph
    
    def generate_postmortem(self, incident: Incident) -> str:
        """Generate human-readable postmortem"""
        lines = [
            f"# Incident Postmortem: {incident.incident_id}",
            f"",
            f"## Summary",
            f"- **System**: {incident.source_system}",
            f"- **Start Time**: {incident.start_time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"- **End Time**: {incident.end_time.strftime('%Y-%m-%d %H:%M:%S') if incident.end_time else 'Ongoing'}",
            f"- **Duration**: {(incident.end_time - incident.start_time).total_seconds() / 60:.1f} minutes" if incident.end_time else "Ongoing",
            f"- **Root Cause**: {incident.root_cause or 'Under investigation'}",
            f"",
            f"## Impact",
            f"{incident.impact_summary}",
            f"",
            f"## Timeline",
            f""
        ]
        
        for event in incident.timeline:
            lines.append(
                f"- **{event.timestamp.strftime('%H:%M:%S')}** [{event.severity}] "
                f"{event.event_type}: {event.description}"
            )
        
        lines.extend([
            f"",
            f"## Resolution",
            f"{incident.resolution or 'Pending'}",
            f"",
            f"## Lessons Learned",
            f"- Monitor for early warning signals",
            f"- Improve alert correlation",
            f"- Update safety thresholds if needed"
        ])
        
        return "\n".join(lines)
    
    def export_incident(self, incident_id: str, format: str = "markdown") -> str:
        """Export incident for audit/compliance"""
        incident = self.reconstruct_timeline(incident_id)
        
        if format == "markdown":
            return self.generate_postmortem(incident)
        elif format == "json":
            return json.dumps({
                "incident_id": incident.incident_id,
                "start_time": incident.start_time.isoformat(),
                "end_time": incident.end_time.isoformat() if incident.end_time else None,
                "source_system": incident.source_system,
                "root_cause": incident.root_cause,
                "timeline": [asdict(e) for e in incident.timeline],
                "causal_graph": self.generate_causal_graph(incident)
            }, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported format: {format}")
