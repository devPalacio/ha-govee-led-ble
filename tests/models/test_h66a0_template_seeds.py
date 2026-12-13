"""Default bodies only: the template editor is not registered."""

from hashlib import sha256

import pytest

from custom_components.ha_govee_led_ble.effects.layers import preset_layer_content
from custom_components.ha_govee_led_ble.effects.scenes import layer_from_content
from custom_components.ha_govee_led_ble.models.h66a0.template_seeds import template_seeds
from custom_components.ha_govee_led_ble.protocol.writers.effect_bodies import layered_effect_body


@pytest.mark.parametrize(
    ("ic_count", "digest"),
    [
        (90, "c56f52d842d8f9323e71714de54857bafde7d00316d77a224e53aa4ab87ed7dd"),
        (81, "3f1d5d5c43fbbb14911d8d8308c622f862b7b24499251d183598e79884f0496b"),
        (3, "d4553be8872f11ed651a83851c5019196ed01001005c62b4e4fa4c1705564972"),
    ],
)
def test_untouched_template_bodies(ic_count: int, digest: str) -> None:
    seeds = template_seeds(ic_count)
    assert tuple(seed.preset_id for seed in seeds) == tuple(range(17, 26))
    assert all(seed.scene_code == 2002 for seed in seeds)
    bodies = [
        layered_effect_body([layer_from_content(preset_layer_content(layer)) for layer in seed.layers], None)
        for seed in seeds
    ]
    assert [len(body) for body in bodies] == [46, 46, 94, 94, 130, 130, 127, 79, 79]
    # Independent reference bytes after default updates, in menu order.
    assert sha256(b"".join(bodies)).hexdigest() == digest
