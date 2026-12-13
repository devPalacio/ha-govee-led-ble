"""Per-field observed and requested values, and the last complete static appearance."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..models.vocab import Capability, Model, Read, WhiteBalanceScale
from ..protocol.converters import KelvinRange
from .status import FieldKey, InlineMusicObservation


@dataclass
class Field:
    observed: object = None  # only ever set from a device reply
    requested: object = None
    confirmed: bool = True  # whether the requested value has its declared evidence
    generation: int = 0
    stale: bool = False  # the observed value predates the latest request
    required: Mapping[FieldKey, object] | None = None
    pending: set[int] = field(default_factory=set)


class DeviceState:
    def __init__(self, model: Callable[[], Model], retained_palette: bool) -> None:
        self._model = model  # the lamp as its identity gives it now
        self.retained_palette = retained_palette
        self.fields: dict[FieldKey, Field] = {}
        self.remembered: dict[FieldKey, object] = {}  # what the lamp reported before Home Assistant restarted
        self._inline_music: tuple[Model, InlineMusicObservation] | None = None
        self.scene: str | None = None  # the scene last asked for, which a selector several scenes share cannot name
        self._baseline: dict[FieldKey, object] = {}

    @property
    def segments(self) -> int:
        return self._model().segments

    @property
    def kelvin(self) -> KelvinRange:
        return self._model().commands.kelvin

    def field(self, key: FieldKey) -> Field:
        return self.fields.setdefault(key, Field())

    def value(self, key: FieldKey) -> object:
        """The requested value until confirmed and observed since; a confirmed Kelvin keeps its intent."""
        if (item := self.fields.get(key)) is None:
            return None
        if item.requested is not None and (
            not item.confirmed
            or item.observed is None
            or item.stale
            or self.matches(key, item.requested, item.observed)
        ):
            return item.requested
        return item.observed

    def reported(self, key: FieldKey) -> object:
        """The value now, else what the lamp reported before Home Assistant restarted."""
        value = self.value(key)
        return self.remembered.get(key) if value is None else value

    def requires_fresh_position(self, key: object) -> bool:
        if key == Read.RELATIVE_BRIGHTNESS:
            video = self._model().video
            return video is not None and video.preserve_edge_pair
        return key == Read.HDR_CONTRAST or (
            key == Read.WHITE_BALANCE
            and (video := self._model().video) is not None
            and video.white_balance is WhiteBalanceScale.DIRECT_POSITION
        )

    def request(
        self, values: Mapping[FieldKey, object], *, guarded: set[FieldKey] | None = None
    ) -> dict[FieldKey, int]:
        """Record requested values; the returned generations let a newer request supersede this one."""
        generations = {}
        for index, segments in enumerate(self._model().status.kelvin_bars, 1):
            if any(("colour", segment) in values for segment in segments):
                self.field(("bar_kelvin", index)).stale = True
        for key, value in values.items():
            item = self.field(key)
            item.generation += 1
            item.requested, item.confirmed, item.stale = value, False, True
            strict_readback = self.requires_fresh_position(key)
            item.required = {} if strict_readback or (guarded and key in guarded) else None
            if strict_readback:
                item.pending.add(item.generation)
            generations[key] = item.generation
        return generations

    def _current(self, generations: Mapping[FieldKey, int]) -> list[Field]:
        return [item for key, gen in generations.items() if (item := self.field(key)).generation == gen]

    def confirm(self, generations: Mapping[FieldKey, int]) -> None:
        for item in self._current(generations):
            item.confirmed = True

    def guard(self, generations: Mapping[FieldKey, int]) -> None:
        for item in self._current(generations):
            item.confirmed, item.required = False, {}

    def require(self, generations: Mapping[FieldKey, int], values: Mapping[FieldKey, object]) -> None:
        for item in self._current(generations):
            item.required = dict(values)

    def confirmed(self, generations: Mapping[FieldKey, int]) -> bool:
        """Whether every value of a request that no later one replaced has its evidence."""
        current = self._current(generations)
        return len(current) == len(generations) and all(item.confirmed for item in current)

    def finish(self, generations: Mapping[FieldKey, int]) -> None:
        for key, gen in generations.items():
            item = self.field(key)
            if gen in item.pending:
                if gen != item.generation or not item.confirmed:
                    item.stale = True
                item.pending.remove(gen)

    def withdraw(self, generations: Mapping[FieldKey, int]) -> None:
        """Forget a request the device never received or refused."""
        for key, gen in generations.items():
            item = self.field(key)
            if item.generation == gen:
                item.requested, item.confirmed, item.required = None, True, None
            item.pending.discard(gen)

    def matches(self, key: FieldKey, requested: object, observed: object) -> bool:
        if key == "mode" and isinstance(requested, tuple) and requested[1] is None:  # any code of the mode asked for
            return isinstance(observed, tuple) and observed[0] == requested[0]
        colour = isinstance(key, tuple) and key[0] == "colour"
        if colour and isinstance(requested, int) and not isinstance(observed, int):
            if self._model().status.kelvin_bars:
                return False
            return self.kelvin(requested)[1] == observed  # a Kelvin request renders as its companion colour
        if (
            colour
            and isinstance(requested, tuple)
            and isinstance(observed, int)
            and self._model().status.mode_pair_colour
        ):
            return self.kelvin.kelvin_of(requested) == observed
        return requested == observed

    @property
    def has_inline_music_observation(self) -> bool:
        return self._inline_music is not None

    @property
    def inline_music(self) -> InlineMusicObservation | None:
        mode = self.field("mode")
        if self._inline_music is None or self._inline_music[0] is not self._model() or mode.stale or not mode.confirmed:
            return None
        return self._inline_music[1]

    def observe(
        self, values: Mapping[FieldKey, object], inline_music: InlineMusicObservation | None = None
    ) -> set[FieldKey]:
        """Record what the device reports; returns the keys whose observed value changed."""
        if "mode" in values:
            self._inline_music = (self._model(), inline_music) if inline_music is not None else None
        changed = {key for key, value in values.items() if key in self.fields and self.fields[key].observed != value}
        for key, value in values.items():
            item = self.field(key)
            item.observed, item.stale = value, False
            mode_colour = (
                bool(self._model().status.kelvin_bars)
                and "mode" in values
                and isinstance(key, tuple)
                and key[0] == "colour"
            )
            required = item.required
            complete = required is None or (
                bool(required) and all(k in values and self.matches(k, v, values[k]) for k, v in required.items())
            )
            if (
                key != "video_inline"
                and not item.confirmed
                and not mode_colour
                and complete
                and self.matches(key, item.requested, value)
            ):
                item.confirmed = True  # any later reply carrying the requested value is its evidence
        # Segment pages show the static appearance in static mode, or always where the palette is retained.
        mode = self.field("mode").observed
        segments = self.retained_palette or (isinstance(mode, tuple) and mode[0] == "static")
        for key, value in values.items():
            part = isinstance(key, tuple) and key[0] == "part"  # part flags hold whatever the mode
            tracked = part or (segments and isinstance(key, tuple))
            if tracked and not self.matches(key, self._baseline.get(key), value):  # keep the Kelvin it rendered
                self._baseline[key] = value
        self._prune_segments()
        return changed

    def overlay_bar_kelvin(self, values: Mapping[FieldKey, object]) -> dict[FieldKey, object]:
        """A nonzero bar Kelvin replaces the rendered RGB in its segment-page records."""
        mode = self.field("mode").observed
        if not isinstance(mode, tuple) or mode[0] != "static":
            return dict(values)
        out = dict(values)
        for index, segments in enumerate(self._model().status.kelvin_bars, 1):
            item = self.field(("bar_kelvin", index))
            kelvin = item.observed
            if not item.stale and isinstance(kelvin, int) and kelvin > 0:
                for segment in segments:
                    if ("colour", segment) in out:
                        out["colour", segment] = kelvin
        return out

    def _prune_segments(self) -> None:
        """Drop segment entries past the current segment count so shrunk strips never keep or restore stale segments."""
        if not any(
            isinstance(key, tuple) and key[0] in ("colour", "level")
            for store in (self._baseline, self.fields)
            for key in store
        ):
            return
        try:
            limit = self.segments
        except ValueError:
            return
        for store in (self._baseline, self.fields):
            stale = [
                key for key in store if isinstance(key, tuple) and key[0] in ("colour", "level") and key[1] > limit
            ]
            for key in stale:
                del store[key]

    def settle(self) -> None:
        """After a routine refresh, an unconfirmed request the device contradicts gives way to the device."""
        for item in self.fields.values():
            if not item.pending and not item.confirmed and item.observed is not None and not item.stale:
                item.requested, item.confirmed = None, True

    def delivered(self, values: Mapping[FieldKey, object]) -> None:
        """A delivered and acknowledged static write becomes the baseline, keeping Kelvin intent as Kelvin."""
        self._baseline.update((key, value) for key, value in values.items() if isinstance(key, tuple))

    def invalidate_appearance(self) -> None:
        self.scene = None
        for key in list(self._baseline):
            if isinstance(key, tuple) and key[0] in ("colour", "level"):
                del self._baseline[key]
        for key, item in self.fields.items():
            if isinstance(key, tuple) and key[0] in ("colour", "level"):
                if item.confirmed:
                    item.requested = None
                item.observed, item.stale = None, True
        for key in list(self.remembered):
            if isinstance(key, tuple) and key[0] in ("colour", "level"):
                del self.remembered[key]

    @property
    def baseline(self) -> dict[FieldKey, object] | None:
        """The complete static appearance this identity can write back, or None while any part of it is unknown."""
        self._prune_segments()
        capabilities = self._model().capabilities
        keys: list[FieldKey] = []
        if Capability.SEGMENT_RGB in capabilities:
            keys += [("colour", n) for n in range(1, self.segments + 1)]
        elif capabilities & {Capability.RGB, Capability.COLOUR_TEMP}:
            keys.append(("colour", 1))  # a whole-lamp colour reports as one section
        if Capability.SEGMENT_BRIGHTNESS in capabilities:
            keys += [("level", n) for n in range(1, self.segments + 1)]
        if any(key not in self._baseline for key in keys):
            return None
        known_parts: dict[FieldKey, object] = {
            key: value for key, value in self._baseline.items() if isinstance(key, tuple) and key[0] == "part"
        }
        return {**{key: self._baseline[key] for key in keys}, **known_parts}  # never a part flag it has not seen
