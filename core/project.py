import json
from .pump import CentrifugalPump, Impeller
from .blade_design import BladeDesign

class Project:
    def __init__(self, name="New Project"):
        self.name = name
        self.pump = None
        self.impeller = None
        self.blade_design = None

    def create_new_design(self, Q, H, n, stages, hub_dia_mm):
        self.pump = CentrifugalPump(Q, H, n, stages=stages, hub_dia_mm=hub_dia_mm)
        self.impeller = Impeller(self.pump)
        self.impeller.calculate_main_dimensions()
        self.impeller.calculate_blade_angles()
        self.impeller.generate_meridional_contour()
        self.blade_design = BladeDesign(self.impeller)
        self.blade_design.generate_blade_surface()

    def to_dict(self):
        # Basic serialization
        return {
            'name': self.name,
            'pump_params': {
                'Q_m3h': self.pump.Q_m3h,
                'H_total': self.pump.H_total,
                'n_rpm': self.pump.n_rpm,
                'stages': self.pump.stages,
                'hub_dia_mm': self.pump.hub_dia_m * 1000
            }
        }

    @classmethod
    def from_dict(cls, data):
        project = cls(name=data['name'])
        project.create_new_design(**data['pump_params'])
        return project

    def save(self, filepath):
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=4)

    @classmethod
    def load(cls, filepath):
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)