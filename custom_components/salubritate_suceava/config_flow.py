"""Choose a municipality, then a locality or street when required."""
import re
from datetime import date, datetime, timedelta

from aiohttp import ClientError
try:
    import probatio as schema
except ImportError:
    import voluptuous as schema

from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import DateSelector
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from . import fetch_feed
from .const import BASE, DOMAIN


class SalubritateConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.areas = {}
        self.directory = {}
        self.zones = {}
        self.uat = None

    async def async_step_user(self, user_input=None):
        if not self.areas:
            try:
                async with async_get_clientsession(self.hass).get(
                    f"{BASE}/coverage.json", timeout=15
                ) as response:
                    response.raise_for_status()
                    directory = await response.json()
                for row in directory:
                    if not re.fullmatch(r"[a-z0-9-]+", row["id"]):
                        raise ValueError("Invalid municipality")
                    self.directory[row["uat"]] = row
                async with async_get_clientsession(self.hass).get(
                    f"{BASE}/index.json", timeout=15
                ) as response:
                    response.raise_for_status()
                    catalog = await response.json()
                for row in catalog:
                    if not re.fullmatch(r"[a-z0-9-]+", row["id"]):
                        raise ValueError("Invalid area ID")
                    self.areas.setdefault(row["uat"], {})[row["id"]] = row["name"]
                    for street in row.get("streets", []):
                        self.zones[row["id"] + "/" + street] = f"{street} · {row['name']}"
                if not self.areas or not self.directory:
                    raise ValueError("No areas")
            except (ClientError, TimeoutError, ValueError, TypeError, KeyError):
                return self.async_abort(reason="cannot_connect")

        if user_input is not None:
            self.uat = user_input["uat"]
            if self.directory[self.uat]["status"] in ("historical", "pending"):
                return await self.async_step_manual()
            if self.uat not in self.areas:
                return self.async_abort(reason="cannot_connect")
            if self.uat == "Suceava":
                return await self.async_step_street()
            if len(self.areas[self.uat]) > 1:
                return await self.async_step_area()
            return await self._create(next(iter(self.areas[self.uat])), "user")
        return self._form("user")

    async def async_step_area(self, user_input=None):
        if user_input is None:
            return self._form("area")
        return await self._create(user_input["village"].split("/")[0], "area")

    async def async_step_manual(self, user_input=None):
        area = self.directory[self.uat]
        errors = {}
        bins = ("black", "blue", "yellow", "green")
        if user_input is not None:
            zone = await dt_util.async_get_time_zone("Europe/Bucharest")
            latest = datetime.now(zone).date() + timedelta(days=119)
            manual = {}
            for key in bins:
                if user_input.get(key):
                    anchor = date.fromisoformat(user_input[key])
                    if anchor > latest:
                        errors[key] = "too_late"
                    manual[key] = [anchor.isoformat(), int(user_input[key + "_interval"])]
            if not errors:
                slug = "manual-" + area["id"]
                await self.async_set_unique_id(slug)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{area['operator']} · {self.uat} · manual",
                    data={"village": slug, "uat": self.uat, "operator": area["operator"],
                          "manual": manual},
                )
        fields = {}
        for key in bins:
            fields[(schema.Required if key == "black" else schema.Optional)(key)] = DateSelector()
            fields[schema.Required(key + "_interval", default="7" if key == "black" else "14")] = (
                schema.In(["7", "14", "21", "28"])
            )
        return self.async_show_form(
            step_id="manual", data_schema=schema.Schema(fields), errors=errors,
            description_placeholders={"operator": area["operator"], "uat": self.uat},
        )

    async def async_step_street(self, user_input=None):
        if user_input is None:
            return self._form("street")
        return await self._create(user_input["village"], "street")

    def _form(self, step, errors=None):
        if step == "user":
            key = "uat"
            choices = {name: f"{name} · {row['operator']}" +
                       ("" if row["status"] == "published" else " · manual")
                       for name, row in self.directory.items()}
        elif self.uat == "Rădăuți":
            key, choices = "village", {**self.areas[self.uat], **dict(sorted(self.zones.items()))}
        else:
            key, choices = "village", self.areas[self.uat]
        return self.async_show_form(
            step_id=step, errors=errors or {},
            data_schema=schema.Schema({schema.Required(key): schema.In(choices)}),
        )

    async def _create(self, slug, step):
        await self.async_set_unique_id(slug)
        self._abort_if_unique_id_configured()
        try:
            feed = await fetch_feed(self.hass, slug)
        except UpdateFailed:
            return self._form(step, {"base": "cannot_connect"})
        return self.async_create_entry(title=f"{feed['operator']} · {feed['name']}",
                                       data={"village": slug})
