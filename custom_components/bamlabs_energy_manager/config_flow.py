import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
class EnergyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        if self._async_current_entries(): return self.async_abort(reason='single_instance_allowed')
        if user_input is not None:
            self.initial=user_input
            return await self.async_step_plant()
        power=selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor',device_class='power'))
        energy=selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor',device_class='energy'))
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('pv'):power,vol.Required('load'):power,vol.Optional('yield_total'):energy,vol.Optional('load_total'):energy,vol.Optional('grid_total'):energy,vol.Optional('feed_total'):energy,vol.Optional('soc'):selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor'))}))
    async def async_step_plant(self,user_input=None):
        if user_input is not None:
            c={**self.initial,**user_input,'legacy':False}
            c['planes']=[dict(kwp=c.pop('kwp'),tilt=c.pop('tilt'),azimuth=c.pop('azimuth'))]
            return self.async_create_entry(title='BamLabs Energy Manager',data=c)
        return self.async_show_form(step_id='plant',data_schema=vol.Schema({vol.Required('kwp',default=5):vol.All(vol.Coerce(float),vol.Range(min=0.01,max=100000)),vol.Required('tilt',default=30):vol.All(vol.Coerce(float),vol.Range(min=0,max=90)),vol.Required('azimuth',default=0):vol.All(vol.Coerce(float),vol.Range(min=-180,max=180)),vol.Required('capacity',default=0):vol.All(vol.Coerce(float),vol.Range(min=0,max=100000))}))
