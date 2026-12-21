# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Contract for a single GPU. Units are %, bytes, °C, W, RPM and MHz."""
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol


@dataclass(frozen=True)
class Sample:
    """One device reading. Missing sensors are None, never a fabricated zero."""
    name: str
    usage: Optional[float]
    used: Optional[int] = None
    total: Optional[int] = None
    temp: Optional[float] = None
    watts: Optional[float] = None
    shared: bool = False
    estimated: bool = False


@dataclass(frozen=True)
class PanelSensors:
    """Optional readings requested without enumerating graphics clients."""
    hot: Optional[float] = None
    fan: Optional[int] = None
    core_mhz: Optional[float] = None


@dataclass(frozen=True)
class Details:
    """Only requested while a detail view is open."""
    # Per process: executable name, PID, busiest engine %, resident bytes.
    rows: list[tuple[str, int, Optional[float], Optional[int]]] = field(default_factory=list)
    engines: list[tuple[str, Optional[float]]] = field(default_factory=list)
    ready: bool = False
    hot: Optional[float] = None
    mem_temp: Optional[float] = None
    cap: Optional[float] = None
    fan: Optional[int] = None
    core_mhz: Optional[float] = None
    mem_mhz: Optional[float] = None
    issue: str = ""


class Backend(Protocol):
    def sample(self) -> Optional[Sample]:
        """Return None if unavailable. Never enumerate processes here."""
        ...

    def panel_sensors(self) -> PanelSensors:
        """Read the optional panel counters without collecting process details."""
        ...

    def details(self, process_name: Callable[[int], str]) -> Details:
        """Read optional sensors and processes, using process_name to resolve PIDs."""
        ...

    def reset(self) -> None:
        """Invalidate cached counters after a sampling gap or device change."""
        ...


Probe = Callable[[], Optional[Backend]]


@dataclass
class Discovery:
    """A driver may own a shared session for all the cards it returned."""
    cards: list = field(default_factory=list)
    issue: str = ""
    release: Optional[Callable[[], None]] = None
