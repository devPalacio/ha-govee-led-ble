"""Write models/<sku>/scenes.json for one SKU; see docs/models.md."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from custom_components.ha_govee_led_ble.models.catalogue import MODELS_DIR

from . import build_catalogue, fetch_raw, render

RAW_DIR = Path(__file__).parents[2] / ".build" / "scene_responses"


def run(sku: str, *, replay: bool, models_dir: Path = MODELS_DIR, raw_dir: Path = RAW_DIR) -> Path:
    if not re.fullmatch(r"[A-Z0-9]{4,8}", sku):
        raise SystemExit(f"{sku!r} is not a SKU")
    raw_path = raw_dir / f"{sku}.json"
    if replay:
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
    else:
        raw = fetch_raw(sku)
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rendered = render(build_catalogue(raw, sku))
    out = models_dir / sku.lower() / "scenes.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sku", required=True, type=str.upper, help="exactly one SKU, for example H6076")
    parser.add_argument(
        "--replay", action="store_true", help="rebuild from the saved response in .build/ without the network"
    )
    args = parser.parse_args()
    print(f"wrote {run(args.sku, replay=args.replay)}")


if __name__ == "__main__":
    main()
