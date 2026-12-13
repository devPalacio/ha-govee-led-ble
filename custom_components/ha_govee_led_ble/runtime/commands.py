"""Intent to frames to sent writes to the declared confirmation evidence, plus recovery after (re)connect."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Callable, Hashable, Iterable, Mapping
from contextlib import asynccontextmanager, suppress
from dataclasses import replace

from bleak.exc import BleakError

from ..models.versions import parse
from ..models.vocab import (
    ACK,
    COUNT_READS,
    IDENTITY_READS,
    Clock,
    ConnectRead,
    Control,
    EffectKind,
    Evidence,
    InlineVideoState,
    LowBlueLightSpec,
    Model,
    PartDialect,
    Read,
    Register,
    Reread,
    SectionLayout,
    part_mask_bits,
)
from ..protocol.transport import (
    A1_PREFIX,
    A1_WRITE_DELAY,
    A3_PREFIX,
    A4_PREFIX,
    BULK_PREFIX,
    COMMAND_PREFIX,
    QUERY_PREFIX,
    BulkAssembly,
)
from . import intents, status
from .identity import Identity
from .intents import Intent, Query
from .link import Link, trace_a3
from .state import DeviceState
from .status import Ack, FieldKey, Reply, ReplyKey

_LOGGER = logging.getLogger(__name__)
_READS_PER_CHECK = 2  # a mismatch earns one re-read, never acceptance
_QUERY_SEND_RETRIES = 2
_QUERY_SEND_RETRY_DELAY = 0.03
# More unanswered queries in a row than this end the link.
MISSES_BEFORE_DROP = 10
_CALIBRATION_COMPLETION_TIMEOUT = 30.0
_UPLOADS = (
    A3_PREFIX,
    A1_PREFIX,
    A4_PREFIX,
)  # the transfers whose last frame the lamp acknowledges for the whole upload


class RejectedError(Exception):
    """The device acknowledged a write with a failure status."""


class UnansweredError(TimeoutError):
    """The lamp left too many queries in a row unanswered, so the link was ended."""


class CalibrationUncertainError(UnansweredError):
    """The calibration may have started, but completion was not observed."""


class Commands:
    """One operation at a time per device. The first request starts at once; queued requests for the
    same control are skipped when a newer one arrives before their turn, so the latest wins."""

    def __init__(self, model: Model, link: Link, identity: Identity, state: DeviceState, bulk: BulkAssembly) -> None:
        self.model, self.link, self.identity, self.state = model, link, identity, state
        self._bulk = bulk
        self._lock = asyncio.Lock()
        self._latest: dict[Hashable, object] = {}
        self._waiters: dict[ReplyKey, asyncio.Future[Ack | Reply | None]] = {}
        self._mutation_attempts = 0
        self._low_blue_level: int | None = None
        self._misses = 0  # unanswered queries in a row; any readable reply resets it
        self._recovery: asyncio.Task[None] | None = None
        self._state_due = self._segments_due = 0.0  # monotonic times the slower reads are next due
        self._reread = False  # the lamp reported a power change: read everything at the next poll
        # Who made the last state-changing request, sent or not; reads never change it. None: Home Assistant.
        self.owner: object = None
        self.saved: intents.Saved = intents.unsaved  # the lamp's saved defaults, given by whoever owns them

    def observe(self, event: Ack | Reply) -> None:
        if isinstance(event, Reply) and type(level := event.fields.get("low_blue_light_level")) is int:
            self._low_blue_level = level
        waiter = self._waiters.pop(event.key, None)
        if isinstance(event, Ack) and event.key[:2] == ("ack", A3_PREFIX):
            trace_a3(
                self.link.generation,
                "ack",
                subtype=int(event.key[2]),
                ok=event.ok,
                template_ok=event.template_ok,
                matched=waiter is not None and not waiter.done(),
            )
        if waiter is not None and not waiter.done():
            waiter.set_result(event)

    def reset(self) -> None:
        """The subscription ended: complete every pending wait without a reply."""
        for waiter in self._waiters.values():
            if not waiter.done():
                waiter.set_result(None)
        self._waiters.clear()

    async def submit(
        self,
        intent: Intent,
        owner: object = None,
        *,
        when: Callable[[], bool] | None = None,
        selector_when: Callable[[], bool] | None = None,
    ) -> bool:
        """Run an intent for its owner, who now owns the light's appearance unless it is a read; whether the lamp
        confirmed every value it asked for."""
        if not isinstance(intent, Query) and owner is None:
            self.owner = None
        if (
            isinstance(intent, intents.VideoIntent)
            and self.identity.current.video is not None
            and self.identity.current.video.fresh_mode
        ):
            return await self._submit_inline_video(intent, owner, when)
        mode, m = self.state.value("mode"), self.identity.current
        intent = intents.complete(intent, self.state.reported, self.saved, model=m)
        steps = [] if (deferred := self._build_under_lock(intent)) else self._built(m, intent)
        values = self._values(m, intent, steps)
        generations = {} if deferred or isinstance(intent, intents.SetLowBlueLight) else self._request(m, values)
        key = _control(intent)
        token = self._latest[key] = object()
        attempts = None
        try:
            async with self._lock:
                if self._latest.get(key) is token and (when is None or when()):
                    if not isinstance(intent, Query):
                        self.owner = owner
                    started = time.monotonic()
                    try:
                        async with self._session() as new:
                            attempts = self._mutation_attempts
                            if new:  # the lamp may have changed while disconnected: read who it is, then build again
                                await self._read_identity()
                            m, deferred = self._ready_model(m, intent, new, deferred)
                            intent, steps = self._ready_steps(m, intent, steps, new, deferred, selector_when)
                            if (deferred or new) and ((fresh := self._values(m, intent, steps)) != values or deferred):
                                values, generations = fresh, self._request(m, fresh)
                            elif isinstance(intent, intents.SetLowBlueLight):
                                generations = self._request(m, values)
                            ready = time.monotonic()
                            ok = await self._execute(m, intent, steps, generations, values)
                            current = self.identity.current
                            if also := intents.also_changed(current, intent, mode):
                                await self.read([query for read in also for query in self._queries(current, read)])
                        _LOGGER.debug(
                            "%s: %s took %.2fs (%.2fs before its first write)",
                            self.link.address,
                            type(intent).__name__,
                            time.monotonic() - started,
                            ready - started,
                        )
                        return ok
                    except BaseException as err:
                        await self._failed_submission(intent, attempts, generations, err)
                        raise
                else:
                    self.state.withdraw(generations)
        except asyncio.CancelledError:
            if attempts is None:
                self.state.withdraw(generations)
            raise
        finally:
            self.state.finish(generations)
            if self._latest.get(key) is token:
                del self._latest[key]
        return False

    async def _failed_submission(
        self, intent: Intent, attempts: int | None, generations: dict[FieldKey, int], error: BaseException
    ) -> None:
        configured = isinstance(intent, intents.SetRegister) and intent.register is Register.CONFIGURED_STRINGS
        if configured or attempts in (None, self._mutation_attempts):
            self.state.withdraw(generations)
        if attempts is not None and (
            configured
            or (
                attempts != self._mutation_attempts
                and isinstance(error, asyncio.CancelledError)
                and isinstance(intent, intents.SetLightCount)
            )
        ):
            await self.link.release()  # the next geometry-dependent write must reread the count

    def _request(self, m: Model, values: Mapping[FieldKey, object]) -> dict[FieldKey, int]:
        guarded: set[FieldKey] = {key for key in values if key in {"low_blue_light_enabled", "low_blue_light_level"}}
        if m.commands.writers.part_mask:
            guarded.update(key for key in values if isinstance(key, tuple) and key[0] == "part")
        if m.status.part_dialect is PartDialect.INDEXED:
            guarded.update(key for key in values if isinstance(key, tuple) and key[0] == "part")
        return self.state.request(values, guarded=guarded or None)

    def check(self, intent: Intent) -> None:
        """Build an intent as `submit` would, sending nothing: raises what it would refuse."""
        m = self.identity.current
        if isinstance(intent, intents.VideoIntent) and m.video is not None and m.video.fresh_mode:
            self._inline_steps(m, intent)
            return
        self._built(m, intents.complete(intent, self.state.reported, self.saved, model=m))

    def _inline_steps(
        self, m: Model, intent: intents.VideoIntent
    ) -> tuple[list[tuple[Intent, list[bytes]]], dict[FieldKey, object]]:
        steps = [
            item
            for setting in intents.check_video(m, intent)
            for item in self._built(m, intents.complete(setting, self.state.reported, self.saved, model=m))
        ]
        return steps, {key: value for step, _frames in steps for key, value in self._fields(m, step).items()}

    async def _read_inline_video(self) -> InlineVideoState | intents.PictureSettings | None:
        fresh = await self.read([Query(Read.COLOUR_MODE)], once=True)
        observed = fresh.get("video_inline")
        mode = fresh.get("mode")
        if isinstance(observed, InlineVideoState) and mode == ("video", observed.source):
            return observed
        m = self.identity.current
        if (
            m.video is not None
            and not m.video.inline_zones
            and m.video.fresh_mode
            and isinstance(mode, tuple)
            and mode[0] == "video"
        ):
            target = intents.picture_video_settings(
                *(fresh.get(f"video_{name}") for name in (m.video.picture_field, *intents.PICTURE_PARAMETERS))
            )
            if mode[1] in {item.source for item in m.video.modes} and target is not None:
                return target
            return None
        match mode:
            case ("static" | "scene" | "diy" | "music", _):
                return None
        raise ValueError("video needs a fresh complete video reply or a recognised non-video mode")

    async def _confirm_inline_video(self, values: Mapping[FieldKey, object]) -> bool:
        fresh = await self.read([Query(Read.COLOUR_MODE)], once=True)
        return all(fresh.get(key) == value for key, value in values.items())

    def _video_target(
        self, m: Model, intent: intents.VideoIntent, observed: InlineVideoState | intents.PictureSettings | None
    ) -> tuple[list[bytes], dict[FieldKey, object]]:
        if m.video is not None and m.video.inline_zones:
            if isinstance(observed, intents.PictureSettings):
                raise ValueError("video layout changed while connecting; retry")
            target, frames, _remaining = intents.inline_video(m, intent, observed)
            return frames, {"mode": ("video", target.source), "video_inline": target}
        if isinstance(observed, InlineVideoState):
            raise ValueError("video layout changed while connecting; retry")
        picture, frames, _remaining = intents.picture_capture_video(m, intent, observed)
        assert m.video is not None
        return frames, {
            "mode": ("video", intents.video_source(m, intent.mode)),
            f"video_{m.video.picture_field}": picture.capture,
            **{f"video_{name}": getattr(picture, name) for name in intents.PICTURE_PARAMETERS},
        }

    def _rebuild_inline_steps(
        self, m: Model, steps: list[tuple[Intent, list[bytes]]], values: Mapping[FieldKey, object]
    ) -> list[tuple[Intent, list[bytes]]]:
        rebuilt = self._build_steps(m, (step for step, _frames in steps))
        if values != {key: value for step, _frames in rebuilt for key, value in self._fields(m, step).items()}:
            raise ValueError("video setting identity changed while connecting; retry")
        return rebuilt

    async def _submit_inline_video(
        self, intent: intents.VideoIntent, owner: object, when: Callable[[], bool] | None
    ) -> bool:
        m = self.identity.current
        requested_mode = intents.leaves(m, intent)
        if requested_mode is None:
            raise ValueError("inline video mode is not available")
        extra_steps, extra_values = self._inline_steps(m, intent)
        generations = self.state.request({"mode": requested_mode, **extra_values})
        attempted = False
        extras_started = False
        key = _inline_control(intent)
        token = self._latest[key] = object()
        try:
            async with self._lock:
                if self._latest.get(key) is not token or (when is not None and not when()):
                    return False
                self.owner = owner
                # An earlier timed-out mode query has no transaction ID. Retire that subscription before the read.
                await self.link.release()
                try:
                    async with self.link.session():
                        await self._read_identity()
                        if self.identity.missing:
                            raise ValueError("inline video identity is incomplete")
                        m = self.identity.current
                        observed = await self._read_inline_video()
                        frames, values = self._video_target(m, intent, observed)
                        if requested_mode != values["mode"]:
                            raise ValueError("video mode changed while connecting; retry")
                        extra_steps = self._rebuild_inline_steps(m, extra_steps, extra_values)
                        if self._latest.get(key) is not token or (when is not None and not when()):
                            return False
                        generations.update(
                            self.state.request({key: value for key, value in values.items() if key != "mode"})
                        )
                        self.state.guard({key: generations[key] for key in values})
                        attempted = True
                        events = await self._send(frames, m.pacing.reply)
                        if any(isinstance(event, Ack) and not event.ok for event in events):
                            self.state.withdraw(generations)
                            raise RejectedError(f"{m.sku} refused video")
                        if not await self._confirm_inline_video(values):
                            return False
                        self.state.confirm({key: generations[key] for key in values})
                        extras_started = True
                        extra_generations = {key: generations[key] for key in extra_values}
                        return await self._execute(m, intent, extra_steps, extra_generations, extra_values)
                finally:
                    await self.link.release()
        finally:
            if not attempted:
                self.state.withdraw(generations)
            elif not extras_started:
                self.state.withdraw({key: generations[key] for key in extra_values})
            self.state.finish(generations)
            if self._latest.get(key) is token:
                del self._latest[key]

    def _ready_model(self, m: Model, intent: Intent, new: bool, deferred: bool) -> tuple[Model, bool]:
        if self.model.require_named_protocol_id and not isinstance(intent, Query):
            if missing := self.identity.missing:
                raise ValueError(f"incomplete command identity: {', '.join(missing)}")
            deferred = deferred or m is not self.identity.current
        return (self.identity.current if new or deferred else m), deferred

    def _ready_steps(
        self,
        m: Model,
        intent: Intent,
        steps: list[tuple[Intent, list[bytes]]],
        new: bool,
        deferred: bool,
        selector_when: Callable[[], bool] | None,
    ) -> tuple[Intent, list[tuple[Intent, list[bytes]]]]:
        if new and isinstance(intent, intents.VideoIntent) and m.video is not None and m.video.fresh_mode:
            raise ValueError("inline video identity changed while connecting; retry")
        if (
            isinstance(intent, intents.MusicIntent)
            and intent.sensitivity_only
            and (new or selector_when is None or not selector_when())
        ):
            intent = replace(intent, sensitivity_only=False)
            deferred = True
        if deferred:
            steps = self._built(m, intent)
        elif new:
            steps = self._build_steps(m, [step for step, _frames in steps])
        return intent, steps

    def _build_under_lock(self, intent: Intent) -> bool:
        if isinstance(intent, intents.CalibrateWhiteBalance):
            return True
        if not isinstance(self.model.geometry.sections, SectionLayout):
            return False
        if isinstance(intent, intents.PutBack):
            return intent.snapshot.effect is None or isinstance(intent.snapshot.effect, intents.MusicIntent)
        return isinstance(
            intent,
            intents.Colour
            | intents.ColourTemp
            | intents.SegmentColour
            | intents.SegmentColourTemp
            | intents.SegmentBrightness
            | intents.LayeredEffect
            | intents.MusicIntent,
        )

    def _built(self, m: Model, intent: Intent) -> list[tuple[Intent, list[bytes]]]:
        return self._build_steps(m, intents.steps(m, intent, self.state.reported, self.saved))

    def _build_steps(self, m: Model, every: Iterable[Intent]) -> list[tuple[Intent, list[bytes]]]:
        built: list[tuple[Intent, list[bytes]]] = []
        for step in every:
            if isinstance(step, intents.PartPower) and m.commands.writers.part_mask is not None:
                part_mask_bits(m.parts)
                if Read.PARTS not in m.reads or Read.PARTS in m.status.bulk:
                    raise ValueError("combined part writes need a standalone part read")
                bit = 1 << intents.lamp_part(m, step.key).enable
                intents.frames(m, intents.PartPower(step.key, step.on, bit if step.on else 0))
                built.append((step, []))
            else:
                built.append((step, intents.frames(m, step, defer_edges=True)))
        return built

    async def refresh(self) -> None:
        """The routine poll. A new connection reads everything, identity first, as the reference does: a firmware
        update reboots the lamp, which ends the link. A held one reads what is due, and everything once power changed
        outside the integration."""
        async with self._lock, self.link.session() as new:
            if new:
                await self._read_identity()
                await self._recover_state()
            elif not self.identity.missing and (self._reread or await self._rereads(self._due())):
                await self._recover_state()
        self.state.settle()

    async def _recover_state(self) -> None:
        """Read the model's connect state in order after identity is known."""
        if self.identity.missing:
            return
        fresh: dict[FieldKey, object] = {}
        done: set[Read] = set()
        while (step := self._next_state_read(done)) is not None:
            done.add(step.read)
            fresh |= await self.read(self._queries(self.identity.current, step.read), once=step.optional)
        if self.identity.missing:
            return
        m = self.identity.current
        now = time.monotonic()
        self._reread = False
        self._state_due = now + m.pacing.state_poll
        self._segments_due = now + m.pacing.segment_poll
        # Settings change only by command: read them on a new link, and after power changed outside the integration.
        combined = any(intents.combined_query(m, read) for read in done)
        await self.read(
            [
                Query(read)
                for read in m.setting_reads
                if not (
                    (combined and m.status.bulk_partial and read in m.bulk_domains)
                    or (read is Read.GRADUAL and read in m.status.bulk and read.value in fresh)
                )
            ]
        )

    async def _read_identity(self) -> None:
        """The connect reads that say who the lamp is, in their order."""
        self.identity.wifi_firmware = self.identity.wifi_hardware = None
        try:
            for step in self.identity.model.status.connect:
                if step.read in IDENTITY_READS:
                    queries = self._queries(self.identity.current, step.read)
                    if step.reply_interval is None:
                        await self.read(queries, once=step.optional)
                    else:
                        for query in queries:
                            (frame,) = intents.frames(self.identity.current, query)
                            await self._wait_for_identity_reply(query.read, frame, step.reply_interval)
        except asyncio.CancelledError:
            await self.link.release()
            raise

    async def _wait_for_identity_reply(self, read: Read, frame: bytes, interval: float) -> None:
        key = (read.value, 0)
        waiter = self._waiters[key] = asyncio.get_running_loop().create_future()
        try:
            while not waiter.done() and self.link.connected:
                try:
                    async with asyncio.timeout(interval):
                        for attempt in range(_QUERY_SEND_RETRIES + 1):
                            if attempt:
                                await asyncio.sleep(_QUERY_SEND_RETRY_DELAY)
                            if waiter.done() or await self.link.write(frame, retryable_query=True):
                                break
                        await asyncio.shield(waiter)
                except TimeoutError:
                    pass
            if not waiter.done() or not isinstance(waiter.result(), Reply):
                raise UnansweredError(f"disconnected waiting for {read}")
            self._misses = 0
        finally:
            self._waiters.pop(key, None)

    def _next_state_read(self, done: set[Read]) -> ConnectRead | None:
        return next(
            (
                step
                for step in self.identity.current.status.connect
                if step.read not in done and step.read not in IDENTITY_READS
            ),
            None,
        )

    def power_changed_outside(self) -> None:
        """As after a poll that saw power change: everything is read at the next poll, where the model says so."""
        self._reread = Reread.POWER_CHANGED_OUTSIDE in self.identity.current.status.reread_on

    def _due(self) -> list[Query]:
        """What the model polls whose clock has come round: power on every poll by default; brightness and mode, then
        the segment pages, when their clocks do."""
        m = self.identity.current
        now, pacing = time.monotonic(), m.pacing
        due = {Clock.EVERY_POLL}
        if now >= self._state_due:
            self._state_due = now + pacing.state_poll
            due.add(Clock.STATE)
        if now >= self._segments_due:
            self._segments_due = now + pacing.segment_poll
            due.add(Clock.SEGMENTS)
        return [query for step in m.status.polled if step.clock in due for query in self._queries(m, step.read)]

    @staticmethod
    def _queries(m: Model, read: Read) -> list[Query]:
        if read is Read.SEGMENTS and Read.SEGMENTS not in m.status.bulk:
            return [Query(Read.SEGMENTS, group) for group in _groups(m, range(1, m.segments + 1))]
        return [Query(read)]

    async def _rereads(self, queries: list[Query]) -> bool:
        """Read the queries; whether they show an event after which the model reads everything again: power other
        than last observed."""
        before = self.state.field("power").observed
        return self._power_changed(before, await self.read(queries))

    def _power_changed(self, before: object, fresh: Mapping[FieldKey, object]) -> bool:
        """Whether fresh replies show power changed outside the integration, where the model reads everything again."""
        changed = before is not None and "power" in fresh and fresh["power"] != before
        return changed and Reread.POWER_CHANGED_OUTSIDE in self.identity.current.status.reread_on

    def cancel(self) -> None:
        if self._recovery is not None:
            self._recovery.cancel()

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[bool]:
        """A new link recovers state after the command, outside the caller, so the service call returns once the
        command lands; the caller reads identity first."""
        async with self.link.session() as new:
            yield new
            if new and (self._recovery is None or self._recovery.done()):
                # Not started eagerly: the call's next command takes the free lock first, so recovery follows the call.
                self._recovery = self.link.hass.async_create_task(
                    self._recover_after(), "govee state recovery", eager_start=False
                )

    async def _recover_after(self) -> None:
        """Queued behind the lock, so waiting commands go first; a link closed meanwhile is not reopened for it."""
        try:
            async with self._lock:
                if not self.link.connected:
                    return  # the next session is new and recovers then
                async with self.link.session():
                    await self._recover_state()  # the command opened this link, reading identity
        except (BleakError, TimeoutError) as err:
            _LOGGER.debug("%s: state recovery failed: %s", self.link.address, err)

    async def _execute(
        self,
        m: Model,
        intent: Intent,
        steps: list[tuple[Intent, list[bytes]]],
        generations: dict[FieldKey, int],
        values: Mapping[FieldKey, object],
    ) -> bool:
        covered: set[FieldKey] = set()
        confirmed = True
        try:
            for step, frames in steps:
                # A step answers for the values it leaves as the request's: not one a later step replaces.
                keys = [key for key, value in self._fields(m, step).items() if values[key] == value]
                owned = {k: generations[k] for k in keys}
                covered.update(keys)
                confirmed = await self._execute_step(m, step, frames, owned, {k: values[k] for k in keys}) and confirmed
        except BaseException:
            self.state.withdraw({k: generations[k] for k in values.keys() - covered})  # what was never sent
            raise
        if rest := values.keys() - covered:  # what the request's own evidence shows, such as the effect it left
            evidence = intents.evidence(m, intent)
            confirmed = (
                await self._confirm(m, evidence, {k: generations[k] for k in rest}, {k: values[k] for k in rest})
                and confirmed
            )
        return confirmed

    async def _execute_step(
        self,
        m: Model,
        intent: Intent,
        frames: list[bytes],
        generations: dict[FieldKey, int],
        values: Mapping[FieldKey, object],
    ) -> bool:
        if isinstance(intent, intents.CalibrateWhiteBalance):
            await self._calibrate_white_balance(m, frames)
            return True
        ack_each = isinstance(intent, intents.SetLightCount)
        combined = isinstance(intent, intents.PartPower) and m.commands.writers.part_mask is not None
        if combined:
            self.state.guard(generations)
        attempts = self._mutation_attempts
        try:
            frames, expected = await self._prepare_step(m, intent, frames, values)
            events = await self._send_step(m, intent, frames, ack_each=ack_each)
        except RejectedError as err:
            # Frame 0 (`start`) refused means calibration mode was never entered.
            if ack_each and self._mutation_attempts > attempts + 1 and self.link.connected:
                await self._cancel_light_count(m)
            self.state.withdraw(generations)  # nothing started it
            raise err
        except UnansweredError:
            if ack_each and self._mutation_attempts > attempts and self.link.connected:
                await self._cancel_light_count(m)
            if self._mutation_attempts == attempts or not any(self.state.field(key).pending for key in generations):
                self.state.withdraw(generations)  # nothing started it
            raise
        except BaseException:
            if self._mutation_attempts == attempts:
                self.state.withdraw(generations)
            if ack_each and self._mutation_attempts > attempts and self.link.connected:
                await self._cancel_light_count(m)
                self.state.withdraw(generations)
            raise
        acks = [event for event in events if isinstance(event, Ack)]
        if any(not ack.ok for ack in acks):
            self.state.withdraw(generations)
            raise RejectedError(f"{m.sku} refused {type(intent).__name__}")
        if combined:
            self.state.require(generations, expected)
        if isinstance(intent, intents.Scene):
            self.state.scene = intent.key
        acknowledged = bool(acks) and len(acks) == sum(key is not None for key in status.reply_keys(m, frames))
        if isinstance(intent, intents.SwapParts) and not acknowledged:
            raise UnansweredError("the swap may have happened but was not acknowledged")
        if acknowledged:
            self._delivered(intent, values, expected)
        if (evidence := intents.evidence(m, intent)) == ACK:
            if acknowledged:
                self.state.confirm(generations)
            return acknowledged
        confirmed = await self._confirm(m, evidence, generations, expected)
        if evidence is Read.CONFIGURED_STRINGS:
            await self._refresh_configured_segments(confirmed)
        if ack_each and not confirmed and self.link.connected:
            await self._cancel_light_count(m)
        return confirmed

    async def _calibrate_white_balance(self, model: Model, frames: list[bytes]) -> None:
        key = status.CALIBRATION_COMPLETE
        completed = self._waiters[key] = asyncio.get_running_loop().create_future()
        try:
            (ack,) = await self._send(frames, model.pacing.reply)
            if isinstance(ack, Ack) and not ack.ok:
                raise RejectedError("the lamp refused white balance calibration")
            async with asyncio.timeout(_CALIBRATION_COMPLETION_TIMEOUT):
                if await completed is not None:
                    return
            raise TimeoutError("subscription ended before calibration completed")
        except (BleakError, TimeoutError) as err:
            await self.link.release()
            raise CalibrationUncertainError("white balance calibration completion is unknown") from err
        except asyncio.CancelledError:
            await self.link.release()
            raise
        finally:
            self._waiters.pop(key, None)

    def _delivered(
        self, intent: Intent, values: Mapping[FieldKey, object], expected: Mapping[FieldKey, object]
    ) -> None:
        self.state.delivered(values)
        if isinstance(intent, intents.SetLowBlueLight) and type(level := expected.get("low_blue_light_level")) is int:
            self._low_blue_level = level

    async def _refresh_configured_segments(self, confirmed: bool) -> None:
        if not confirmed:
            raise UnansweredError("the lamp did not confirm the configured strings")
        await self.read(self._queries(self.identity.current, Read.SEGMENTS), once=True)

    async def _prepare_step(
        self, m: Model, intent: Intent, frames: list[bytes], values: Mapping[FieldKey, object]
    ) -> tuple[list[bytes], Mapping[FieldKey, object]]:
        if isinstance(intent, intents.EdgeBrightness) and not frames:
            (query,) = intents.frames(m, Query(Read.RELATIVE_BRIGHTNESS))
            _, retained = await self._read_retained_edges(m, query)
            return intent.frames(m, retained), {**values, "retained_edge_pair": retained}
        if isinstance(intent, intents.SetLowBlueLight) and intent.level is None:
            spec = m.control_spec(Control.LOW_BLUE_LIGHT)
            assert isinstance(spec, LowBlueLightSpec)
            cached: object = self._low_blue_level
            if cached is None:
                cached = self.state.remembered.get("low_blue_light_level")
            level = cached if isinstance(cached, int) and not isinstance(cached, bool) else spec.default_level
            return [intents.low_blue_light_frame(m, intent.enabled, level)], {**values, "low_blue_light_level": level}
        if not isinstance(intent, intents.PartPower) or m.commands.writers.part_mask is None:
            return frames, values
        fresh = await self.read([Query(Read.PARTS)], once=True)
        keys = [("part", part.enable) for part in m.parts]
        if any(type(fresh.get(key)) is not bool for key in keys):
            await self.link.release()
            raise UnansweredError("part state is unavailable or has an unknown mask")
        expected: dict[FieldKey, object] = {key: fresh[key] for key in keys}
        expected.update(values)
        mask = sum(1 << key[1] for key in keys if expected[key])
        return intents.frames(m, intents.PartPower(intent.key, intent.on, mask)), expected

    async def _send_step(
        self, m: Model, intent: Intent, frames: list[bytes], *, ack_each: bool
    ) -> list[Ack | Reply | None]:
        if not isinstance(intent, intents.SwapParts):
            template_ack = (
                isinstance(intent, intents.LayeredEffect) and m.effects[EffectKind.LAYERED].layered_ack_prefix
            )
            dreamview_ack = (
                isinstance(intent, intents.DREAMVIEW_INTENTS)
                and m.dreamview is not None
                and m.dreamview.max_members is None
            )
            events = await self._send(
                frames,
                m.pacing.reply,
                ack_each=ack_each,
                template_ack=template_ack,
                retire_unanswered=dreamview_ack
                or (isinstance(intent, intents.PartPower) and m.status.part_dialect is PartDialect.INDEXED),
            )
            if dreamview_ack and not all(isinstance(event, Ack) for event in events):
                raise UnansweredError("DreamView setting was not acknowledged")
            return events
        self.state.invalidate_appearance()
        try:
            return await self._send(frames, m.pacing.reply, ack_each=ack_each)
        finally:
            if self.link.connected:
                with suppress(BleakError, TimeoutError):
                    reads = (read for read in (Read.COLOUR_MODE, Read.SEGMENTS) if read in m.reads)
                    await self.read([query for read in reads for query in self._queries(m, read)], once=True)

    async def _confirm(
        self, m: Model, evidence: Evidence | None, generations: dict[FieldKey, int], values: Mapping[FieldKey, object]
    ) -> bool:
        """Read what confirms a write. A mismatch earns one re-read, never acceptance; without a matching fresh reply
        the value stays requested."""
        if evidence is None or evidence == ACK or not values:
            return True
        queries = _checks(m, evidence, values)
        try:
            for _attempt in range(_READS_PER_CHECK):
                fresh = await self.read(queries)
                if all(key in fresh and self.state.matches(key, value, fresh[key]) for key, value in values.items()):
                    self.state.confirm(generations)
                    return not self.state.requires_fresh_position(evidence) or self.state.confirmed(generations)
        except UnansweredError:
            return False  # the write was sent; the value stays requested until the next connection reads it
        return False

    async def read(self, queries: list[Query], *, once: bool = False) -> dict[FieldKey, object]:
        """Send queries and return the fields their replies carried. An unanswered query is sent again until it is
        answered; too many misses in a row end the link, so setup or the next poll retries.
        Sent `once`, an unanswered query is left unanswered."""
        # Queries use the identity read so far: the declared model reads identity itself.
        sends = [(query, frame) for query in queries for frame in intents.frames(self.identity.current, query)]
        fresh: dict[FieldKey, object] = {}
        for query, frame in sends:
            model = self.identity.current
            if query.read is model.edge_evidence:
                reply, _pair = await self._read_retained_edges(model, frame)
                fresh.update(reply.fields)
                continue
            required = _combined(model, query.read)
            while (
                not _answered(
                    event := (await self._send([frame], self.identity.current.pacing.read, required=required))[0]
                )
                and not once
            ):
                self._misses += 1
                if self._misses > MISSES_BEFORE_DROP:
                    self._misses = 0
                    await self.link.release()
                    raise UnansweredError(f"no reply to its {query.read.replace('_', ' ')} query")
            if isinstance(event, Reply):
                fresh.update(event.fields)
        return fresh

    async def _read_retained_edges(self, m: Model, query: bytes) -> tuple[Reply, bytes]:
        (reply,) = await self._send([query], m.pacing.read, retire_unanswered=True)
        if isinstance(reply, Reply) and isinstance(pair := reply.fields.get("retained_edge_pair"), bytes):
            return reply, pair
        raise UnansweredError("relative brightness needs a fresh complete edge reply")

    async def _cancel_light_count(self, m: Model) -> None:
        with suppress(BleakError, TimeoutError, RejectedError, UnansweredError):
            await self._send([intents.cancel_light_count(m)], m.pacing.reply)

    def _arm(self, key: ReplyKey | None) -> asyncio.Future[Ack | Reply | None] | None:
        if key is None:
            return None
        waiter = self._waiters[key] = asyncio.get_running_loop().create_future()
        if key[:2] == ("ack", A3_PREFIX):
            trace_a3(self.link.generation, "waiter_armed", subtype=int(key[2]))
        return waiter

    async def _send(
        self,
        frames: list[bytes],
        wait: float,
        *,
        ack_each: bool = False,
        template_ack: bool = False,
        retire_unanswered: bool = False,
        required: frozenset[FieldKey] = frozenset(),
    ) -> list[Ack | Reply | None]:
        """Write frames in order, each waiting up to `wait` seconds for its own reply, registered before the write.
        Nothing after an upload goes out until the lamp accepts it."""
        events: list[Ack | Reply | None] = []
        after_a1 = False
        for index, (frame, key) in enumerate(
            zip(frames, status.reply_keys(self.identity.current, frames), strict=True)
        ):
            if frame[0] == A1_PREFIX or (after_a1 and frame[0] == COMMAND_PREFIX):
                await asyncio.sleep(A1_WRITE_DELAY)
            waiter = self._arm(key)
            asking = frame[0] == BULK_PREFIX
            a1_trailer = frame[0] == A1_PREFIX and waiter is not None
            upload_ack = key is not None and key[0] == "ack" and key[1] in _UPLOADS
            event = None
            try:
                if asking:
                    self._bulk.ask(True)
                sent = time.monotonic()
                if frame[0] not in (QUERY_PREFIX, BULK_PREFIX):
                    self._mutation_attempts += (
                        1  # a backend interrupted during the write may already have transmitted it
                    )
                await self.link.write(frame)
                event = await self._wait_for_reply(waiter, wait)
                if frame[0] == A3_PREFIX and waiter is not None and event is None:
                    trace_a3(self.link.generation, "wait_ended", reason="timeout" if waiter.cancelled() else "reset")
                if template_ack and key == ("ack", A3_PREFIX, 2) and isinstance(event, Ack):
                    event = Ack(event.key, event.template_ok is True)
                if required and isinstance(event, Reply) and not required <= event.fields.keys():
                    event = None  # a combined reply without everything asked of it
                if _answered(event):
                    self._misses = 0
                _LOGGER.debug(
                    "%s: frame %s answered=%s in %.2fs",
                    self.link.address,
                    frame.hex(),
                    event is not None,
                    time.monotonic() - sent,
                )
            finally:
                if asking:
                    self._bulk.ask(False)
                if key is not None and self._waiters.get(key) is waiter:
                    del self._waiters[key]
                if (upload_ack or retire_unanswered) and event is None:
                    await self.link.release()  # a late opcode-only reply cannot identify the next attempt
            events.append(event)
            if ack_each and key is not None and key[0] == "ack":
                if isinstance(event, Ack) and not event.ok:
                    raise RejectedError("the lamp refused the command")
                if event is None and index < len(frames) - 1:
                    raise UnansweredError("the lamp did not acknowledge the command")
            if upload_ack:
                if event is None:
                    raise UnansweredError("the lamp did not acknowledge the upload")
                if isinstance(event, Ack) and not event.ok:
                    raise RejectedError("the lamp refused the upload")
            after_a1 = a1_trailer
            if (delay := self.identity.current.pacing.write_delay) > 0:
                await asyncio.sleep(delay)
        return events

    @staticmethod
    async def _wait_for_reply(waiter: asyncio.Future[Ack | Reply | None] | None, wait: float) -> Ack | Reply | None:
        if waiter is None:
            return None
        try:
            async with asyncio.timeout(wait):
                return await waiter
        except TimeoutError:
            return None

    def _values(self, m: Model, intent: Intent, steps: list[tuple[Intent, list[bytes]]]) -> dict[FieldKey, object]:
        """What a request leaves the lamp reporting: each step's values, the later one where two name the same, and
        for putting back the static appearance, the static mode the effect is left for."""
        values = {key: value for step, _frames in steps for key, value in self._fields(m, step).items()}
        if isinstance(intent, intents.PutBack) and intent.snapshot.effect is None and Read.COLOUR_MODE in m.reads:
            values["mode"] = ("static", None)
        return values

    def _fields(self, m: Model, intent: Intent) -> dict[FieldKey, object]:
        """The field values an intent requests, in the form replies report them."""
        cmd = m.commands
        every = range(1, m.segments + 1)
        match intent:
            case intents.Power(on):
                return {"power": on}
            case intents.Brightness(percent):  # what the lamp will report back
                return {"brightness": cmd.brightness_reply(cmd.brightness(percent))}
            case intents.Colour(rgb):
                return {("colour", n): rgb for n in every}
            case intents.ColourTemp(kelvin):
                return {("colour", n): cmd.kelvin(kelvin)[0] for n in every}
            case intents.SegmentColour(groups):
                return {("colour", n): rgb for segments, rgb in groups for n in segments}
            case intents.SegmentBrightness(segments, percent):
                return {("level", n): percent for n in segments}
            case intents.SegmentColourTemp(segments, kelvin):
                return {("colour", n): cmd.kelvin(kelvin)[0] for n in intents.kelvin_segments(m, segments)}
            case intents.PartPower(key, on):
                return {("part", intents.lamp_part(m, key).enable): on}
            case intents.SetRegister(register, value):
                return {register.value: value}
            case intents.SetLightCount(count):
                return {Read.PHYSICAL_IC_COUNT.value: count}
            case intents.SetLowBlueLight(enabled, level):
                result: dict[FieldKey, object] = {"low_blue_light_enabled": enabled}
                if level is not None:
                    result["low_blue_light_level"] = level
                return result
            case intents.VideoIntent() if m.video is not None:
                return {"mode": intents.leaves(m, intent), **intents.setting_fields(m, intent)}
            case (
                intents.WhiteBalance()
                | intents.EdgeBrightness()
                | intents.BlankScreen()
                | intents.BlackBorder()
                | intents.HdrContrast()
            ):
                return intents.setting_fields(m, intent)
            case _ if isinstance(intent, intents.DREAMVIEW_INTENTS):
                return intents.setting_fields(m, intent)
        mode = intents.leaves(m, intent)
        return {} if mode is None else {"mode": mode}


