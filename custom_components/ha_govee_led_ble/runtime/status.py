"""Decode notifications with the model's own schema into normalised fields, and key replies to writes."""

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from typing import Any

from kaitaistruct import KaitaiStructError

from ..models.vocab import (
    HDR_POSITIONS,
    INLINE_VIDEO_ZONES,
    SINGLE_WHOLE_MUSIC,
    WHOLE_MUSIC,
    BlankScreenPolicy,
    Geometry,
    InlineVideoState,
    Model,
    PartDialect,
    PictureStyle,
    Read,
    SectionLayout,
    VideoLayout,
    VideoSettings,
    VideoSubmode,
    WhiteBalanceScale,
    part_mask_bits,
)
from ..protocol.converters import PAIR_SIZE, PERCENT_MAX
from ..protocol.frame import parse, schema_root
from ..protocol.transport import (
    A1_PREFIX,
    A1_UPLOAD,
    A3_PREFIX,
    A4_PREFIX,
    BULK_PREFIX,
    FRAME_SIZE,
    QUERY_PREFIX,
    REPORT_PREFIX,
    BulkAssembly,
    a1_uploads,
    a4_uploads,
    uploads,
    xor_checksum,
)
from ..protocol.writers.standard_commands import CaptureRegion
from ..protocol.writers.standard_commands import music_selector as standard_music_selector

# "power", "brightness", "mode", ("colour", n), ("level", n) with n from 1, and ("part", n) by the part's number.
type FieldKey = str | tuple[str, int]
type ReplyKey = tuple[Any, ...]
REPORT = "report"  # the first part of a ReplyKey for what the lamp sends unasked
CALIBRATION_COMPLETE = (REPORT, "white_balance_complete")
_SINGLE_MUSIC_SELECTOR = 0x03
_VERSION_TRIM = "".join(map(chr, range(0x21)))
_STYLED_WRITERS = {0x0E: WHOLE_MUSIC, 0x13: standard_music_selector}


def needs_inline_music(model: Model, code: object) -> bool:
    """Whole-light music whose observed settings, not a saved template, must seed Cancel."""
    writer = model.commands.writers.music_selector
    music = model.music
    return writer is SINGLE_WHOLE_MUSIC or (
        model.status.inline_music_snapshot
        and writer in _STYLED_WRITERS.values()
        and music is not None
        and any(
            mode.code == code
            and mode.slug in {"dynamic", "soft", "bloom", "shiny"}
            and music.format_for(mode.slug) == "standard"
            for mode in music.modes
        )
    )


@dataclass(frozen=True)
class Ack:
    key: ReplyKey
    ok: bool
    template_ok: bool | None = None


@dataclass(frozen=True)
class InlineMusicObservation:
    sensitivity: int
    colour: tuple[int, int, int] | None


@dataclass(frozen=True)
class Reply:
    key: ReplyKey
    fields: Mapping[FieldKey, object] = field(default_factory=dict)
    identity: Mapping[str, str] = field(default_factory=dict)  # keyed by the identity read
    inline_music: InlineMusicObservation | None = None  # snapshot detail, never a confirmation field


def decode(
    model: Model,
    frame: bytes,
    bulk: BulkAssembly | None = None,
    *,
    factory_geometry: Callable[[], Geometry] | None = None,
) -> Ack | Reply | None:
    """None for anything the model's notify type does not accept."""
    if len(frame) != FRAME_SIZE or xor_checksum(frame[:-1]) != frame[-1]:
        if bulk is not None and frame and frame[0] == BULK_PREFIX:
            bulk.reset()
        return None
    try:
        notify = parse(schema_root(model.schema).Notify, frame, model.segments, model.status.segment_group_size)
    except KaitaiStructError, EOFError, TypeError, UnicodeDecodeError, ValueError:
        if bulk is not None and frame[0] == BULK_PREFIX:
            bulk.reset()
        return None
    if notify.header == BULK_PREFIX:
        return _decode_bulk(model, notify.body, bulk)
    body = notify.body
    if notify.header == REPORT_PREFIX:
        if (
            model.calibrate_white_balance
            and getattr(body.report, "name", None) == "detail"
            and getattr(body.body.kind, "name", None) == "white_balance_complete"
        ):
            return Reply(CALIBRATION_COMPLETE)
        return Reply((REPORT, int(body.report)), _report(model, body))
    if notify.header != QUERY_PREFIX:
        return Ack(
            _ack_key(model, notify.header, body.opcode, getattr(body, "module_setting", None)),
            bool(body.is_success),
            getattr(body, "template_success", None),
        )
    return _decode_query(model, body, factory_geometry)


