import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN, DEFAULTS

class EnergyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason='single_instance_allowed')
        if user_input is not None:
            return self.async_create_entry(title='BamLabs Energy Manager', data=user_input)
        fields = {}
        for key, value in DEFAULTS.items():
            if isinstance(value, str):
                fields[vol.Required(key, default=value)] = selector.EntitySelector(selector.EntitySelectorConfig(domain='switch' if key=='heater' else 'sensor'))
            else:
                fields[vol.Required(key, default=value)] = vol.All(vol.Coerce(float), vol.Range(min=0, max=100 if key=='reserve' else 10000))
        return self.async_show_form(step_id='user', data_schema=vol.Schema(fields))
