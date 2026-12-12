from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import pytest

from custom_components.ha_govee_led_ble.models.catalogue import raw_catalogue, scenes
from custom_components.ha_govee_led_ble.protocol.writers.effect_bodies import Layer, Movement, layered_effect_body
from tools.scene_catalogue import build_catalogue, render
from tools.scene_catalogue.__main__ import run

SKU = "H0001"


def _layered_param() -> str:
    layer = Layer(
        0,
        0,
        (0, 0),
        0,
        ((0, 10, 0, 5, 0, 0),),
        0,
        3,
        0,
        ((255, 0, 0), (0, 0, 255)),
        (Movement(0, 0, 4), Movement(0, 0, 6)),
        0,
        b"",
    )
    return base64.b64encode(layered_effect_body([layer], None)).decode()


def _effect(param_id: int, **fields: Any) -> dict[str, Any]:
    return {"scenceParamId": param_id, "sceneCode": 100 + param_id, "scenceParam": _layered_param(), **fields}


def _raw() -> dict[str, Any]:
    speed = {
        "supSpeed": True,
        "config": json.dumps(
            [
                {
                    "page": 0,
                    "defaultIndex": 1,
                    "moveIn": [2, 4, 6],
                    "bright": [{"brightPage": 0, "brightValue": [1, 2, 3]}],
                }
            ]
        ),
    }
    return {
        "status": 200,
        "data": {
            "categories": [
                {
                    "categoryId": 7,
                    "categoryName": "Life",
                    "scenes": [
                        {
                            "sceneId": 1,
                            "sceneName": "Sunrise",
                            "lightEffects": [_effect(11, speedInfo=speed, cmdVersion=1)],
                        },
                        {
                            "sceneId": 2,
                            "sceneName": "Tide",
                            "lightEffects": [_effect(21, scenceName="Calm"), _effect(22)],
                        },
                        {
                            "sceneId": 3,
                            "sceneName": "Special",
                            "lightEffects": [
                                _effect(31, specialEffect=[{"supportSku": [SKU], "sceneCode": 999, "cmdVersion": 2}])
                            ],
                        },
                    ],
                }
            ]
        },
    }


def test_builds_the_catalogue_the_loader_reads(tmp_path: Path) -> None:
    catalogue = build_catalogue(_raw(), SKU)
    effects = catalogue["effects"]

    assert [(e["name"], e.get("variant")) for e in effects] == [
        ("Sunrise", None),
        ("Tide", "Calm"),
        ("Tide", "#1"),
        ("Special", None),
    ]
    assert effects[0]["speed"] == {
        "default_index": 1,
        "pages": [{"page": 0, "move_in": [2, 4, 6], "brightness": [{"block": 0, "values": [1, 2, 3]}]}],
    }
    assert effects[3]["code"] == 999 and effects[3]["command_version"] == 2

    out = tmp_path / SKU.lower() / "scenes.json"
    out.parent.mkdir()
    out.write_text(render(catalogue), encoding="utf-8")
    assert json.loads(out.read_text(encoding="utf-8")) == catalogue


def test_loader_accepts_the_written_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("custom_components.ha_govee_led_ble.models.catalogue.MODELS_DIR", tmp_path)
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / f"{SKU}.json").write_text(json.dumps(_raw()), encoding="utf-8")
    run(SKU, replay=True, models_dir=tmp_path, raw_dir=raw_dir)
    raw_catalogue.cache_clear()
    scenes.cache_clear()

    loaded = scenes(SKU.lower())
    assert loaded["sunrise"].speed_default == 1 and loaded["sunrise"].speed_options == 3
    raw_catalogue.cache_clear()
    scenes.cache_clear()


def test_replay_uses_the_saved_response(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / f"{SKU}.json").write_text(json.dumps(_raw()), encoding="utf-8")
    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", lambda _sku: pytest.fail("network"))

    out = run(SKU, replay=True, models_dir=tmp_path, raw_dir=raw_dir)

    assert out == tmp_path / "h0001" / "scenes.json"
    assert json.loads(out.read_text(encoding="utf-8"))["sku"] == SKU


