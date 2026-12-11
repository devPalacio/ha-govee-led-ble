"""Layer content shared by authored presets and decoded scenes."""

from typing import Any

from ..models.layered_presets import LayeredLayerSpec


def preset_layer_content(layer: LayeredLayerSpec) -> dict[str, Any]:
    return _content(
        {"start_tenths": layer.area.start_tenths, "width_tenths": layer.area.width_tenths},
        {"type": layer.selection.type, "param_1": layer.selection.param_1, "param_2": layer.selection.param_2},
        layer.brightness_algorithm,
        layer.brightness_gradient,
        layer.unknown_type_high,
        layer.unknown_type_low,
        [
            {
                "scope_high": block.scope_high,
                "scope_low": block.scope_low,
                "order": block.order,
                "change_speed": block.change_speed,
                "brightest_retention": block.brightest_retention,
                "darkest_retention": block.darkest_retention,
            }
            for block in layer.brightness_blocks
        ],
        {
            "method": layer.distribution.method,
            "backwards": layer.distribution.backwards,
            "unknown_extensions": layer.distribution.unknown_extensions,
        },
        layer.colour_speed,
        layer.colour_retention,
        [list(colour) for colour in layer.palette],
        _preset_movement(layer.selected_movement),
        _preset_movement(layer.overall_movement),
        layer.priority,
        layer.excess.hex(),
    )


def scene_layer_content(body: Any) -> dict[str, Any]:
    area, flags, distribution = body.applied_area, body.layer_flags, body.distribution
    return _content(
        {"start_tenths": int(area.start_tenths), "width_tenths": int(area.width_tenths)},
        {"type": int(body.select_type), "param_1": body.select_param_1, "param_2": body.select_param_2},
        int(flags.brightness_algorithm),
        bool(flags.brightness_gradient),
        int(flags.unknown_type_high),
        int(flags.unknown_type_low),
        [
            {
                "scope_high": block.scope_start,
                "scope_low": block.scope_end,
                "order": int(block.order),
                "change_speed": block.speed,
                "brightest_retention": block.brightest_retention,
                "darkest_retention": block.darkest_retention,
            }
            for block in body.brightness_blocks
        ],
        {
            "method": int(distribution.method),
            "backwards": bool(distribution.backwards),
            "unknown_extensions": int(distribution.unknown_extensions),
        },
        body.colour_speed,
        body.colour_retention,
        [_rgb(colour) for colour in body.palette],
        _scene_movement(body.selected_area_movement),
        _scene_movement(body.overall_movement),
        body.priority,
        bytes(body.excess).hex(),
    )


def _content(
    area: dict[str, Any],
    selection: dict[str, Any],
    brightness_algorithm: int,
    brightness_gradient: bool,
    unknown_type_high: int,
    unknown_type_low: int,
    brightness_patterns: list[dict[str, Any]],
    distribution: dict[str, Any],
    colour_speed: int,
    colour_retention: int,
    palette: list[list[int]],
    selected_movement: dict[str, Any],
    overall_movement: dict[str, Any],
    priority: int,
    excess: str,
) -> dict[str, Any]:
    return {
        "area": area,
        "selection": selection,
        "brightness_algorithm": brightness_algorithm,
        "brightness_gradient": brightness_gradient,
        "unknown_type_high": unknown_type_high,
        "unknown_type_low": unknown_type_low,
        "brightness_patterns": brightness_patterns,
        "distribution": distribution,
        "colour_speed": colour_speed,
        "colour_retention": colour_retention,
        "palette": palette,
        "selected_movement": selected_movement,
        "overall_movement": overall_movement,
        "priority": priority,
        "excess": excess,
    }


def _preset_movement(movement: Any) -> dict[str, Any]:
    return {
        "enabled": movement.enabled,
        "enter_exit": movement.enter_exit,
        "direction": movement.direction,
        "distance": movement.distance,
        "speed": movement.speed,
        "unknown_high": movement.unknown_high,
        "unknown_middle": movement.unknown_middle,
    }


def _scene_movement(movement: Any) -> dict[str, Any]:
    return {
        "enabled": bool(movement.flags.enabled),
        "enter_exit": bool(movement.flags.enter_exit_effect),
        "direction": int(movement.flags.direction),
        "distance": movement.interval,
        "speed": movement.speed,
        "unknown_high": int(movement.flags.unknown_high),
        "unknown_middle": int(movement.flags.unknown_middle),
    }


def _rgb(value: Any) -> list[int]:
    return [value.red, value.green, value.blue]