def _decode_bulk(model: Model, body: Any, bulk: BulkAssembly | None) -> Reply | None:
    try:
        first = body.body if body.index == 0 else None
        data = (bulk if bulk is not None else BulkAssembly()).accept(
            body.index,
            first.payload if first is not None else body.body,
            first.frame_count if first is not None else 0,
            first.final_size if first is not None else 0,
        )
        if data is None:
            return None
        return _bulk_reply(
            model,
            parse(schema_root(model.schema).BulkPayload, data, model.segments, model.status.segment_group_size),
        )
    except KaitaiStructError, EOFError, TypeError, UnicodeDecodeError, ValueError:
        return None


def _decode_query(model: Model, body: Any, factory_geometry: Callable[[], Geometry] | None) -> Reply | None:
    domain, data = body.domain.name, body.body
    match domain:
        case "power":
            return Reply((domain, 0), {"power": bool(data.is_on)})
        case "brightness":
            return Reply((domain, 0), {"brightness": model.commands.brightness_reply(data.percent)})
        case "colour_mode":
            return _colour_mode_reply(model, data)
        case "firmware" | "hardware" | "wifi_firmware" | "wifi_hardware":
            if (payload := getattr(data, "version_bytes", None)) is not None:
                text = payload.partition(b"\0")[0].decode("utf-8", errors="replace").strip(_VERSION_TRIM)
                return Reply((domain, 0), identity={domain: text} if text else {})
            if (text := getattr(data, "text", None)) is not None:
                return Reply((domain, 0), identity={domain: text})
            return Reply((domain, int(data.selector)))
        case "physical_ic_count":
            geometry = factory_geometry() if factory_geometry is not None else model.geometry
            sections = geometry.sections
            most = (
                sections.max_lights or geometry.lights or sections.max_sections * sections.per_section
                if isinstance(sections, SectionLayout)
                else geometry.lights
            )
            if data.count < 1 or (most is not None and data.count > most):
                return None
            return Reply((domain, 0), {domain: data.count}, identity={domain: str(data.count)})
        case "configured_strings" if (layout := model.geometry.configured_strings) is not None:
            if not 1 <= data.count <= layout.maximum:
                return None
            return Reply((domain, 0), {domain: data.count}, identity={domain: str(data.count)})
        case "segments" if Read.SEGMENTS in model.reads:
            return _segments_reply(model, data)
        case "parts" if model.commands.writers.part_mask is not None:
            return _parts_reply(model, data.mask)
        case "indexed_parts" if model.status.part_dialect is PartDialect.INDEXED:
            return Reply(
                (Read.PARTS.value, 0),
                {("part", part.enable): bool(data.parts[part.enable].enabled) for part in model.parts},
            )
        case "colour_segments" if Read.SEGMENTS in model.reads:
            colours = enumerate(data.colours, _first(model, data.group))
            return Reply((domain, data.group), {("colour", n): _rgb(colour) for n, colour in colours})
        case "strip_direction" | "camera_position" | "gradual" if hasattr(data, "value"):  # a camera lamp's register
            return Reply((domain, 0), {domain: data.value})
        case "gradual_early":
            return Reply((domain, 0), {Read.GRADUAL.value: data.value})
        case "current_limit" if Read.CURRENT_LIMIT in model.reads:
            return Reply((domain, 0), {domain: int(data.value == 1)})
        case "low_blue_light" if Read.LOW_BLUE_LIGHT in model.reads:
            return Reply((domain, 0), {"low_blue_light_enabled": data.enabled == 1, "low_blue_light_level": data.blue})
        case "power_on_behaviour" if Read.POWER_ON_BEHAVIOUR in model.reads:
            value = int(data.enabled != 0) if model.commands.boolean_power_on else int(data.state)
            return Reply((domain, 0), {domain: value})
        case "camera_status":  # a value the schema does not name is a status nobody has seen
            return Reply((domain, 0), {domain: getattr(data.status, "name", CAMERA_UNKNOWN)})
        case "display_setting":
            return Reply((domain, int(data.setting)), _display_setting(model, data))
        case "dreamview_module":
            setting = _name(data.setting)
            key = (domain, int(data.setting))
            module = model.dreamview is not None and model.dreamview.module_addressed
            if setting == "same_brightness" or module:
                field = "dreamview" if setting == "switch" else f"dreamview_{setting}"
                fields = _dreamview_fields(field, data.body, module=module)
                if setting == "brightness" and model.dreamview is not None and model.dreamview.max_members is None:
                    fields[field, 0] = data.body.level[0]
                return Reply(key, fields)
            return Reply(key)
        case _ if domain.startswith("dreamview"):
            return Reply((domain, 0), _dreamview_fields(domain, data))
        case "relative_brightness" if model.video is not None:
            edge_fields: dict[FieldKey, object] = {domain: tuple(data.edges[: len(model.video.brightness_zones)])}
            if model.video.preserve_edge_pair:
                edge_fields["retained_edge_pair"] = data.retained_edge_pair
            return Reply((domain, 0), edge_fields)
    return Reply((domain, 0))