def test_fetch_saves_the_response_beside_the_output(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", lambda _sku: _raw())

    run(SKU, replay=False, models_dir=tmp_path, raw_dir=tmp_path / "raw")

    assert json.loads((tmp_path / "raw" / f"{SKU}.json").read_text(encoding="utf-8")) == _raw()


def test_refuses_what_it_cannot_represent() -> None:
    refused = {"status": 400, "message": "no"}
    with pytest.raises(ValueError, match="download refused"):
        build_catalogue(refused, SKU)

    raw = _raw()
    raw["data"]["categories"][0]["scenes"][0]["lightEffects"][0]["speedInfo"]["config"] = json.dumps(
        [{"page": 5, "defaultIndex": 0, "moveIn": [1]}]
    )
    with pytest.raises(ValueError, match="outside 1 layers"):
        build_catalogue(raw, SKU)

    raw = _raw()
    raw["data"]["categories"][0]["scenes"][1]["lightEffects"][1]["scenceParamId"] = 21
    with pytest.raises(ValueError, match="duplicate"):
        build_catalogue(raw, SKU)


def _written(tmp_path: Path, raw: dict[str, Any]) -> tuple[Path, Path]:
    models, raw_dir = tmp_path / "models", tmp_path / "raw"
    (models / SKU.lower()).mkdir(parents=True)
    out = models / SKU.lower() / "scenes.json"
    out.write_text(render(build_catalogue(raw, SKU)), encoding="utf-8")
    return out, raw_dir


def test_refresh_keeps_overrides_only_while_the_entry_is_unchanged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    out, raw_dir = _written(tmp_path, _raw())
    held = json.loads(out.read_text(encoding="utf-8"))
    held["effects"][0]["shared_identity"] = "native:sunrise"
    held["effects"][1]["music_code"] = 0
    held["effects"][2]["shared_identity"] = "native:tide"
    out.write_text(render(held), encoding="utf-8")
    changed = _raw()
    changed["data"]["categories"][0]["scenes"][1]["lightEffects"][1]["sceneCode"] = 7
    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", lambda _sku: changed)

    run(SKU, replay=False, models_dir=tmp_path / "models", raw_dir=raw_dir)

    effects = json.loads(out.read_text(encoding="utf-8"))["effects"]
    assert effects[0]["shared_identity"] == "native:sunrise" and effects[1]["music_code"] == 0
    assert "shared_identity" not in effects[2] and effects[2]["code"] == 7


def test_refresh_refuses_removals_unless_allowed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    out, raw_dir = _written(tmp_path, _raw())
    before = out.read_text(encoding="utf-8")
    smaller = _raw()
    del smaller["data"]["categories"][0]["scenes"][2]
    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", lambda _sku: smaller)

    with pytest.raises(SystemExit, match="drops 1 scenes"):
        run(SKU, replay=False, models_dir=tmp_path / "models", raw_dir=raw_dir)
    assert out.read_text(encoding="utf-8") == before and not raw_dir.exists()

    run(SKU, replay=False, allow_removals=True, models_dir=tmp_path / "models", raw_dir=raw_dir)
    assert len(json.loads(out.read_text(encoding="utf-8"))["effects"]) == 3


@pytest.mark.parametrize(
    "response",
    [{"status": 500}, {"status": 200, "data": {"categories": []}}, {"status": 200, "data": {"categories": [{}]}}, []],
)
def test_invalid_response_writes_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, response: Any) -> None:
    out, raw_dir = _written(tmp_path, _raw())
    before = out.read_text(encoding="utf-8")
    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", lambda _sku: response)

    with pytest.raises(SystemExit, match="nothing written"):
        run(SKU, replay=False, models_dir=tmp_path / "models", raw_dir=raw_dir)
    assert out.read_text(encoding="utf-8") == before and not raw_dir.exists()


def test_unreachable_download_writes_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def offline(_sku: str) -> dict[str, Any]:
        raise OSError("offline")

    monkeypatch.setattr("tools.scene_catalogue.__main__.fetch_raw", offline)
    with pytest.raises(SystemExit, match="nothing written"):
        run(SKU, replay=False, models_dir=tmp_path / "models", raw_dir=tmp_path / "raw")
    assert not (tmp_path / "models").exists()
