"""Statistical baseline and simple state-machine detector."""
from collections import deque
from statistics import mean, pstdev, median
import math, time

class Detector:
    def __init__(self, cfg):
        self.cfg = cfg
        self.baseline = []
        self.base_mean = None
        self.base_std = None
        self.low = None
        self.high = None
        self.history = deque()
        self.filtered = deque(maxlen=max(1, cfg.median_samples))
        self.state = "CALIBRATING"
        self.event_since = None
        self.last_motion = 0.0
        self.last_feature = 0.0

    def add_baseline(self, value):
        if value is not None:
            self.baseline.append(value)

    def finish_baseline(self):
        if len(self.baseline) < 8:
            raise RuntimeError("عدد قراءات المعايرة قليل. تحقق من الاتصال وأعد المعايرة.")
        self.base_mean = mean(self.baseline)
        self.base_std = pstdev(self.baseline) or 0.5
        self.low = self.base_mean - 2 * self.base_std
        self.high = self.base_mean + 2 * self.base_std
        self.state = "CLEAR"

    def update(self, timestamp, value, fresh=True):
        if value is None:
            return {"state": self.state, "deviation": None, "rolling_std": None,
                    "disturbance": 0.0, "fresh": False}
        self.filtered.append(value)
        filt = median(self.filtered)
        # Do not feed repeated OS values as independent samples.
        if fresh:
            self.history.append((timestamp, filt))
        cutoff = timestamp - self.cfg.window_seconds
        while self.history and self.history[0][0] < cutoff:
            self.history.popleft()
        vals = [v for _, v in self.history]
        rolling_std = pstdev(vals) if len(vals) >= 3 else 0.0
        deviation = abs(filt - self.base_mean) if self.base_mean is not None else 0.0
        threshold = max(self.cfg.minimum_delta_db, self.cfg.threshold_sigma * self.base_std)
        # Combine short-window variation with displacement from empty-room baseline.
        score = max(rolling_std, deviation * 0.65)
        active = score >= threshold
        now = timestamp

        if self.state == "CLEAR":
            if active:
                if self.event_since is None:
                    self.event_since = now
                if now - self.event_since >= self.cfg.min_event_seconds:
                    self.state = "MOTION"
                    self.last_motion = now
            else:
                self.event_since = None
        elif self.state == "MOTION":
            if not active:
                self.state = "SETTLING"
                self.last_motion = now
        elif self.state == "SETTLING":
            if active:
                self.state = "MOTION"
                self.last_motion = now
            elif now - self.last_motion >= self.cfg.cooldown_seconds:
                self.state = "CLEAR"
                self.event_since = None

        self.last_feature = score
        return {"state": self.state, "deviation": deviation, "rolling_std": rolling_std,
                "disturbance": score, "threshold": threshold, "fresh": fresh,
                "filtered_rssi": filt}
