import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_config() -> dict:
    load_dotenv(PROJECT_ROOT / ".env")

    config_path = PROJECT_ROOT / "config.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Resolve relative paths to absolute
    config["gmail"]["credentials_file"] = str(
        PROJECT_ROOT / config["gmail"]["credentials_file"]
    )
    config["gmail"]["token_file"] = str(
        PROJECT_ROOT / config["gmail"]["token_file"]
    )
    config["content"]["output_dir"] = str(
        PROJECT_ROOT / config["content"]["output_dir"]
    )
    config["content"]["digest_dir"] = str(
        PROJECT_ROOT / config["content"]["digest_dir"]
    )

    # Validate required fields
    if not config["gmail"].get("send_to"):
        raise ValueError("gmail.send_to must be set in config.yaml")

    # Ensure API keys are available
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ValueError("ANTHROPIC_API_KEY not found in environment")

    return config
