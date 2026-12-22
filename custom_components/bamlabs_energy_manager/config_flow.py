import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN
from .setup_validation import mapping_errors

class EnergyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION=1

    def _selectors(self):
        return (
            selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor',device_class='power')),
            selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor',device_class='energy')),
            selector.EntitySelector(selector.EntitySelectorConfig(domain='sensor')),
        )

    async def async_step_user(self,user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason='single_instance_allowed')
        errors={}
        if user_input is not None:
            errors=mapping_errors(user_input,self.hass.states.get,required=('pv','load'))
            if not errors:
                self.initial=dict(user_input)
                return await self.async_step_storage()
        power,energy,_=self._selectors()
        fields={vol.Required('pv'):power,vol.Required('load'):power,
                vol.Optional('grid'):power,vol.Optional('feed'):power,
                vol.Optional('yield_total'):energy,vol.Optional('load_total'):energy,
                vol.Optional('grid_total'):energy,vol.Optional('feed_total'):energy}
        return self.async_show_form(step_id='user',data_schema=vol.Schema(fields),errors=errors)

    async def async_step_storage(self,user_input=None):
        errors={}
        if user_input is not None:
            errors=mapping_errors(user_input,self.hass.states.get)
            if not errors:
                self.initial.update(user_input)
                return await self.async_step_plant()
        power,energy,soc=self._selectors()
        fields={vol.Optional('soc'):soc,vol.Optional('charge'):power,vol.Optional('discharge'):power,
                vol.Optional('charge_total'):energy,vol.Optional('discharge_total'):energy}
        return self.async_show_form(step_id='storage',data_schema=vol.Schema(fields),errors=errors)

    async def async_step_plant(self,user_input=None):
        if user_input is not None:
            c={**self.initial,**user_input,'legacy':False}
            c['planes']=[dict(kwp=c.pop('kwp'),tilt=c.pop('tilt'),azimuth=c.pop('azimuth'))]
            return self.async_create_entry(title='BamLabs Energy Manager',data=c)
        return self.async_show_form(step_id='plant',data_schema=vol.Schema({
            vol.Required('kwp',default=5):vol.All(vol.Coerce(float),vol.Range(min=0.01,max=100000)),
            vol.Required('tilt',default=30):vol.All(vol.Coerce(float),vol.Range(min=0,max=90)),
            vol.Required('azimuth',default=0):vol.All(vol.Coerce(float),vol.Range(min=-180,max=180)),
            vol.Required('capacity',default=0):vol.All(vol.Coerce(float),vol.Range(min=0,max=100000))}))
