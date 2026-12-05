"""WiFiSense command-line MVP."""
import csv, os, time, argparse
from datetime import datetime
from config import Config
from collector import WiFiReader
from detector import Detector

def bar(value, scale=8.0, width=20):
    n = max(0, min(width, int((value or 0) / scale * width)))
    return "[" + "#" * n + "." * (width - n) + "]"

def main():
    ap = argparse.ArgumentParser(description="WiFiSense: RSSI fluctuation presence experiment")
    ap.add_argument("--label", default="", help="CSV label, e.g. empty, person, moving")
    ap.add_argument("--interface", default="", help="Linux Wi-Fi interface, e.g. wlan0")
    ap.add_argument("--baseline", type=float, default=None, help="Calibration duration seconds")
    args = ap.parse_args()

    cfg = Config()
    if args.baseline: cfg.baseline_seconds = args.baseline
    if args.interface: cfg.interface = args.interface
    cfg.label = args.label

    reader = WiFiReader(cfg.interface)
    detector = Detector(cfg)
    print("WiFiSense MVP | اجعل الغرفة هادئة وفارغة أثناء المعايرة.")
    print(f"المعايرة لمدة {cfg.baseline_seconds:.0f} ثانية...")
    start = time.monotonic()
    samples = 0
    while time.monotonic() - start < cfg.baseline_seconds:
        r = reader.read()
        if r.rssi_dbm is not None:
            # Baseline describes the observed distribution; repeated OS values are valid
            # observations here, though they are excluded from the live rolling window.
            detector.add_baseline(r.rssi_dbm); samples += 1
        print(f"\rRSSI={r.rssi_dbm if r.rssi_dbm is not None else 'N/A'} | {r.note[:55]:55}", end="", flush=True)
        time.sleep(cfg.sample_interval)
    print()
    try:
        detector.finish_baseline()
    except RuntimeError as e:
        print("فشلت المعايرة:", e); return
    print(f"Baseline mean={detector.base_mean:.1f} dBm, std={detector.base_std:.2f} dB, "
          f"range=[{detector.low:.1f}, {detector.high:.1f}], samples={samples}")
    print("Ctrl+C للإيقاف. القراءة المتكررة لا تُحتسب عينة جديدة.")

    new_file = not os.path.exists(cfg.csv_path)
    with open(cfg.csv_path, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp_iso","epoch","rssi_dbm","raw_value","raw_unit","source",
                             "fresh","rolling_std","deviation","disturbance","state","label","note"])
        try:
            while True:
                tick = time.monotonic()
                r = reader.read()
                result = detector.update(r.timestamp, r.rssi_dbm, r.fresh)
                clock = datetime.fromtimestamp(r.timestamp).strftime("%H:%M:%S")
                dev = result["deviation"]
                score = result["disturbance"]
                print(f"\r{clock} | RSSI {r.rssi_dbm if r.rssi_dbm is not None else 'N/A':>6} dBm "
                      f"| Δ {dev if dev is not None else 0:5.2f} "
                      f"| σwin {result['rolling_std']:5.2f} "
                      f"| {result['state']:<10} {bar(score)} "
                      f"| {'NEW' if r.fresh else 'cached':6} {r.note[:28]:28}",
                      end="", flush=True)
                writer.writerow([datetime.fromtimestamp(r.timestamp).isoformat(), r.timestamp,
                    r.rssi_dbm, r.raw_value, r.unit, r.source, int(r.fresh),
                    result["rolling_std"], dev, score, result["state"], cfg.label, r.note])
                f.flush()
                elapsed = time.monotonic() - tick
                time.sleep(max(0, cfg.sample_interval - elapsed))
        except KeyboardInterrupt:
            print("\nتم إيقاف الرصد. البيانات محفوظة في", cfg.csv_path)

if __name__ == "__main__":
    main()
