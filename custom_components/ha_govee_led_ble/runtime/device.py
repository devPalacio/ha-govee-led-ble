"""One device: wires the link, identity, state, status decoding and commands together."""

import logging
from collections.abc import Callable, Mapping
from dataclasses import replace

from homeassistant.core import HomeAssistant

from ..models.vocab import Model
from ..protocol.advertisement import read_advertisement
from ..protocol.transport import BulkAssembly
from . import intents, status
from .commands import Commands
from .encryption import EncryptionLatch
from .identity import Identity, ProtocolConflictError
from .intents import Intent, Snapshot
from .link import Link
from .state import DeviceState
from .status import REPORT, Reply

_LOGGER = logging.getLogger(__name__)


class Device:
    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        model: Model,
        *,
        latch: EncryptionLatch | None = None,
    ) -> None:
        self._bulk = BulkAssembly(asking=False)
        self.model = model
        self.identity = Identity(model)
        self.state = DeviceState(lambda: self.identity.current, model.status.retained_palette)
        self.link = Link(
            hass,
            address,
            self._frame,
            self._lost,
            model.pacing.idle_release,
            self._bulk.reset,
            handshake_timeout=model.pacing.handshake,
            latch=EncryptionLatch() if latch is None else latch,
        )
        self.commands = Commands(model, self.link, self.identity, self.state, self._bulk)
        self.observation_revision = 0
        self.on_change: Callable[[], None] = lambda: None  # observed state or identity changed
        self.on_lost: Callable[[], None] = lambda: None  # the lamp or the path to it ended the link

    async def submit(
        self,
        intent: Intent,
        owner: object = None,
        *,
        when: Callable[[], bool] | None = None,
        selector_when: Callable[[], bool] | None = None,
    ) -> bool:
        return await self.commands.submit(intent, owner, when=when, selector_when=selector_when)

    def advertisement(self, manufacturer_data: Mapping[int, bytes], name: str = "") -> None:
        found, encrypted = read_advertisement(manufacturer_data)
        self.identity.observe_advertisement(found, name)
        self.link.observe_advertisement(encrypted=encrypted)

    def check(self, intent: Intent) -> None:
        self.commands.check(intent)

    def snapshot(self, *, static: bool = False) -> Snapshot | None:
        """What putting the lamp back would write, from what it reports now; None where it cannot be put back: it runs
        no effect a request starts again, and its static appearance is not known or cannot be read back. `static`: its
        static appearance alone, as leaving an effect writes it."""
        m, state = self.identity.current, self.state
        appearance = state.baseline
        if appearance is not None and any(
            isinstance(key, tuple)
            and key[0] == "colour"
            and isinstance(value, int)
            and m.commands.kelvin(value)[0] != value
            for key, value in appearance.items()
        ):
            # A reported temperature outside the writable range/grid cannot be put back exactly.
            appearance = None
        if static:
            return None if appearance is None else Snapshot(appearance)
        mode = state.field("mode").observed
        if m.video is not None and m.video.fresh_mode and isinstance(mode, tuple) and mode[0] == "video":
            return None

        def reported(key: status.FieldKey) -> object:
            if state.requires_fresh_position(key):
                item = state.field(key)
                return item.observed if not item.pending and item.confirmed and not item.stale else None
            return state.reported(key)

        effect = intents.resumed(m, mode, state.scene, reported)
        if state.has_inline_music_observation and state.inline_music is None:
            effect = None  # The observed selector belonged to an earlier identity or request.
        elif (
            isinstance(effect, intents.MusicIntent)
            and isinstance(mode, tuple)
            and status.needs_inline_music(m, mode[1])
        ):
            observed = state.inline_music
            effect = (
                None
                if observed is None
                else replace(
                    effect,
                    sensitivity=observed.sensitivity,
                    colour=observed.colour,
                    auto_colour=observed.colour is None,
                    whole_colour=observed.colour is not None,
                )
            )
        appearance = appearance if m.restorable else None
        if effect is None and appearance is None:
            return None
        static = isinstance(mode, tuple) and mode[0] == "static"
        return Snapshot(appearance, effect, intents.settings(m, reported), exact=static or effect is not None)

    async def refresh(self) -> None:
        await self.commands.refresh()

    async def release(self) -> None:
        self.commands.cancel()
        await self.link.release()

    def _frame(self, frame: bytes) -> None:
        self.observation_revision += 1
        try:
            model = self.identity.current
            event = status.decode(model, frame, self._bulk, factory_geometry=self.identity.factory_geometry)
        except ProtocolConflictError:
            return  # how the lamp speaks is unknown, so nothing it says is read
        if event is None:
            _LOGGER.debug("%s: undecoded frame %s", self.link.address, frame.hex())
            return
        if isinstance(event, Reply):
            self.identity.update(event.identity)
            if event.key[0] in ("segments", "colour_segments") and model.status.kelvin_bars:
                event = replace(event, fields=self.state.overlay_bar_kelvin(event.fields))
            changed = self.state.observe(event.fields, event.inline_music)
            if event.key[0] == REPORT:
                _LOGGER.debug("%s: reported %s unasked: %s", self.link.address, frame.hex(), event.fields)
            if event.key[0] == REPORT and "power" in changed:
                self.commands.power_changed_outside()
        self.commands.observe(event)
        self.on_change()

    def _lost(self) -> None:
        self.observation_revision += 1
        # Only waits for replies belong to the link; identity and state belong to the lamp and stay.
        self._bulk.reset()
        self.commands.reset()
        self.on_lost()
        self.on_change()
