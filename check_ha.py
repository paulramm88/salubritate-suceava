"""Exercise setup, entities and unload in a disposable Home Assistant instance."""
import asyncio
from datetime import UTC, date, datetime, timedelta
import logging
from pathlib import Path
import tempfile

from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

DOMAIN = "salubritate_suceava"


async def check(folder):
    hass = HomeAssistant(folder)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    try:
        assert await bootstrap.async_from_config_dict(
            {"homeassistant": {"time_zone": "Europe/Bucharest"},
             "http": {"server_host": "127.0.0.1"}}, hass
        )
        await hass.async_start()
        flow = hass.config_entries.flow

        async def configure(uat, slug=None):
            form = await flow.async_init(DOMAIN, context={"source": "user"})
            assert form["type"] == "form", form
            result = await flow.async_configure(form["flow_id"], {"uat": uat})
            if slug:
                assert result["step_id"] == ("street" if uat == "Suceava" else "area")
                result = await flow.async_configure(result["flow_id"], {"village": slug})
            return result

        result = await configure("Verești", "veresti")
        assert result["type"] == "create_entry", result
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.state.value == "loaded", entry.state
        entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        sensors = [hass.states.get(e.entity_id) for e in entities if e.domain == "sensor"]
        calendars = [hass.states.get(e.entity_id) for e in entities if e.domain == "calendar"]
        print([(s.entity_id, s.state) for s in sensors + calendars])
        assert len(sensors) == 5 and len(calendars) == 1
        for sensor in sensors:
            assert date.fromisoformat(sensor.state)
        assert calendars[0].attributes["all_day"]
        now = datetime.now(UTC)
        calendar_id = calendars[0].entity_id
        response = await hass.services.async_call(
            "calendar", "get_events",
            {"entity_id": calendar_id, "start_date_time": now.isoformat(),
             "end_date_time": (now + timedelta(days=30)).isoformat()},
            blocking=True, return_response=True,
        )
        events = response[calendar_id]["events"]
        assert events and all("sticlă" not in e["summary"] for e in events)
        assert any("Neagră" in e["summary"] for e in events)
        assert any("Galbenă" in e["summary"] for e in events)
        duplicate = await configure("Verești", "veresti")
        assert duplicate["reason"] == "already_configured", duplicate
        assert await hass.config_entries.async_unload(entry.entry_id)
        for uat, slug, count in (("Salcea", "plopeni", 5), ("Șcheia", "mihoveni", 4),
                                 ("Moara", None, 4), ("Suceava", "suceava-depoului", 2),
                                 ("Rădăuți", "radauti-zona-1/Campului", 4),
                                 ("Vicovu de Sus", "vicovu-de-sus-laura", 4),
                                 ("Pojorâta", None, 5), ("Baia", "baia-traseu-luni", 2),
                                 ("Gura Humorului", "gura-humorului-sulina", 4),
                                 ("Bilca", None, 3), ("Grănicești", None, 5),
                                 ("Panaci", None, 2), ("Calafindești", None, 5),
                                 ("Siret", "siret-28-noiembrie", 5),
                                 ("Milișăuți", None, 4), ("Broșteni", "brosteni-r3-cotargasi", 3)):
            result = await configure(uat, slug)
            assert result["type"] == "create_entry", result
            await hass.async_block_till_done()
            entry = result["result"]
            assert entry.state.value == "loaded", entry.state
            entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
            sensors = [hass.states.get(e.entity_id) for e in entities if e.domain == "sensor"]
            assert len([e for e in entities if e.domain == "calendar"]) == 1
            print(uat, [(s.entity_id, s.state) for s in sensors])
            assert len(sensors) == count
            assert all(date.fromisoformat(s.state) for s in sensors)
            if uat == "Panaci":
                assert all(s.attributes["estimare"] for s in sensors)
                entity_id = next(e.entity_id for e in entities if e.domain == "calendar")
                assert "estimare" in hass.states.get(entity_id).attributes["message"]
            if uat == "Bilca":
                assert any("Verde · sticlă la poartă" in s.attributes["pubele"] for s in sensors)
                entity_id = next(e.entity_id for e in entities if e.domain == "calendar")
                response = await hass.services.async_call(
                    "calendar", "get_events", {"entity_id": entity_id, "start_date_time": now.isoformat(),
                    "end_date_time": (now + timedelta(days=40)).isoformat()},
                    blocking=True, return_response=True,
                )
                assert any("sticlă la poartă" in e["summary"] for e in response[entity_id]["events"])
            assert await hass.config_entries.async_unload(entry.entry_id)
        for uat in ("Frătăuții Noi", "Iacobeni"):
            form = await configure(uat)
            assert form["step_id"] == "manual"
            anchor = (now.date() + timedelta(days=2)).isoformat()
            result = await flow.async_configure(form["flow_id"], {
                "black": anchor, "blue": anchor, "green": anchor,
                "black_interval": "7", "blue_interval": "14", "green_interval": "28",
                "yellow_interval": "14",
            })
            assert result["type"] == "create_entry", result
            await hass.async_block_till_done()
            entry = result["result"]
            assert entry.state.value == "loaded", entry.state
            rows = entry.runtime_data.data["rows"]
            assert rows[0] == (date.fromisoformat(anchor), "door", ("black", "blue"))
            assert rows[1] == (date.fromisoformat(anchor), "point", ("green",))
            assert rows[2] == (date.fromisoformat(anchor) + timedelta(days=7), "door", ("black",))
            assert entry.runtime_data.data["source"] == "manual"
            assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "custom_components").symlink_to(Path("custom_components").resolve())
        asyncio.run(check(folder))