def _segments_reply(model: Model, data: Any) -> Reply:
    fields: dict[FieldKey, object] = {}
    for n, record in enumerate(data.segments, _first(model, data.group)):
        fields["level", n], fields["colour", n] = record.brightness, _rgb(record.colour)
    return Reply(("segments", data.group), fields)


def _parts_reply(model: Model, mask: int) -> Reply:
    try:
        allowed = part_mask_bits(model.parts)
    except ValueError:
        return Reply(("parts", 0))
    fields: dict[FieldKey, object] = (
        {("part", part.enable): bool(mask & (1 << part.enable)) for part in model.parts} if not mask & ~allowed else {}
    )
    return Reply(("parts", 0), fields)


def _report(model: Model, body: Any) -> dict[FieldKey, object]:
    report = getattr(body.report, "name", None)
    if report == "detail" and model.status.part_dialect is PartDialect.INDEXED:
        return {
            "power": bool(body.body.is_on),
            **{("part", part.enable): bool(getattr(body.body, f"part_{part.enable}")) for part in model.parts},
        }
    if report == "brightness":
        return {"brightness": model.commands.brightness_reply(body.body.value)}
    if report == "detail" and getattr(body.body.kind, "name", None) == "light_status":
        status = body.body.body
        reported = len(status.parts)
        fields: dict[FieldKey, object] = {"power": bool(status.is_on)}
        fields.update(
            (("part", p.enable), bool(status.parts[p.enable].enabled)) for p in model.parts if p.enable < reported
        )
        return fields
    if report == "members" and model.dreamview is not None and model.dreamview.enabled:
        return {"dreamview_members": tuple(body.body.connected)}
    if (
        report == "dreamview"
        and model.dreamview is not None
        and model.dreamview.enabled
        and getattr(body.body.kind, "name", None) == "switch"
    ):
        return {"dreamview": body.body.is_on == 1 if model.dreamview.module_addressed else bool(body.body.is_on)}
    return {}


