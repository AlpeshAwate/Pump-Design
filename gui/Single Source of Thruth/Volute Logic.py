import math
from .domain_logic import DesignPoint, PI

class Volute:
    """
    Represents the Spiral Casing.
    """
    def __init__(self, design_rule="Pfleiderer"):
        self.design_rule = design_rule  # "Pfleiderer" or "Stepanoff"
        self.width_b3: float = 0.0      # Volute Width [m]
        self.cutwater_gap: float = 0.05 # 5% of D2
        
    def calculate_cross_section_area(self, phi_deg: float, dp: DesignPoint, k_volute: float) -> float:
        """
        Calculates required area A at angle phi (0..360).
        Formula: A(phi) = (Q * phi/360) / c_avg
        """
        # Flow fraction at angle phi
        q_phi = dp.Q * (phi_deg / 360.0)
        
        # Average Velocity calculation depends on rule
        # Simplified: Pfleiderer assumes conservation of momentum (r*cu = const)
        # Stepanoff assumes constant velocity (c = const)
        
        # For MVP, using Stepanoff (Constant Velocity)
        # c_volute = k_volute * sqrt(2gH)
        c_volute = k_volute * math.sqrt(2 * 9.81 * dp.H)
        
        return q_phi / c_volute