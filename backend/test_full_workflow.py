"""
Full End-to-End Test — semua 4 workflow + PDF output.
Output ditulis ke terminal dan ke output/test_full.log secara bersamaan.
"""
import sys
import os
from datetime import datetime

os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"]       = "1"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

LOG_PATH = os.path.join(os.path.dirname(__file__), "output", "test_full.log")


class Tee:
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
        print(f"PT GSP AGENTIC AI — FULL WORKFLOW TEST")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Log    : {LOG_PATH}")
        print(f"{'='*60}\n")

        from workflows.workflow_full import run_full_workflow

        domain = "cyber security defense surveillance"
        mode   = "sedang"

        print(f"Domain : {domain}")
        print(f"Mode   : {mode.upper()}")
        print(f"Scope  : TEST MODE (3 expo, 3 exhibitor per expo, 1 deep dive)\n")

        result = run_full_workflow(
            domain=domain,
            mode=mode,
            test_mode=True,
        )

        print(f"\n{'='*60}")
        print("FINAL SUMMARY:")
        print(f"{'='*60}")
        print(result)
        print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__
    print(f"\nLog saved to: {LOG_PATH}")
