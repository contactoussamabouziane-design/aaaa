"""Central configuration for WiFiSense."""
from dataclasses import dataclass

@dataclass
class Config:
    sample_interval: float = 0.2       # Poll interval; OS may refresh RSSI more slowly.
    baseline_seconds: float = 15.0
    window_seconds: float = 1.5
    median_samples: int = 3
    threshold_sigma: float = 3.0
    minimum_delta_db: float = 2.5
    min_event_seconds: float = 0.6
    cooldown_seconds: float = 2.0
    csv_path: str = "sessions.csv"
    interface: str = ""                # Linux interface; blank = auto-detect.
    label: str = ""                    # Optional session label: empty/person/moving.