def _dreamview_fields(domain: str, data: Any, *, module: bool = False) -> dict[FieldKey, object]:
    match domain:
        case "dreamview" | "dreamview_same_brightness":
            return {domain: data.value == 1 if module else bool(data.value)}
        case "dreamview_saturation":
            return {domain: data.value}
        case "dreamview_sample":
            return {domain: (_name(data.area), _name(data.content))}
        case "dreamview_sound":
            return {domain: (data.is_on == 1 if module else bool(data.is_on), data.softness)}
        case "dreamview_members":
            return {domain: tuple(data.connected)}
        case "dreamview_brightness":
            return {domain: tuple(data.level)}
    return {}


def _name(value: Any) -> object:
    """An enum member's name; a value the schema does not name stays a number."""
    return getattr(value, "name", int(value))


def _first(model: Model, group: int) -> int:
    """The 1-based segment a page starts with."""
    return (group - 1) * model.status.page_size + 1


CAMERA_UNKNOWN = "unknown"
# The early language's and 0x0f floor-lamp's own selectors report the same modes; early static detail has no colour.
_EARLY_MODES = {"early_static": "static", "early_music": "music", "music_0f": "music"}


def _rgb(colour: Any) -> tuple[int, int, int]:
    return colour.red, colour.green, colour.blue


def _mode(mode: Any, body: Any) -> tuple[str, int | None]:
    name = getattr(mode, "name", str(mode))
    fields = {"static": "kelvin", "scene": "scene_id", "diy": "code", "music": "mode_id", "video": "source"}
    value = {**fields, "early_music": "mode_id", "music_0f": "mode_id", "whole_static": "kelvin"}.get(name)
    raw = getattr(body, value, None) if value else None  # a record may stop before it
    return {**_EARLY_MODES, "whole_static": "static"}.get(name, name), None if raw is None else int(
        getattr(raw, "value", raw)
    )


def _colour_mode_reply(model: Model, data: Any) -> Reply | None:
    mode, body = data.mode, data.mode_body
    if (layout := model.status.mode_colour_layout) is not None and getattr(mode, "name", None) == "whole_static":
        try:
            body = getattr(body, layout.value)
        except KaitaiStructError, EOFError:
            return None
    fields: dict[FieldKey, object] = {"mode": _mode(mode, body), **_video_settings(model, data)}
    if model.status.mode_colour:
        fields.update(_whole_colour(model, mode, body))
    if model.status.mode_pair_colour:
        fields.update(_pair_colour(model, data))
    if model.status.kelvin_bars:
        fields.update(_bar_kelvin(model, data))
    if (
        model.commands.writers.music_selector is SINGLE_WHOLE_MUSIC
        and getattr(data, "selector", None) == _SINGLE_MUSIC_SELECTOR
    ):
        detail = InlineMusicObservation(body.sensitivity, _rgb(body.rgb) if body.colour_flag else None)
        return Reply(("colour_mode", 0), fields, inline_music=detail)
    if (
        isinstance(selector := getattr(data, "selector", None), int)
        and _STYLED_WRITERS.get(selector) is model.commands.writers.music_selector
        and fields["mode"] in (("music", 0), ("music", 1))
        and needs_inline_music(model, body.mode_id)
        and getattr(body, "has_fixed_colour", None) is not None
        and not getattr(body, "style", 0)
        and model.music is not None
        and body.sensitivity <= model.music.sensitivity_max
    ):
        detail = InlineMusicObservation(body.sensitivity, _rgb(body.rgb) if body.has_fixed_colour else None)
        return Reply(("colour_mode", 0), fields, inline_music=detail)
    return Reply(("colour_mode", 0), fields)


def _whole_colour(model: Model, mode: Any, body: Any) -> dict[FieldKey, object]:
    """A one-segment lamp's static colour from its mode reply: Kelvin as its number, or as the companion colour a
    Kelvin flag marks; a companion off the model's table is no colour."""
    if getattr(mode, "name", None) != "whole_static" or model.segments != 1:
        return {}
    if kelvin := getattr(body, "kelvin", 0):
        return {("colour", 1): int(kelvin)}
    if getattr(body, "is_kelvin", 0):
        found = model.commands.kelvin.kelvin_of(_rgb(body.companion))
        return {} if found is None else {("colour", 1): found}
    return {} if (rgb := getattr(body, "rgb", None)) is None else {("colour", 1): _rgb(rgb)}


