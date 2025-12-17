import json
from ..core.domain_logic import DesignPoint, CordierCheck, MotorValidation
from ..core.impeller import RadialImpeller
from ..core.volute import Volute

class Project:
    """
    The Root Object.
    Holds the state of the entire design session.
    """
    def __init__(self):
        self.name = "Untitled Project"
        
        # 1. Physics State
        self.design_point = DesignPoint(Q=0.0, H=0.0, n=0.0)
        
        # 2. Components
        self.impeller = RadialImpeller()
        self.volute = Volute()
        
        # 3. Validators
        self.cordier = CordierCheck()
        self.motor_check = MotorValidation()

    def update_inputs(self, Q, H, n):
        """Reactive Update Trigger"""
        self.design_point = DesignPoint(Q, H, n)
        self.recalculate_all()

    def recalculate_all(self):
        """The Master Calculation Chain"""
        # 1. Impeller 1D Sizing
        self.impeller.calculate_main_dimensions(self.design_point)
        
        # 2. Blade Angles
        self.impeller.calculate_blade_angles(self.design_point)
        
        # 3. Validation
        feasibility = self.cordier.validate(self.design_point, self.impeller.d2)
        print(f"Cordier Check: {feasibility['message']}")

    def save_to_file(self, filepath: str):
        """Serializes project state to JSON"""
        data = {
            "meta": {"name": self.name},
            "inputs": {
                "Q": self.design_point.Q,
                "H": self.design_point.H,
                "n": self.design_point.n
            },
            "impeller": {
                "d2": self.impeller.d2,
                "b2": self.impeller.b2,
                "z": self.impeller.z
            }
        }
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)