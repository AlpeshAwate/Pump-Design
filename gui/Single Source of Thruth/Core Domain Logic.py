import math
import numpy as np
from scipy.interpolate import interp1d

# Constants
G = 9.80665
PI = math.pi

class DesignPoint:
    """
    Represents the operating conditions of the pump.
    Inputs:
        Q: Volume Flow Rate [m^3/s]
        H: Head [m]
        n: Rotational Speed [rpm]
        rho: Fluid Density [kg/m^3] (Default: Water @ 20C)
    """
    def __init__(self, Q: float, H: float, n: float, rho: float = 998.0):
        self.Q = Q
        self.H = H
        self.n = n
        self.rho = rho
        
        # Derived Properties
        self.omega = (2 * PI * n) / 60.0  # Angular velocity [rad/s]
    
    @property
    def hydraulic_power(self) -> float:
        """Calculates Hydraulic Power P_Q [W] = rho * g * H * Q"""
        return self.rho * G * self.H * self.Q

    @property
    def specific_speed_metric(self) -> float:
        """
        European Specific Speed (nq)
        Formula: n * sqrt(Q) / H^0.75
        """
        return self.n * math.sqrt(self.Q) / (self.H ** 0.75)

class CordierCheck:
    """
    Validates design feasibility against the Cordier Diagram.
    """
    def __init__(self):
        # Digital representation of the "Optimum Line" (nq vs delta)
        # Data points digitized from standard turbomachinery texts
        self._nq_data = np.array([10, 20, 30, 50, 100, 200, 300])
        self._delta_data = np.array([8.0, 4.5, 3.0, 2.0, 1.4, 1.0, 0.8])
        self._interpolator = interp1d(self._nq_data, self._delta_data, kind='cubic', fill_value="extrapolate")

    def get_optimal_specific_diameter(self, nq: float) -> float:
        """Returns optimal Specific Diameter (delta) for a given nq."""
        return float(self._interpolator(nq))

    def validate(self, dp: DesignPoint, impeller_diameter: float) -> dict:
        """
        Checks if the chosen Diameter is feasible.
        Returns a dict with deviation metrics.
        """
        nq = dp.specific_speed_metric
        
        # Calculate actual Specific Diameter (delta)
        # Formula: D * H^0.25 / sqrt(Q)
        delta_actual = impeller_diameter * (dp.H ** 0.25) / math.sqrt(dp.Q)
        
        delta_opt = self.get_optimal_specific_diameter(nq)
        
        deviation = abs(delta_actual - delta_opt) / delta_opt
        is_feasible = deviation <= 0.20  # +/- 20% tolerance band
        
        return {
            "nq": nq,
            "delta_actual": delta_actual,
            "delta_opt": delta_opt,
            "deviation": deviation,
            "is_feasible": is_feasible,
            "message": "Feasible" if is_feasible else f"Diameter deviation {deviation:.1%} too high."
        }

class MotorValidation:
    """
    Checks Shaft Power and Torque against mechanical limits.
    """
    def __init__(self, eta_hyd=0.85, eta_vol=0.95, eta_mech=0.98):
        self.eta_hyd = eta_hyd
        self.eta_vol = eta_vol
        self.eta_mech = eta_mech

    def calculate_shaft_power(self, dp: DesignPoint) -> float:
        """Calculates required Shaft Power P_S [W]"""
        eta_total = self.eta_hyd * self.eta_vol * self.eta_mech
        return dp.hydraulic_power / eta_total

    def calculate_torque(self, shaft_power: float, omega: float) -> float:
        """Calculates Torque T [Nm]"""
        return shaft_power / omega