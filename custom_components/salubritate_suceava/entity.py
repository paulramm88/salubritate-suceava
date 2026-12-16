"""Shared device and date for all entities."""
from datetime import datetime

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BINS, DOMAIN


def bin_label(key, scope):
    if key == "green" and scope == "door":
        return "Verde · sticlă la poartă"
    return BINS[key]


class SalubritateEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, entry, key, name):
        super().__init__(entry.runtime_data)
        self.slug = entry.data["village"]
        self.village = self.coordinator.data["name"]
        self._attr_unique_id = f"{self.slug}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.slug)}, name=entry.title, entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def today(self):
        return datetime.now(self.coordinator.data["zone"]).date()
