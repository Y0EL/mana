"""
Test end-to-end Workflow I — Expo & Vendor Intelligence.
Output ditulis ke terminal dan ke output/test_run.log secara bersamaan.
"""
import sys
import os
import io
from datetime import datetime

os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"]       = "1"

# Force stdout/stderr ke UTF-8 di Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

LOG_PATH = os.path.join(os.path.dirname(__file__), "output", "test_run.log")


class Tee:
    """Write ke stdout dan file sekaligus."""
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

    with open(LOG_PATH, "w", encoding="utf-8", errors="replace") as log_file:
        sys.stdout = Tee(sys.__stdout__, log_file)
        sys.stderr = Tee(sys.__stderr__, log_file)

        print(f"{'='*60}")
        print(f"PT GSP AGENTIC AI — WORKFLOW I TEST")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Log: {LOG_PATH}")
        print(f"{'='*60}\n")

        from workflows.workflow_expo_intel import run_expo_intel

        domain = "cyber security defense surveillance"
        print(f"Domain of interest: {domain}\n")

        result = run_expo_intel(domain)

        print(f"\n{'='*60}")
        print("FINAL OUTPUT:")
        print(f"{'='*60}")
        print(result)
        print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__
    print(f"\nLog saved to: {LOG_PATH}")
