import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
class EnergyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        if self._async_current_entries(): return self.async_abort(reason='single_instance_allowed')
        if user_input is not None: return self.async_create_entry(title='BamLabs Energy Manager',data=user_input)
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('pv'):selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor')),vol.Required('load'):selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor'))}))
