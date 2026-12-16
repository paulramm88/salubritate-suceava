"""Household collection schedules for Suceava county."""
import logging
from datetime import UTC, date, datetime, timedelta

from aiohttp import ClientError
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import BASE, BINS, DOMAIN

PLATFORMS = [Platform.SENSOR, Platform.CALENDAR]


async def fetch_feed(hass, village):
    """Read the village feed and reject expired or incompatible data."""
    try:
        async with async_get_clientsession(hass).get(
            f"{BASE}/{village}.json", timeout=15
        ) as response:
            response.raise_for_status()
            feed = await response.json()
        zone = await dt_util.async_get_time_zone("Europe/Bucharest")
        now = datetime.now(UTC)
        generated = datetime.fromisoformat(feed["generated_at"])
        if (feed["version"] != 1 or feed["id"] != village or not feed["village"]
                or feed["timezone"] != "Europe/Bucharest"
                or date.fromisoformat(feed["through"]) < now.astimezone(zone).date()
                or not timedelta(minutes=-10) <= now - generated <= timedelta(hours=48)):
            raise ValueError("Invalid or outdated schedule")
        rows = []
        for pickup in feed["pickups"]:
            day = date.fromisoformat(pickup["date"])
            bins = tuple(pickup["bins"])
            scope = pickup["scope"]
            if (not bins or any(b not in BINS for b in bins)
                    or scope not in ("door", "point")):
                raise ValueError("Invalid pickup")
            rows.append((day, scope, bins))
        if not rows:
            raise ValueError("Empty schedule")
        return {"rows": sorted(rows), "generated": generated, "zone": zone,
                "projected": {date.fromisoformat(p["date"]) for p in feed["pickups"]
                              if p.get("projected") is True},
                "name": feed["village"], "operator": feed.get("operator", "Ritmic"),
                "note": feed.get("note", ""), "source": feed["source"]}
    except (ClientError, TimeoutError, ValueError, TypeError, KeyError) as err:
        raise UpdateFailed("Collection schedule unavailable or outdated") from err


async def local_feed(data):
    """Keep privately confirmed dates on the device, independent of the public API."""
    zone = await dt_util.async_get_time_zone("Europe/Bucharest")
    now = datetime.now(UTC)
    start = now.astimezone(zone).date()
    events = {}
    for key, (anchor, interval) in data["manual"].items():
        day = date.fromisoformat(anchor)
        if day < start:
            day += timedelta(days=((start - day).days + interval - 1) // interval * interval)
        while day < start + timedelta(days=120):
            scope = "point" if key == "green" else "door"
            events.setdefault((day, scope), []).append(key)
            day += timedelta(days=interval)
    rows = [(day, scope, tuple(events[day, scope])) for day, scope in sorted(events)]
    return {"rows": rows, "generated": now, "zone": zone, "operator": data["operator"],
            "name": data["uat"], "note": "Program introdus manual", "source": "manual"}


async def async_setup_entry(hass, entry):
    village = entry.data["village"]
    async def update():
        if "manual" in entry.data:
            return await local_feed(entry.data)
        return await fetch_feed(hass, village)

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=f"{DOMAIN}_{village}", config_entry=entry,
        update_interval=timedelta(hours=1), update_method=update,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    @callback
    def rollover(instant):
        if instant.astimezone(coordinator.data["zone"]).hour == 0:
            coordinator.async_update_listeners()

    entry.async_on_unload(async_track_utc_time_change(hass, rollover, hour=[21, 22],
                                                      minute=0, second=0))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
