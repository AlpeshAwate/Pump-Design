import math
from .domain_logic import DesignPoint, G, PI

class RadialImpeller:
    """
    Represents the Rotating Component (Radial Flow).
    Manages 1D dimensions and blade angles.
    """
    def __init__(self):
        # 1. Main Dimensions (Calculated)
        self.d1: float = 0.0  # Suction Dia [m]
        self.d2: float = 0.0  # Outlet Dia [m]
        self.b2: float = 0.0  # Outlet Width [m]
        
        # 2. Blade Parameters (Calculated/Assumed)
        self.beta1: float = 0.0  # Inlet Angle [deg]
        self.beta2: float = 0.0  # Outlet Angle [deg]
        self.z: int = 0          # Number of Blades
        
        # 3. Assumptions (Can be optimized)
        self.phi = 1.0  # Flow Coefficient (typical 0.9-1.1 for radial)
        self.psi = 1.0  # Head Coefficient (typical 1.0)
        self.intake_coeff = 0.25 # Typical for standard suction

    def calculate_main_dimensions(self, dp: DesignPoint, eta_hyd: float = 0.85):
        """
        Executes the 1D Sizing Loop.
        1. Calculate Specific Work Y
        2. Calculate D2 based on Head Coeff
        3. Calculate D1 based on Intake Coeff
        """
        # 1. Specific Work
        Y = (G * dp.H) / eta_hyd
        
        # 2. Outlet Diameter (D2)
        # Formula: D2 = sqrt(2Y / psi) * 60 / (pi * n)
        # Derived from u2^2 = 2Y/psi
        u2_req = math.sqrt(2 * Y / self.psi)
        self.d2 = (u2_req * 60) / (PI * dp.n)
        
        # 3. Suction Diameter (D1)
        # Minimize relative velocity w1 (Cavitation check logic simplified here)
        # Using simple intake coefficient method for MVP
        # cm1 = intake_coeff * sqrt(2Y)
        c_m1 = self.intake_coeff * math.sqrt(2 * Y)
        
        # Area required A1 = Q / cm1
        # D1 = sqrt(4 * A1 / pi) (Ignoring hub for now)
        A1 = dp.Q / c_m1
        self.d1 = math.sqrt(4 * A1 / PI)
        
        # 4. Outlet Width (b2)
        # Assume meridional velocity ratio cm2/cm1 = 1.0
        c_m2 = c_m1 
        A2 = dp.Q / c_m2
        # A2 = pi * D2 * b2
        self.b2 = A2 / (PI * self.d2)

    def calculate_blade_angles(self, dp: DesignPoint):
        """
        Calculates Beta1 (Shockless) and Beta2 (Slip Corrected).
        """
        if self.d1 == 0 or self.d2 == 0:
            raise ValueError("Main dimensions not calculated yet.")

        # Velocities
        u1 = (PI * self.d1 * dp.n) / 60
        u2 = (PI * self.d2 * dp.n) / 60
        
        # Meridional velocities (simplified, assuming A1/A2 constant)
        c_m1 = dp.Q / (PI * (self.d1**2) / 4)
        c_m2 = dp.Q / (PI * self.d2 * self.b2)
        
        # --- Beta 1 (Inlet) ---
        # tan(beta1) = cm1 / u1 (Assuming no pre-swirl cu1=0)
        self.beta1 = math.degrees(math.atan(c_m1 / u1))
        
        # --- Beta 2 (Outlet) ---
        # Requires Slip Factor (Wiesner)
        # This is iterative in a real solver, simplified here for MVP
        
        # 1. Estimate Blade Count (Pfleiderer)
        mean_beta = (self.beta1 + 22.5) / 2 # Guess beta2 ~ 22.5 deg initially
        self.z = int(6.5 * (self.d2 + self.d1) / (self.d2 - self.d1) * math.sin(math.radians(mean_beta)))
        if self.z < 3: self.z = 3
        
        # 2. Calculate ideal Euler cu2
        # Y = u2 * cu2 => cu2_ideal = Y / u2 (Assuming hydraulic eff handled in Y)
        Y = (G * dp.H) / 0.85 
        c_u2_ideal = Y / u2
        
        # 3. Apply Wiesner Slip (Simplified: just backing out beta2 from triangle)
        # In full version: Loop until assumed beta2 matches slip-corrected beta2
        # w_u2 = u2 - c_u2_ideal
        # tan(beta2) = cm2 / w_u2
        w_u2 = u2 - c_u2_ideal
        self.beta2 = math.degrees(math.atan(c_m2 / w_u2))