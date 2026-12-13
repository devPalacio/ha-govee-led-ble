"""Layer patterns shared by independent preset menus; no menu IDs or activation policy."""

from dataclasses import replace

from .layered_presets import (
    LayeredAreaSpec,
    LayeredLayerSpec,
    LayeredMovementSpec,
    LayeredSelectionSpec,
    _brightness,
    _layer,
)
from .music import MUSIC_PALETTE

_STILL = LayeredMovementSpec(0, 0, False, False, 0)


def meteor_layers() -> tuple[tuple[LayeredLayerSpec, ...], ...]:
    colours = MUSIC_PALETTE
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
    meteor_reverse = replace(
        meteor,
        area=replace(meteor.area, start_tenths=9),
        brightness_blocks=tuple(replace(block, order=0) for block in meteor.brightness_blocks),
        overall_movement=replace(meteor.overall_movement, direction=2),
    )
    return (meteor,), (meteor_reverse,)


def shower_layers(lights: int) -> tuple[tuple[LayeredLayerSpec, ...], ...]:
    colours = MUSIC_PALETTE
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
    shower_reverse = tuple(
        replace(
            layer,
            area=replace(layer.area, start_tenths=position),
            brightness_blocks=tuple(replace(block, order=0) for block in layer.brightness_blocks),
            overall_movement=replace(layer.overall_movement, direction=2),
        )
        for layer, position in zip(shower, (9, 5, 2), strict=True)
    )
    return shower, shower_reverse


def bloom_layers(lights: int) -> tuple[tuple[LayeredLayerSpec, ...], ...]:
    colours = MUSIC_PALETTE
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
    bloom_reverse = tuple(
        replace(layer, selected_movement=replace(layer.selected_movement, direction=2)) for layer in bloom_sweep
    )
    return (*bloom_twinkles, *bloom_sweep), (*bloom_twinkles, *bloom_reverse), (*bloom_twinkles, *bloom_out)


def stack_layers() -> tuple[tuple[LayeredLayerSpec, ...], ...]:
    colours = MUSIC_PALETTE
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
    stack_reverse = tuple(
        replace(
            layer,
            selected_movement=replace(layer.selected_movement, direction=2 - layer.selected_movement.direction),
        )
        for layer in stack
    )
    return stack, stack_reverse
