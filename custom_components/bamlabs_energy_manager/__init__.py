from pathlib import Path
from homeassistant.const import Platform
from homeassistant.components import panel_custom, frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback
from .const import DOMAIN, DEFAULTS

PANEL = 'bamlabs-energy-manager'

@websocket_api.websocket_command({'type': 'bamlabs_energy_manager/config'})
@websocket_api.require_admin
@callback
def ws_config(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    connection.send_result(msg['id'], {**DEFAULTS, **entries[0].data} if entries else DEFAULTS)

async def async_setup(hass, config):
    await hass.http.async_register_static_paths([StaticPathConfig('/bamlabs_energy_manager_static', str(Path(__file__).parent / 'frontend'), False)])
    websocket_api.async_register_command(hass, ws_config)
    return True

async def async_setup_entry(hass, entry):
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    await panel_custom.async_register_panel(hass, webcomponent_name='bamlabs-energy-manager-panel', frontend_url_path=PANEL, sidebar_title='BamLabs Energy Manager', sidebar_icon='mdi:home-lightning-bolt', module_url='/bamlabs_energy_manager_static/panel.js?v=0.2.0', require_admin=True)
    return True

async def async_unload_entry(hass, entry):
    ok = await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
    if ok:
        frontend.async_remove_panel(hass, PANEL, warn_if_unknown=True)
    return ok
