"""Fixed charge/discharge limits for a direction-dependent power setpoint (fork).

The battery heating only starts when more charge power is requested than is
currently available (upstream issue #172). Up to 1.5.1 upstream limited the
setpoint to the available power; since 1.6.0 it allows any value up to the
wide ``max_value`` and leaves the rest to the device.

A device YAML can set the real limit of the device per direction instead:

    battery_power_setpoint:
      direction_entity: "battery_power_direction"
      direction_max_values:
        charge: 3600
        discharge: 2500

Without ``direction_max_values`` the upstream behaviour is unchanged.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

_LOGGER = logging.getLogger(__name__)


def _valid_limits(config: dict[str, Any]) -> dict[str, float]:
    """Return the configured limits that are positive numbers."""
    raw = config.get("direction_max_values")
    if not isinstance(raw, dict):
        return {}

    limits: dict[str, float] = {}
    for direction, value in raw.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            _LOGGER.debug(
                "Ignoring invalid direction_max_values entry %s=%r", direction, value
            )
            continue
        limits[str(direction)] = value
    return limits


def fixed_direction_max(
    config: dict[str, Any], get_direction: Callable[[str], str | None]
) -> float | None:
    """Return the fixed upper limit for the current direction.

    ``get_direction`` resolves the key of the direction entity to "charge" or
    "discharge"; it must be the lookup that also decides the written sign.
    Returns None if the entity has no valid ``direction_max_values``; the
    caller then keeps its own (upstream) logic. Without a known direction the
    largest configured limit applies. The result is never below ``min_value``.
    """
    limits = _valid_limits(config)
    if not limits:
        return None

    direction = None
    direction_entity = config.get("direction_entity")
    if direction_entity:
        direction = get_direction(direction_entity)

    limit = limits.get(direction, max(limits.values()))
    return max(limit, config.get("min_value", 0))
