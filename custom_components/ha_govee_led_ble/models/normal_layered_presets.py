"""Normal RGBIC template variants using the layered authoring language."""

from dataclasses import replace

from .layered_presets import (
    LayeredAreaSpec,
    LayeredMovementSpec,
    LayeredPreset,
    LayeredSelectionSpec,
    _brightness,
    _layer,
)
from .music import BLUE, MUSIC_PALETTE

_STILL = LayeredMovementSpec(0, 0, False, False, 0)
_SCENE = 2002


def rgbic_normal_layered_presets(lights: int) -> tuple[LayeredPreset, ...]:
    if lights < 1:
        raise ValueError("normal layered presets need at least one light")
    colours = MUSIC_PALETTE
    brilliant = (
        _layer(
            palette=(BLUE,),
            selection=(0, 0, 1),
            brightness_blocks=_brightness(0, 0, 0, 1, 25, 25),
            colour_speed=250,
            colour_retention=0,
            distribution=(False, 2),
        ),
        _layer(
            palette=colours[::2],
            selection=(2, 10, 5),
            brightness_blocks=_brightness(0, 200, 0, 1, 255, 25),
            colour_speed=250,
            colour_retention=10,
            distribution=(False, 2),
            priority=1,
        ),
        _layer(
            palette=colours[1::2],
            selection=(2, 30, 10),
            brightness_blocks=_brightness(0, 200, 0, 1, 255, 25),
            colour_speed=250,
            colour_retention=10,
            distribution=(False, 1),
            priority=2,
        ),
    )
    star_max = max(1, min(25, lights * 2 // 5))
    sky = tuple(
        _layer(
            palette=palette,
            selection=(2, star_max, 1),
            brightness_blocks=_brightness(retention, 200, retention, 1, 255, low),
            colour_speed=200,
            colour_retention=50,
            distribution=(False, 2),
            selected_movement=_STILL,
            priority=priority,
        )
        for palette, retention, low, priority in ((colours[::2], 50, 0, 1), (colours[1::2], 20, 50, 0))
    )
    meteor = _layer(
        palette=colours,
        selection=(1, 0, 10),
        brightness_blocks=_brightness(0, 0, 0, 2, 255, 10),
        colour_speed=0,
        colour_retention=0,
        distribution=(False, 2),
        area=(0, 2),
        brightness_gradient=True,
        selected_movement=LayeredMovementSpec(0, 0, False, False, 250),
        overall_movement=LayeredMovementSpec(0, 1, True, False, 253),
    )
    shower = tuple(
        _layer(
            palette=colours[index::3],
            selection=(1, (lights // 5) >> 8, (lights // 5) & 0xFF),
            brightness_blocks=_brightness(0, 0, 0, 2, 255, 10),
            colour_speed=250,
            colour_retention=100,
            area=(offset, 2),
            brightness_gradient=True,
            selected_movement=LayeredMovementSpec(0, 0, False, False, 250),
            overall_movement=LayeredMovementSpec(0, 1, True, False, 253),
        )
        for index, offset in enumerate((0, 4, 7))
    )
    shine = (
        _layer(
            palette=colours,
            selection=(2, 20, 10),
            brightness_blocks=_brightness(0, 240, 0, 0, 255, 0),
            colour_speed=240,
            colour_retention=0,
            distribution=(False, 1),
            brightness_gradient=True,
            selected_movement=LayeredMovementSpec(0, 0, False, False, 240),
            overall_movement=LayeredMovementSpec(0, 1, True, False, 240),
            priority=1,
        ),
        _layer(
            palette=(BLUE,),
            selection=(1, 0, 0),
            brightness_blocks=_brightness(0, 0, 0, 0, 20, 20),
            colour_speed=0,
            colour_retention=50,
        ),
    )
    bloom_twinkles = tuple(
        _layer(
            palette=colours[index::2],
            selection=(2, 15, 5),
            brightness_blocks=_brightness(50, 255, 50, 2, 255, 0),
            colour_speed=255,
            colour_retention=2,
            distribution=(False, 2),
            overall_movement=LayeredMovementSpec(2, 1, True, False, 250),
        )
        for index in (0, 1)
    )
    bloom_sweep = tuple(
        _layer(
            palette=palette,
            selection=(1, width >> 8, width & 0xFF),
            brightness_blocks=_brightness(50, 255, 50, 0, 255, 0),
            colour_speed=100,
            colour_retention=0,
            distribution=(False, 2),
            selected_movement=LayeredMovementSpec(direction, 0, True, True, 255),
            overall_movement=_STILL,
            priority=priority,
        )
        for palette, width, direction, priority in ((colours, lights, 0, 1), (((0, 0, 0),), 1, 0, 0))
    )
    bloom_out = tuple(
        replace(
            layer,
            palette=colours[index::2],
            area=LayeredAreaSpec(index * 5, 5),
            selection=LayeredSelectionSpec(1, (lights // 2) >> 8, (lights // 2) & 0xFF),
            selected_movement=replace(layer.selected_movement, direction=index * 2),
            priority=0,
        )
        for index, layer in enumerate(bloom_sweep)
    )
    stack = tuple(
        _layer(
            palette=palette,
            selection=(select, 0, 1),
            brightness_blocks=_brightness(0, 0, 0, 0, 140, 140),
            colour_speed=200,
            colour_retention=50,
            selected_movement=LayeredMovementSpec(direction, 0, True, True, speed),
            priority=priority,
        )
        for palette, select, direction, speed, priority in (
            (colours, 0, 2, 206, 1),
            (colours, 1, 0, 255, 0),
        )
    )
    meteor_reverse = replace(
        meteor,
        area=replace(meteor.area, start_tenths=9),
        brightness_blocks=tuple(replace(block, order=0) for block in meteor.brightness_blocks),
        overall_movement=replace(meteor.overall_movement, direction=2),
    )
    shower_reverse = tuple(
        replace(
            layer,
            area=replace(layer.area, start_tenths=position),
            brightness_blocks=tuple(replace(block, order=0) for block in layer.brightness_blocks),
            overall_movement=replace(layer.overall_movement, direction=2),
        )
        for layer, position in zip(shower, (9, 5, 2), strict=True)
    )
    bloom_reverse = tuple(
        replace(layer, selected_movement=replace(layer.selected_movement, direction=2)) for layer in bloom_sweep
    )
    stack_reverse = tuple(
        replace(
            layer,
            selected_movement=replace(layer.selected_movement, direction=2 - layer.selected_movement.direction),
        )
        for layer in stack
    )
    variants = (
        (20, "Brilliant / Colorful 1", tuple(replace(layer, colour_retention=50) for layer in brilliant)),
        (21, "Brilliant / Colorful 2", brilliant),
        (22, "Colorful Sky", sky),
        (23, "Meteor 1", (meteor,)),
        (24, "Meteor 2", (meteor_reverse,)),
        (25, "Meteor Shower 1", shower),
        (26, "Meteor Shower 2", shower_reverse),
        (27, "Shine", shine),
        (28, "Bloom 1", (*bloom_twinkles, *bloom_sweep)),
        (29, "Bloom 2", (*bloom_twinkles, *bloom_reverse)),
        (30, "Bloom 3", (*bloom_twinkles, *bloom_out)),
        (31, "Stack 1", stack),
        (32, "Stack 2", stack_reverse),
    )
    return tuple(LayeredPreset(identifier, name, "advanced", layers, _SCENE) for identifier, name, layers in variants)