def _pair_colour(model: Model, data: Any) -> dict[FieldKey, object]:
    if getattr(data.mode, "name", None) != "whole_static" or model.segments != PAIR_SIZE:
        return {}
    sources = data.mode_body.legacy.sources
    return {
        ("colour", n): int(source.kelvin) if source.kelvin else _rgb(source.rgb)
        for n, source in enumerate(sources, 1)
        if source.kelvin >= 0
    }


def _bar_kelvin(model: Model, data: Any) -> dict[FieldKey, object]:
    mode = getattr(data.mode, "name", None)
    if mode not in ("static", "whole_static"):
        return {}
    body = data.mode_body.modern if mode == "whole_static" else data.mode_body
    values = (body.left_kelvin, body.right_kelvin)
    fields: dict[FieldKey, object] = {("bar_kelvin", n): value for n, value in enumerate(values, 1)}
    for segments, value in zip(model.status.kelvin_bars, values, strict=True):
        if value > 0:
            fields.update((("colour", segment), value) for segment in segments)
    return fields


def _video_settings(model: Model, data: Any) -> dict[FieldKey, object]:
    if getattr(data.mode, "name", None) != "video":
        return {}
    body = data.mode_body
    if model.video is not None and model.video.layout is not VideoLayout.STANDARD:
        normalised = model.video.layout is VideoLayout.PICTURE_CAPTURE_NORMALISED
        fields: dict[FieldKey, object] = {
            "video_saturation": min(PERCENT_MAX, max(1, int(body.saturation))),
            "video_sound_effects": body.sound_effects == 1,
            "video_softness": int(body.softness),
        }
        if model.video.layout is VideoLayout.FOUR_STYLE:
            fields["video_picture_style"] = PictureStyle(body.picture_style)
            fields["video_capture_raw"] = int(body.raw_picture_style)
            return fields
        raw = int(body.capture_region)
        fields["video_capture_raw"] = raw
        if normalised or raw in (CaptureRegion.part, CaptureRegion.all):
            fields["video_whole_screen"] = raw == CaptureRegion.all
        return fields
    if model.video is not None and model.video.inline_zones:
        if not hasattr(body, "zones"):
            return {}
        zones = tuple(body.zones)
        if len(zones) != len(INLINE_VIDEO_ZONES):
            return {}
        return {
            "video_inline": InlineVideoState(
                VideoSubmode(body.submode),
                int(body.source),
                body.saturation,
                bool(body.sound_effects),
                body.softness,
                (zones[0], zones[1], zones[2], zones[3]),
            )
        }
    return {f"video_{name}": type(default)(getattr(body, name)) for name, default in asdict(VideoSettings()).items()}


def _display_setting(model: Model, data: Any) -> dict[FieldKey, object]:
    payload, name = data.payload, getattr(data.setting, "name", None)
    scale = model.video.white_balance if model.video is not None else ()
    if (
        name == "white_balance_position"
        and scale is WhiteBalanceScale.DIRECT_POSITION
        and Read.WHITE_BALANCE in model.reads
    ):
        assert model.video is not None
        return {
            Read.WHITE_BALANCE.value: payload.position
            if payload.position in model.video.white_balance_positions
            else None
        }
    if name == Read.WHITE_BALANCE_CALIBRATED.value and Read.WHITE_BALANCE_CALIBRATED in model.reads:
        return {name: bool(payload.calibrated)}
    if name == Read.HDR_CONTRAST.value and Read.HDR_CONTRAST in model.reads:
        return {name: payload.position if payload.enabled and payload.position in HDR_POSITIONS else None}
    if name == "black_border" and Read.BLACK_BORDER in model.reads:
        return {name: bool(payload.is_on)}
    if name == "blank_screen":
        policy = BlankScreenPolicy(int(payload.detection), payload.low_brightness_seconds, payload.same_tone_seconds)
        return {name: (bool(payload.is_on), policy)}
    if name == "white_balance" and model.video is not None and isinstance(scale, tuple):
        # Gains the lamp chose itself, or off the model's scale, have no position.
        current = payload.current
        gains = (current.red, current.blue)
        return {name: scale.index(gains) + 1 if current.manual and gains in scale else None}
    return {}