def _groups(m: Model, segments: Iterable[int]) -> list[int]:
    size = m.status.page_size
    return sorted({(n - 1) // size + 1 for n in segments})


def _checks(m: Model, evidence: Evidence | None, values: Mapping[FieldKey, object]) -> list[Query]:
    """The reads that confirm a write, when a read does."""
    if evidence is None or evidence == ACK:
        return []
    if evidence == Read.SEGMENTS and Read.SEGMENTS not in m.status.bulk:
        queries = [
            Query(Read.SEGMENTS, group) for group in _groups(m, (key[1] for key in values if isinstance(key, tuple)))
        ]
        return [Query(Read.COLOUR_MODE), *queries] if m.status.kelvin_bars else queries
    return [Query(evidence)]


def _inline_control(intent: intents.VideoIntent) -> Hashable:
    zones = tuple(i for i, value in enumerate(intent.inline_zones or ()) if value is not None)
    return (
        "inline_video",
        intent.whole_screen is not None or intent.submode is not None or intent.picture_style is not None,
        intent.saturation is not None,
        intent.sound_effects is not None,
        intent.softness is not None,
        zones,
        tuple(type(setting) for setting in intent.settings),
    )


def _control(intent: Intent) -> Hashable:
    """Requests for the same control coalesce; RGB and Kelvin are one colour control."""
    match intent:
        case intents.SwapParts() | intents.CalibrateWhiteBalance():
            return object()  # Each press is an action, not a replaceable setting.
        case intents.Colour() | intents.ColourTemp():
            return "colour"
        case intents.SegmentColour(groups):
            return "segment_colour", tuple(segments for segments, _rgb in groups)
        case intents.SegmentColourTemp(segments):
            return "segment_colour", (segments,)
        case intents.SegmentBrightness(segments):
            return "segment_level", segments
        case intents.PartPower(key):
            return "part", key
        case intents.MusicIntent(colour_target=target) if target is not None:
            return "music_colour_target", target
        case intents.SetRegister(register):
            return "register", register
    return type(intent).__name__


def _combined(m: Model, read: Read) -> frozenset[FieldKey]:
    """What a combined read must carry to count as answered."""
    if m.status.bulk_partial or not intents.combined_query(m, read):
        return frozenset()
    segments = {("colour", n) for n in range(1, m.segments + 1)} if Read.SEGMENTS in m.status.bulk else set()
    gradual = {Read.GRADUAL.value} if Read.GRADUAL in m.bulk_domains else set()
    return frozenset({"mode", *segments, *gradual})


def _answered(event: Ack | Reply | None) -> bool:
    """A reply, and any version it carries is one that can be read: an unreadable version is no answer."""
    return event is not None and not (
        isinstance(event, Reply) and any(parse(v) is None for k, v in event.identity.items() if k not in COUNT_READS)
    )
