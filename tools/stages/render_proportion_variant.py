"""Lance le contrôle orthographique avec un préfixe de sortie paramétrable."""

from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path


def parse_arguments() -> argparse.Namespace:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--log", required=True)
    parser.add_argument("--report", required=True)
    return parser.parse_args(arguments)


options = parse_arguments()
project_root = Path(__file__).resolve().parents[2]
control_script = project_root / "tools" / "stages" / "001_proportion_control.py"

runpy.run_path(
    str(control_script),
    init_globals={
        "PROJECT_ROOT": project_root,
        "BRIDGE_COMMAND": {
            "output_prefix": options.prefix,
            "log_path": options.log,
            "report_path": options.report,
        },
    },
)