def _ack_key(model: Model, header: int, opcode: int, selector: int | None) -> ReplyKey:
    key = ("ack", header, opcode)
    if selector is not None and model.dreamview is not None and model.dreamview.module_addressed:
        return (*key, int(selector))
    return key


def reply_keys(model: Model, frames: list[bytes]) -> list[ReplyKey | None]:
    """The reply each frame should draw, matching `decode`; upload data frames draw none."""
    root = schema_root(model.schema)
    ends = {end: parse(root.UploadBody, envelope).subtype for end, envelope in uploads(frames)}
    a4_ends = {end: parse(root.A4UploadBody, envelope).subtype for end, envelope in a4_uploads(frames)}
    a1_ends = {end for end, _body in a1_uploads(frames)}
    keys: list[ReplyKey | None] = []
    for position, frame in enumerate(frames):
        write = parse(root.Write, frame)
        key: ReplyKey | None = None
        if write.header == A3_PREFIX:
            key = ("ack", A3_PREFIX, ends[position]) if position in ends else None
        elif write.header == A4_PREFIX:
            key = ("ack", A4_PREFIX, a4_ends[position]) if position in a4_ends else None
        elif write.header == A1_PREFIX:
            key = ("ack", A1_PREFIX, A1_UPLOAD) if position in a1_ends else None
        elif write.header == BULK_PREFIX:
            key = ("bulk_status", 0)
        elif write.header == QUERY_PREFIX:
            query = write.body
            domain = query.domain.name
            if domain == "indexed_parts" and model.status.part_dialect is PartDialect.INDEXED:
                domain = Read.PARTS.value
            key = (domain, int(getattr(query.body, "group", getattr(query.body, "setting", 0))))
        else:
            opcode = write.body.opcode
            selector = write.body.body.setting if opcode.name == "dreamview_module" else None
            key = _ack_key(model, write.header, int(opcode), selector)
        keys.append(key)
    return keys


_BULK_DECODED = frozenset({"power", "brightness", "colour_mode", "segments", "parts", "power_on_behaviour", "gradual"})


def _bulk_reply(model: Model, payload: Any) -> Reply:
    fields: dict[FieldKey, object] = {}
    seen: set[tuple[int, int]] = set()
    for record in payload.records:
        name, body = getattr(record.domain, "name", None), record.body
        if name not in _BULK_DECODED:
            continue  # kept opaque; device information carries one record per controller
        key = (int(record.domain), body.group if name == "segments" else 0)
        if key in seen:
            raise ValueError("duplicate bulk record")
        seen.add(key)
        if name == "power":
            fields["power"] = bool(body.is_on)
        elif name == "brightness":
            fields["brightness"] = model.commands.brightness_reply(body.percent)
        elif name == "colour_mode":
            fields["mode"] = _mode(body.mode, body.mode_body)
            fields.update(_whole_colour(model, body.mode, body.mode_body))
        elif name == "segments" and Read.SEGMENTS in model.reads:
            for n, record_ in enumerate(body.segments, _first(model, body.group)):
                fields["level", n], fields["colour", n] = record_.brightness, _rgb(record_.colour)
        elif name == "parts":
            fields.update(
                (("part", p.enable), bool(body.parts[p.enable].enabled))
                for p in model.parts
                if p.enable < len(body.parts)
            )
        elif name == "power_on_behaviour" and Read.POWER_ON_BEHAVIOUR in model.reads:
            fields[name] = int(body.state)
        elif name == "gradual" and Read.GRADUAL in model.reads:
            fields[name] = body.value
    return Reply(("bulk_status", 0), fields)
