"""Cross-platform Wi-Fi signal collector. No monitor mode required."""
from __future__ import annotations
import platform, subprocess, re, time, shutil
from dataclasses import dataclass
from typing import Optional

@dataclass
class SignalReading:
    timestamp: float
    rssi_dbm: Optional[float]
    raw_value: Optional[float]
    unit: str
    source: str
    fresh: bool
    note: str = ""

class WiFiReader:
    def __init__(self, interface: str = ""):
        self.system = platform.system().lower()
        self.interface = interface
        self._last_value = None
        self._last_change = time.monotonic()
        self._last_read = None

    def _run(self, args, timeout=3):
        return subprocess.run(args, capture_output=True, text=True,
                              timeout=timeout, errors="replace")

    def read(self) -> SignalReading:
        now = time.time()
        try:
            if self.system == "linux":
                return self._linux(now)
            if self.system == "windows":
                return self._windows(now)
            raise RuntimeError(f"Unsupported OS: {self.system}")
        except Exception as exc:
            return SignalReading(now, None, None, "unknown", "error", False, str(exc))

    def _linux(self, now):
        if not shutil.which("iw"):
            raise RuntimeError("لم يتم العثور على iw. ثبّت حزمة iw أو استخدم nmcli.")
        iface = self.interface or self._default_interface()
        if not iface:
            raise RuntimeError("تعذر تحديد واجهة Wi-Fi. اضبط interface في config.py.")
        p = self._run(["iw", "dev", iface, "link"])
        output = p.stdout + p.stderr
        if p.returncode != 0 or "Not connected" in output:
            raise RuntimeError("واجهة Wi-Fi غير متصلة بنقطة وصول.")
        match = re.search(r"^\s*signal:\s*(-?\d+(?:\.\d+)?)\s*dBm", output, re.M | re.I)
        if not match:
            raise RuntimeError("لم يعثر iw على قيمة signal بالديسيبل.")
        value = float(match.group(1))
        fresh = self._fresh(value)
        return SignalReading(now, value, value, "dBm", f"iw:{iface}", fresh,
                             "" if fresh else "قيمة مكررة؛ قد يكون تحديث النظام أبطأ من الاستطلاع")

    def _default_interface(self):
        p = self._run(["iw", "dev"])
        m = re.search(r"^\s*Interface\s+(\S+)", p.stdout, re.M)
        return m.group(1) if m else ""

    def _windows(self, now):
        # netsh reports signal quality as percent. Mapping to dBm is only a rough estimate.
        p = self._run(["netsh", "wlan", "show", "interfaces"])
        output = p.stdout + p.stderr
        # Match common English/French/Arabic Windows labels.
        match = re.search(r"(?:Signal|Signal\s+du\s+signal|إشارة)\s*:\s*(\d+)\s*%", output, re.I)
        if not match:
            # Locale-independent fallback: find a percent value near a line containing "Signal".
            lines = output.splitlines()
            for i, line in enumerate(lines):
                if "signal" in line.lower() or "إشارة" in line:
                    m = re.search(r"(\d+)\s*%", line)
                    if m:
                        match = m
                        break
        if not match:
            raise RuntimeError("تعذر قراءة Signal من netsh. تأكد من اتصال Wi-Fi ولغة مخرجات Windows.")
        quality = float(match.group(1))
        # Heuristic only; not a calibrated measurement.
        estimated_dbm = -100.0 + 0.5 * quality
        fresh = self._fresh(quality)
        return SignalReading(now, estimated_dbm, quality, "%", "netsh-wlan (estimated dBm)", fresh,
                             "dBm تقديري مشتق من جودة الإشارة؛ ليس قياس RSSI حقيقياً")

    def _fresh(self, value):
        if self._last_value is None or value != self._last_value:
            self._last_value = value
            self._last_change = time.monotonic()
            return True
        # A repeated value is not treated as a new independent radio measurement.
        return False
