"""Reads the bucket name and other settings from Terraform, so nothing is typed by hand."""
import json
import subprocess
from pathlib import Path

import boto3

ROOT = Path(__file__).parent.parent


def load_settings():
    result = subprocess.run(["terraform", f"-chdir={ROOT / 'infra'}", "output", "-json"],
                            capture_output=True, text=True)
    settings = {name: item["value"] for name, item in json.loads(result.stdout or "{}").items()}
    if "bucket" not in settings:
        raise SystemExit("No Terraform outputs found. Run 'terraform apply' in infra/ first.")
    boto3.setup_default_session(region_name=settings["region"])
    return settings
