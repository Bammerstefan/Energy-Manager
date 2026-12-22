import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/setup_validation.py'
spec=importlib.util.spec_from_file_location('setup_validation',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class SetupValidationTest(unittest.TestCase):
    def setUp(self):
        self.states={k:SimpleNamespace(state=v,attributes={'unit_of_measurement':u}) for k,v,u in (
            ('sensor.pv','12','W'),('sensor.load','unknown','kW'),('sensor.energy','25','kWh'),('sensor.soc','50','%'),('sensor.bad_soc','101','%'))}
    def test_correct_units(self):
        self.assertEqual(m.mapping_errors({'pv':'sensor.pv','load':'sensor.load','soc':'sensor.soc','yield_total':'sensor.energy'},self.states.get,('pv','load')),{})
    def test_missing_and_invalid(self):
        self.assertEqual(m.mapping_errors({'pv':'sensor.energy','load':'','soc':'sensor.bad_soc','grid':'sensor.missing'},self.states.get,('pv','load')),
                         {'pv':'invalid_unit','load':'required_sensor','soc':'invalid_soc','grid':'invalid_sensor'})
    def test_optional_blank_and_unchanged(self):
        self.assertEqual(m.mapping_errors({'discharge':'','brand':'unknown'},self.states.get),{})
