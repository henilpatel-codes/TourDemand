"""
TourDemand Analytics - Full Pipeline Runner
----------------------------------------------
Runs every stage of the project in the correct order:

    Step 1  Python processing & sentiment analysis   (analysis.py)
    Step 2  MapReduce word-frequency pipeline         (mapreduce/run_mapreduce.py)
    Step 3  R visualization                            (r_analysis/visualize.R)  [optional]
    Step 4  Build & open the HTML dashboard            (dashboard.py)

Step 3 is skipped automatically (with a clear message, not an error) if
Rscript is not installed - R is a nice-to-have for this project, not a
hard requirement. Every other step must succeed or the pipeline stops
and tells you exactly which command failed.

Usage:
    python run_project.py            # run everything, then open the dashboard
    python run_project.py --skip-r   # explicitly skip the R step
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def run(cmd, *, cwd=None, step_name: str):
    print(f"\n>>> {step_name}")
    print(f"    $ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, cwd=cwd or BASE_DIR)
    if result.returncode != 0:
        sys.exit(f"\nERROR: '{step_name}' failed (exit code {result.returncode}). Stopping.")


def main():
    parser = argparse.ArgumentParser(description="Run the full TourDemand pipeline.")
    parser.add_argument("--skip-r", action="store_true", help="Skip the R visualization step.")
    parser.add_argument(
        "--no-open", action="store_true",
        help="Don't automatically open the dashboard in a browser at the end.",
    )
    args = parser.parse_args()

    print("#" * 60)
    print("# TourDemand Analytics - Running Full Pipeline")
    print("#" * 60)

    # ---- Step 1: Python processing & sentiment analysis ----
    run(
        [sys.executable, "analysis.py", "--no-show"],
        step_name="Step 1/4: Python analysis (analysis.py)",
    )

    # ---- Step 2: MapReduce word-frequency pipeline ----
    run(
        [sys.executable, "run_mapreduce.py"],
        cwd=BASE_DIR / "mapreduce",
        step_name="Step 2/4: MapReduce pipeline (mapreduce/run_mapreduce.py)",
    )

    # ---- Step 3: R visualization (optional) ----
    rscript = shutil.which("Rscript")
    if args.skip_r:
        print("\n>>> Step 3/4: R visualization - skipped (--skip-r)")
    elif not rscript:
        print(
            "\n>>> Step 3/4: R visualization - skipped "
            "(Rscript not found on PATH; install R to enable this optional step)"
        )
    else:
        run(
            [rscript, "r_analysis/visualize.R"],
            step_name="Step 3/4: R visualization (r_analysis/visualize.R)",
        )

    # ---- Step 4: Build the dashboard ----
    dashboard_cmd = [sys.executable, "dashboard.py"]
    if args.no_open:
        dashboard_cmd.append("--no-open")
    run(dashboard_cmd, step_name="Step 4/4: Build dashboard (dashboard.py)")

    print("\n" + "#" * 60)
    print("# Pipeline complete! Open tourist_dashboard.html if it")
    print("# didn't open automatically.")
    print("#" * 60)


if __name__ == "__main__":
    main()
