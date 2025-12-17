import math
import numpy as np
import matplotlib.pyplot as plt
from .logger import logger


class ValidationError(Exception):
    """Custom exception for pump parameter validation errors."""
    pass


class CentrifugalPump:
    """
    Main class representing the centrifugal pump operating conditions.
    Includes input validation and comprehensive calculation methods.
    """
    def __init__(self, flow_rate_m3h, head_m, speed_rpm, stages=1, hub_dia_mm=0.0, density_kgm3=998.0, viscosity_pas=1e-3):
        """
        Initialize the pump with design point parameters.
        
        :param flow_rate_m3h: Design Flow Rate (Q) in [m^3/h]
        :param head_m: Total Design Head (H_total) in [m]
        :param speed_rpm: Rotational Speed (n) in [rpm]
        :param stages: Number of stages (default 1)
        :param hub_dia_mm: Hub Diameter in [mm] (0 for end suction nose, or shaft size)
        :param density_kgm3: Fluid density in [kg/m^3] (default water)
        :param viscosity_pas: Fluid dynamic viscosity in [Pa*s] (default water)
        
        :raises ValidationError: If any parameter is invalid
        """
        # Validate all inputs before assignment
        self._validate_inputs(flow_rate_m3h, head_m, speed_rpm, stages, hub_dia_mm, density_kgm3, viscosity_pas)
        
        self.Q_m3h = flow_rate_m3h
        self.stages = max(1, int(stages))
        self.H_total = head_m
        self.H = self.H_total / self.stages
        self.H_stage = self.H
        self.n_rpm = speed_rpm
        self.hub_dia_mm = hub_dia_mm
        self.rho = density_kgm3
        self.mu = viscosity_pas
        
        # Derived SI units
        self.Q_m3s = self.Q_m3h / 3600.0
        self.omega_rads = self.n_rpm * (2 * math.pi / 60.0)

        self.g = 9.81  # gravity m/s^2
        
        # Calculation flags
        self._nq_calculated = False
        self._power_calculated = False
        self._npsh_calculated = False

    def _validate_inputs(self, flow_rate_m3h, head_m, speed_rpm, stages, hub_dia_mm, density_kgm3, viscosity_pas):
        """
        Validate all input parameters.
        
        :raises ValidationError: If any parameter is invalid
        """
        # Validate flow rate
        if flow_rate_m3h <= 0:
            raise ValidationError(
                f"Flow rate must be positive, got {flow_rate_m3h} m³/h\n"
                f"Typical centrifugal pumps: 10-500 m³/h\n"
                f"Check input - may be unit conversion issue (e.g., L/min vs m³/h)"
            )
        if flow_rate_m3h > 10000:
            raise ValidationError(
                f"Flow rate {flow_rate_m3h} m³/h seems extremely high\n"
                f"Typical range: 10-500 m³/h. Check units or input value."
            )
        
        # Validate head
        if head_m <= 0:
            raise ValidationError(
                f"Head must be positive, got {head_m} m\n"
                f"Typical centrifugal pumps: 1-500 m\n"
                f"Check input - negative head is not physical for pump operation"
            )
        if head_m > 1000:
            raise ValidationError(
                f"Head {head_m} m seems extremely high\n"
                f"Typical range: 1-500 m. Very high-pressure applications may exceed this."
            )
        
        # Validate speed
        if speed_rpm <= 0:
            raise ValidationError(
                f"Speed must be positive, got {speed_rpm} rpm\n"
                f"Typical pump speeds: 500-6000 rpm (depending on motor type)"
            )
        if speed_rpm > 10000:
            raise ValidationError(
                f"Speed {speed_rpm} rpm seems extremely high\n"
                f"Typical range: 500-6000 rpm. Industrial limit usually 6000 rpm."
            )
        
        # Validate stages
        if stages < 1:
            raise ValidationError(
                f"Number of stages must be >= 1, got {stages}\n"
                f"Single-stage is most common; multi-stage for very high head"
            )
        if stages > 100:
            raise ValidationError(
                f"Number of stages {stages} is unreasonably high\n"
                f"Typical range: 1-20 stages"
            )
        
        # Validate hub diameter
        if hub_dia_mm < 0:
            raise ValidationError(
                f"Hub diameter cannot be negative, got {hub_dia_mm} mm\n"
                f"Use 0 for end suction (standard), or shaft diameter for other configs"
            )
        
        # Validate density
        if density_kgm3 <= 0:
            raise ValidationError(
                f"Density must be positive, got {density_kgm3} kg/m³\n"
                f"Water: 998 kg/m³ at 20°C. Oil: 700-900 kg/m³"
            )
        if density_kgm3 > 2000:
            raise ValidationError(
                f"Density {density_kgm3} kg/m³ seems very high\n"
                f"Water: 998 kg/m³. Mercury: 13600 kg/m³. Check units."
            )
        
        # Validate viscosity
        if viscosity_pas < 0:
            raise ValidationError(
                f"Viscosity cannot be negative, got {viscosity_pas} Pa·s\n"
                f"Water at 20°C: 0.001 Pa·s"
            )
        if viscosity_pas > 1:
            raise ValidationError(
                f"Viscosity {viscosity_pas} Pa·s seems very high\n"
                f"Water: 0.001 Pa·s. Heavy oil: 0.1-1 Pa·s. Check units (need Pa·s not cP)"
            )

    def calculate_specific_speed(self):
        """
        Calculate Specific Speed (nq) to determine pump type.
        Using Euro definition: nq = n(rpm) * sqrt(Q(m3/s)) / H(m)^0.75
        
        :return: Specific speed value
        :raises ValidationError: If calculation would produce invalid result
        """
        if self.H <= 0:
            raise ValidationError(f"Head must be positive for nq calculation, got {self.H}")
        
        self.nq = self.n_rpm * math.sqrt(self.Q_m3s) / (self.H ** 0.75)
        self._nq_calculated = True
        return self.nq

    def estimate_efficiency(self, method='empirical'):
        """
        Estimate hydraulic efficiency based on specific speed (empirical).
        
        :param method: 'empirical' or 'conservative'
        :return: Estimated hydraulic efficiency as decimal (0-1)
        """
        if not self._nq_calculated:
            self.calculate_specific_speed()
        
        if method == 'empirical':
            # Based on typical pump curves - improved formula
            if self.nq < 30:
                self.eta_h = 0.65  # Low nq, centrifuge-like
            elif self.nq < 60:
                self.eta_h = 0.75  # Medium-low nq, standard radial
            elif self.nq < 120:
                self.eta_h = 0.80  # Medium nq, mixed-flow possible
            else:
                self.eta_h = 0.78  # High nq, axial-flow
        else:
            self.eta_h = 0.70  # Conservative for all cases
        
        return self.eta_h

    def calculate_power_requirement(self, efficiency=None):
        """
        Calculate power requirement at design point.
        
        P = (ρ * g * Q * H) / (η * 1000)
        where ρ in kg/m³, g=9.81 m/s², Q in m³/s, H in m, η as decimal
        Result in kW
        
        :param efficiency: Pump efficiency (0-1). If None, uses estimated.
        :return: Power requirement in kW
        """
        if efficiency is None:
            if not hasattr(self, 'eta_h'):
                self.estimate_efficiency()
            efficiency = self.eta_h
        
        if efficiency <= 0 or efficiency > 1:
            raise ValidationError(f"Efficiency must be between 0 and 1, got {efficiency}")
        
        # Power = (density * gravity * flow_rate * head) / (efficiency * 1000)
        # Result is already in kW because Q is in m³/s
        self.power_kw = (self.rho * self.g * self.Q_m3s * self.H) / efficiency / 1000.0
        self._power_calculated = True
        return self.power_kw

    def calculate_npsh_required(self, margin=0.2):
        """
        Calculate NPSH required for pump operation (simplified).
        Typical formula: NPSH_r ≈ 0.001 * (u2)² + 0.2 * (H / nq)
        
        :param margin: Safety margin (default 0.2 m for small pumps)
        :return: NPSH required in meters
        """
        if not self._nq_calculated:
            self.calculate_specific_speed()
        
        # Simplified formula based on nq
        if self.nq < 50:
            self.npsh_required = margin + (2.0 * self.H / 100.0)  # 2% of head
        elif self.nq < 150:
            self.npsh_required = margin + (3.0 * self.H / 100.0)  # 3% of head
        else:
            self.npsh_required = margin + (5.0 * self.H / 100.0)  # 5% of head
        
        self._npsh_calculated = True
        return self.npsh_required

    def calculate_impeller_tip_speed(self, d2_m):
        """
        Calculate impeller discharge diameter tip speed.
        
        u2 = (π * d2 * n) / 60
        where d2 in m, n in rpm, result in m/s
        
        :param d2_m: Discharge diameter in meters
        :return: Tip speed in m/s
        """
        if d2_m <= 0:
            raise ValidationError(f"Diameter must be positive, got {d2_m} m")
        
        u2 = (math.pi * d2_m * self.n_rpm) / 60.0
        return u2

    def get_pump_type_classification(self):
        """
        Classify pump type based on specific speed.
        
        :return: Dictionary with pump classification and recommendations
        """
        if not self._nq_calculated:
            self.calculate_specific_speed()
        
        if self.nq < 20:
            pump_type = "Centrifuge (Very High Head)"
            impeller = "Radial"
            typical_app = "Booster pumps, small capacity high head"
        elif self.nq < 40:
            pump_type = "Radial - High Head"
            impeller = "Radial"
            typical_app = "General purpose, cooling water, process pumps"
        elif self.nq < 80:
            pump_type = "Radial - General Purpose"
            impeller = "Radial"
            typical_app = "Most common centrifugal pump type"
        elif self.nq < 130:
            pump_type = "Mixed Flow"
            impeller = "Mixed-flow (Between radial and axial)"
            typical_app = "Lower head, higher flow than radial"
        elif self.nq < 300:
            pump_type = "Axial Flow"
            impeller = "Axial"
            typical_app = "Low head, high flow, vertical turbine pumps"
        else:
            pump_type = "Propeller Pump"
            impeller = "Axial propeller"
            typical_app = "Very low head, very high flow"
        
        return {
            'nq': self.nq,
            'pump_type': pump_type,
            'impeller_type': impeller,
            'typical_application': typical_app
        }

    def get_design_summary(self):
        """
        Get comprehensive design summary with all calculated values.
        
        :return: Dictionary with all design parameters and calculations
        """
        # Ensure all calculations are done
        if not self._nq_calculated:
            self.calculate_specific_speed()
        if not hasattr(self, 'eta_h'):
            self.estimate_efficiency()
        if not self._power_calculated:
            self.calculate_power_requirement()
        if not self._npsh_calculated:
            self.calculate_npsh_required()
        
        classification = self.get_pump_type_classification()
        
        return {
            'design_parameters': {
                'flow_rate_m3h': self.Q_m3h,
                'flow_rate_m3s': self.Q_m3s,
                'head_m': self.H_total,
                'speed_rpm': self.n_rpm,
                'stages': self.stages,
                'density_kgm3': self.rho,
                'viscosity_pas': self.mu,
            },
            'calculated_values': {
                'specific_speed_nq': self.nq,
                'angular_velocity_rads': self.omega_rads,
                'hydraulic_efficiency': self.eta_h,
                'power_requirement_kw': self.power_kw,
                'npsh_required_m': self.npsh_required,
            },
            'pump_classification': classification,
            'design_warnings': self._get_design_warnings(),
        }

    def _get_design_warnings(self):
        """
        Generate design warnings based on parameters.
        
        :return: List of warning messages
        """
        warnings = []
        
        if self.Q_m3h > 1000 and self.n_rpm > 3000:
            warnings.append("High flow + high speed: Check for cavitation risk")
        
        if self.H > 300:
            warnings.append("Very high head: Multi-stage pump or specialized design required")
        
        if self.mu > 0.01:  # Higher viscosity
            warnings.append("High viscosity fluid: Efficiency may be lower than estimated")
        
        if self.rho > 1100:
            warnings.append("High density fluid: Motor power requirement will increase proportionally")
        
        if not self._nq_calculated:
            self.calculate_specific_speed()
        
        if self.nq < 15:
            warnings.append("Very low nq: Extremely high head relative to flow - verify feasibility")
        
        if self.nq > 400:
            warnings.append("Very high nq: Propeller pump characteristics - verify impeller design")
        
        return warnings

class Diffuser:
    """
    Class representing the Diffuser (Vaneless or Vaned).
    """
    def __init__(self, impeller, d3_d2_ratio=1.08, b3_b2_ratio=1.05):
        self.impeller = impeller
        self.pump = impeller.pump
        self.dimensions = {}
        self.d3_d2_ratio = d3_d2_ratio
        self.b3_b2_ratio = b3_b2_ratio
        self.contour = None
        
    def calculate_dimensions(self):
        """
        Calculate diffuser dimensions (d3, b3, d4).
        Default: Vaneless Diffuser.
        """
        # Ensure impeller is calculated
        if not self.impeller.dimensions:
            self.impeller.calculate_main_dimensions()
            
        d2 = self.impeller.dimensions['d2']
        b2 = self.impeller.dimensions['b2']
        
        # Inlet Diameter (d3)
        self.d3 = d2 * self.d3_d2_ratio
        
        # Width (b3)
        self.b3 = b2 * self.b3_b2_ratio
        
        # Outlet Diameter (d4)
        self.d4 = d2 * 1.20 # This can be made adjustable later
        
        self.dimensions = {
            'd3': self.d3,
            'b3': self.b3,
            'd4': self.d4
        }
    
    def generate_contour(self, n_points=50):
        """Generates a simple contour for the vaneless diffuser space."""
        if not self.dimensions:
            self.calculate_dimensions()
        
        # Diffuser starts at impeller outlet
        imp_shroud_outlet_z = self.impeller.P_shroud[-1, 0]
        imp_hub_outlet_z = self.impeller.P_hub[-1, 0]
        imp_outlet_r = self.impeller.P_shroud[-1, 1] # d2/2
        
        # Diffuser inlet (start of contour)
        r_d3 = self.d3 / 2.0
        
        # Extend the impeller shroud and hub lines slightly, then transition to diffuser
        diffuser_axial_length = (self.d4 - self.d3) / 2 # Simple approximation
        
        shroud_start_z = imp_shroud_outlet_z
        shroud_start_r = imp_outlet_r

        shroud_end_z = shroud_start_z + diffuser_axial_length
        shroud_end_r = self.d4 / 2.0

        hub_start_z = imp_hub_outlet_z
        hub_start_r = imp_outlet_r - self.impeller.dimensions['b2'] # Inner edge of impeller outlet

        hub_end_z = hub_start_z + diffuser_axial_length
        hub_end_r = self.d4 / 2.0 - self.dimensions['b3']
        
        self.shroud_contour = np.array([
            [shroud_start_z, shroud_start_r],
            [shroud_end_z, shroud_end_r]
        ])
        
        self.hub_contour = np.array([
            [hub_start_z, hub_start_r],
            [hub_end_z, hub_end_r]
        ])
        
        self.contour = {
            'shroud': self.shroud_contour,
            'hub': self.hub_contour
        }
        return self.contour

class Volute:
    """
    Class representing the Volute (Spiral Casing).
    """
    def __init__(self, diffuser, k_volute=0.35):
        self.diffuser = diffuser
        self.impeller = diffuser.impeller
        self.pump = diffuser.pump
        self.dimensions = {}
        self.k_volute = k_volute
        self.contour = None
        
    def calculate_dimensions(self):
        """
        Calculate Volute Throat and Spiral shape.
        Method: Stepanoff (Velocity coefficient).
        """
        if not self.diffuser.dimensions:
            self.diffuser.calculate_dimensions()
            
        nq = self.pump.calculate_specific_speed()
        
        # Average Velocity in Volute Throat
        c_v = self.k_volute * math.sqrt(2 * self.pump.g * self.pump.H)
        
        # Throat Area (A_throat)
        self.A_throat = self.pump.Q_m3s / c_v
        
        # Throat Diameter (assuming circular)
        self.d_throat = math.sqrt(4 * self.A_throat / math.pi)
        
        # Base Circle Diameter (D_base)
        # Usually matches Diffuser Outlet d4
        self.d_base = self.diffuser.dimensions['d4']
        
        # Cutwater Radius
        self.r_cutwater = self.d_base / 2.0
        
        self.dimensions = {
            'A_throat': self.A_throat,
            'd_throat': self.d_throat,
            'd_base': self.d_base
        }
    
    def generate_contour(self, n_points=100):
        """Generates a basic spiral contour for the volute in (z,r) view."""
        if not self.dimensions:
            self.calculate_dimensions()
            
        r_base = self.d_base / 2.0
        r_throat = self.d_throat / 2.0
        
        # Start at diffuser outlet
        diffuser_shroud_end_z = self.diffuser.shroud_contour[-1, 0]
        diffuser_shroud_end_r = self.diffuser.shroud_contour[-1, 1]
        
        volute_contour_z = []
        volute_contour_r = []
        
        # Approximate volute height based on d_throat
        volute_height = self.d_throat * 1.5 # Empirical
        
        # Start point roughly above diffuser outlet
        start_z = diffuser_shroud_end_z
        start_r = diffuser_shroud_end_r
        
        # End point (discharge flange, very simplified)
        end_z = start_z + volute_height * 2
        end_r = start_r + volute_height / 2
        
        # Simple curve from diffuser outlet to volute exit
        volute_contour_z = np.linspace(start_z, end_z, n_points)
        volute_contour_r = np.linspace(start_r, end_r, n_points)
        
        self.contour = np.array(list(zip(volute_contour_z, volute_contour_r)))
        return self.contour

class Impeller:
    """
    Class representing the Impeller geometry and hydraulic design.
    """
    def __init__(self, pump: CentrifugalPump, blade_thickness_mm=2.0, leading_edge_angle_deg=30.0, trailing_edge_angle_deg=25.0, num_blades=7):
        self.pump = pump
        self.dimensions = {}
        self.velocity_triangle = {}
        self.hub_curve = None
        self.shroud_curve = None
        self.blade_thickness = blade_thickness_mm / 1000.0  # Convert to meters
        self.leading_edge_angle = leading_edge_angle_deg
        self.trailing_edge_angle = trailing_edge_angle_deg
        self.num_blades = num_blades
        
    def calculate_main_dimensions(self):
        """
        Calculate d1 (Inlet), d2 (Outlet), b1, b2 based on Euler equation and empirical factors.
        """
        # 1. Inlet Design (Suction Eye)
        self.c0 = 3.0 # m/s
        self.cm1 = self.c0
        
        # Hub Diameter (dh)
        self.dh_mm = self.pump.hub_dia_mm
        self.dh = self.dh_mm / 1000.0 # Hub diameter in meters
        
        # Suction Diameter (ds) in mm
        # Q in m3/s, cm1 in m/s, result should be in mm
        val = (4 * self.pump.Q_m3s * 1000**2) / (math.pi * self.cm1) + self.dh_mm**2
        self.ds_mm = math.sqrt(val)
        self.ds = self.ds_mm / 1000.0 # Suction diameter in meters
        
        # Impeller Inlet Diameter (d1) in mm
        self.d1_mm = self.ds_mm * 1.05
        
        # 2. Outlet Design
        nq = self.pump.calculate_specific_speed()
        self.psi = 1.0 # Default fallback
        if 10 < nq < 120:
             self.psi = 1.2 - (0.006 * nq)
             if self.psi < 0.4: self.psi = 0.4
             if self.psi > 1.1: self.psi = 1.1 # Cap max psi to avoid undersizing
        
        # Calculate Required Tip Speed (u2) in m/s
        self.u2 = math.sqrt((2 * self.pump.g * self.pump.H) / self.psi)
        
        # Outlet Diameter (d2) in mm
        self.d2_mm = ((self.u2 * 60.0) / (math.pi * self.pump.n_rpm)) * 1000.0
        
        # Ensure d2 > d1 (physical constraint)
        if self.d2_mm < self.d1_mm * 1.1:
            self.d2_mm = self.d1_mm * 1.1
            # Recalculate u2 based on the new d2_mm
            self.u2 = (math.pi * (self.d2_mm / 1000.0) * self.pump.n_rpm) / 60.0
        
        # 3. Outlet Width (b2)
        self.cm2 = 2.0  # Fixed target velocity
        
        # Area_2 = pi * d2 * b2 * blockage
        blockage2 = 0.85
        # b2 in mm
        self.b2_mm = (self.pump.Q_m3s * 1000**2) / (math.pi * self.d2_mm * self.cm2 * blockage2)
        
        # Inlet width (b1) in mm
        self.b1_mm = self.b2_mm * 2.0
        blockage1 = 0.85
        area1 = math.pi * self.d1_mm * self.b1_mm * blockage1 / (1000**2) # Area in m^2
        if area1 == 0:
            self.cm1 = 0
        else:
            self.cm1 = self.pump.Q_m3s / area1
        
        # Store results
        self.dimensions = {
            'nq': nq,
            'd1': self.d1_mm,
            'ds': self.ds_mm,
            'dh': self.dh_mm,
            'b1': self.b1_mm,
            'd2': self.d2_mm,
            'b2': self.b2_mm,
            'u2': self.u2,
            'cm1': self.cm1,
            'cm2': self.cm2
        }
        
    def calculate_blade_angles(self):
        """
        Calculate Blade Inlet (Beta1) and Outlet (Beta2) angles.
        """
        if not self.dimensions:
            self.calculate_main_dimensions()
            
        # --- Inlet Angle (Beta 1) ---
        self.u1 = (math.pi * (self.d1_mm / 1000.0) * self.pump.n_rpm) / 60.0
        
        # Handle Q=0 case where u1 and cm1 can be zero
        if self.u1 == 0 or self.cm1 == 0:
            self.beta1_deg = 20.0 # Assign a reasonable default
            self.beta2_deg = 25.0 # Assign a reasonable default
            self.velocity_triangle = {'u1': 0, 'cm1': 0, 'beta1': self.beta1_deg, 'u2': self.u2, 'cm2': 0, 'beta2': self.beta2_deg, 'cu2': 0, 'Z': 7}
            return

        beta1_flow_rad = math.atan(self.cm1 / self.u1)
        beta1_flow_deg = math.degrees(beta1_flow_rad)
        
        # Add incidence angle
        incidence_deg = 3.0
        self.beta1_deg = beta1_flow_deg + incidence_deg
        
        # --- Outlet Angle (Beta 2) ---
        eta_h = self.pump.estimate_efficiency()
        H_th = self.pump.H / eta_h
        
        # Required Swirl Velocity (cu2)
        cu2_required = (self.pump.g * H_th) / self.u2
        
        # Slip Factor (Pfleiderer or Stodola)
        self.Z = 7 # Number of blades
        
        # Iterative solver for Beta2
        beta2_guess_deg = 25.0
        
        for i in range(10): # Iteration limit
            beta2_rad = math.radians(beta2_guess_deg)
            
            # Stanitz Slip Factor (approx)
            sigma = 1.0 - 0.63 * (math.pi / self.Z)
            
            denom = self.u2 - (cu2_required / sigma)
            
            if denom <= 0:
                beta2_guess_deg = 45.0
                break
                
            tan_beta2 = self.cm2 / denom
            beta2_new_deg = math.degrees(math.atan(tan_beta2))
            
            # Cap the angle
            if beta2_new_deg > 45:
                beta2_guess_deg = 45.0
                break
            
            if abs(beta2_new_deg - beta2_guess_deg) < 0.1:
                beta2_guess_deg = beta2_new_deg
                break
            
            beta2_guess_deg = 0.5 * (beta2_guess_deg + beta2_new_deg)
            
        self.beta2_deg = beta2_guess_deg
        
        # Store
        self.velocity_triangle = {
            'u1': self.u1,
            'cm1': self.cm1,
            'beta1': self.beta1_deg,
            'u2': self.u2,
            'cm2': self.cm2,
            'beta2': self.beta2_deg,
            'cu2': cu2_required,
            'Z': self.Z
        }

    def plot_velocity_triangles(self):
        """ Plot Inlet and Outlet velocity triangles """
        if not self.velocity_triangle:
            self.calculate_blade_angles()
            
        vt = self.velocity_triangle
        
        u1 = vt['u1']
        cm1 = vt['cm1']
        
        plt.figure(figsize=(10, 5))
        
        # Subplot 1: Inlet
        plt.subplot(1, 2, 1)
        plt.title(f"Inlet Triangle (D1={self.dimensions['d1']*1000:.0f}mm)")
        plt.quiver(0, 0, u1, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u1')
        plt.quiver(0, 0, 0, cm1, angles='xy', scale_units='xy', scale=1, color='r', label='c1')
        plt.quiver(u1, 0, -u1, cm1, angles='xy', scale_units='xy', scale=1, color='g', label='w1')
        plt.xlim(-u1*0.2, u1*1.2)
        plt.ylim(-1, cm1*1.5)
        plt.grid(True)
        plt.legend()
        plt.xlabel('m/s')
        
        # Subplot 2: Outlet
        u2 = vt['u2']
        cm2 = vt['cm2']
        cu2 = vt['cu2']
        
        plt.subplot(1, 2, 2)
        plt.title(f"Outlet Triangle (D2={self.dimensions['d2']*1000:.0f}mm)")
        plt.quiver(0, 0, u2, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u2')
        plt.quiver(0, 0, cu2, cm2, angles='xy', scale_units='xy', scale=1, color='r', label='c2')
        plt.quiver(u2, 0, cu2-u2, cm2, angles='xy', scale_units='xy', scale=1, color='g', label='w2')
        plt.xlim(-u2*0.2, u2*1.2)
        plt.ylim(-1, cm2*2.0)
        plt.grid(True)
        plt.legend()
        plt.xlabel('m/s')
        
        plt.savefig('velocity_triangles.png')
        print("Saved velocity_triangles.png")

    def generate_meridional_contour(self, axial_length=None, axial_length_ratio=0.4, p1_factors=(0.3, 0.0), p2_factors=(1.0, 0.6)):
        """
        Generate 2D Meridional Contour using Cubic Bezier curves for Hub and Shroud.
        Assumes a radial impeller design (End suction).
        """
        if not self.dimensions:
            self.calculate_main_dimensions()
            
        d2 = self.d2_mm
        ds = self.ds_mm
        b2 = self.b2_mm
        
        r_h1 = self.dh_mm / 2.0  # Start at shaft radius
        r_s1 = ds / 2.0
        r_2 = d2 / 2.0
        
        # Axial Length calculation
        if axial_length is not None:
            z_len = axial_length
        else:
            z_len = axial_length_ratio * d2
        
        p1_z, p1_r = p1_factors
        p2_z, p2_r = p2_factors
        
        self.P_hub = np.array([
            [0, r_h1],
            [z_len * p1_z, r_h1 + (r_2 - r_h1) * p1_r],
            [z_len * p2_z, r_2 * p2_r],
            [z_len, r_2]
        ])
        
        self.P_shroud = np.array([
            [0, r_s1],
            [z_len * p1_z * 1.2, r_s1 + (r_2 - r_s1) * p1_r],
            [(z_len - b2) * p2_z, r_2 * p2_r],
            [z_len - b2, r_2]
        ])
        
        self.hub_curve = self._bezier_curve(self.P_hub)
        self.shroud_curve = self._bezier_curve(self.P_shroud)

    def generate_meridional_contour_independent(self, axial_length=None, axial_length_ratio=0.4, 
                                                 hub_p1=(0.3, 0.0), hub_p2=(1.0, 0.6),
                                                 shroud_p1=(0.36, 0.0), shroud_p2=(0.95, 0.6)):
        """Generate meridional contour with independent hub and shroud control points."""
        if not self.dimensions:
            self.calculate_main_dimensions()
        
        d2 = self.d2_mm
        ds = self.ds_mm
        b2 = self.b2_mm
        r_h1 = self.dh_mm / 2.0
        r_s1 = ds / 2.0
        r_2 = d2 / 2.0
        
        if axial_length is not None:
            z_len = axial_length
        else:
            z_len = axial_length_ratio * d2
        
        # Hub curve with independent control
        self.P_hub = np.array([
            [0, r_h1],
            [z_len * hub_p1[0], r_h1 + (r_2 - r_h1) * hub_p1[1]],
            [z_len * hub_p2[0], r_2 * hub_p2[1]],
            [z_len, r_2]
        ])
        
        # Shroud curve with independent control
        self.P_shroud = np.array([
            [0, r_s1],
            [z_len * shroud_p1[0], r_s1 + (r_2 - r_s1) * shroud_p1[1]],
            [(z_len - b2) * shroud_p2[0], r_2 * shroud_p2[1]],
            [z_len - b2, r_2]
        ])
        
        self.hub_curve = self._bezier_curve(self.P_hub)
        self.shroud_curve = self._bezier_curve(self.P_shroud)
        
    def _bezier_curve(self, points, n=100):
        """ Calculate bezier curve from control points """
        t = np.linspace(0, 1, n)
        curve = np.zeros((n, 2))
        for i in range(n):
            curve[i] = (1-t[i])**3 * points[0] + \
                       3*(1-t[i])**2 * t[i] * points[1] + \
                       3*(1-t[i]) * t[i]**2 * points[2] + \
                       t[i]**3 * points[3]
        return curve

    def plot_meridional_view(self, ax=None):
        """ Plot the meridional view on a given axis, or create a new plot."""
        if self.hub_curve is None or self.shroud_curve is None:
            self.generate_meridional_contour()

        create_figure = ax is None
        if create_figure:
            fig, ax = plt.subplots(figsize=(8, 6))
        
        ax.plot(self.hub_curve[:,0], self.hub_curve[:,1], 'b-', label='Hub', linewidth=2)
        ax.plot(self.shroud_curve[:,0], self.shroud_curve[:,1], 'g-', label='Shroud', linewidth=2)
        
        # Draw Inlet/Outlet lines
        ax.plot([self.P_hub[0,0], self.P_shroud[0,0]], [self.P_hub[0,1], self.P_shroud[0,1]], 'k--', label='Inlet')
        ax.plot([self.P_hub[-1,0], self.P_shroud[-1,0]], [self.P_hub[-1,1], self.P_shroud[-1,1]], 'r--', label='Outlet')
        
        ax.set_xlabel('Axial Coordinate z [m]')
        ax.set_ylabel('Radial Coordinate r [m]')
        ax.set_title(f'Meridional Contour (nq={self.dimensions["nq"]:.1f})')
        ax.axis('equal')
        ax.grid(True)
        ax.legend()
        
        if create_figure:
            plt.savefig('meridional_view.png')
            logger.info("Saved meridional_view.png")

    def report(self):
        logger.info("------ Pump Design Report ------")
        logger.info(f"Flow: {self.pump.Q_m3h} m3/h, Head: {self.pump.H} m, Speed: {self.pump.n_rpm} rpm")
        logger.info(f"Specific Speed (nq): {self.dimensions.get('nq', 0):.2f}")
        logger.info("\n--- Main Dimensions ---")
        logger.info(f"Suction Dia (ds): {self.dimensions.get('ds', 0)*1000:.1f} mm")
        logger.info(f"Hub Dia (dh):     {self.dimensions.get('dh', 0)*1000:.1f} mm")
        logger.info(f"Inlet Dia (d1):   {self.dimensions.get('d1', 0)*1000:.1f} mm")
        logger.info(f"Inlet Width (b1): {self.dimensions.get('b1', 0)*1000:.1f} mm")
        logger.info(f"Outlet Dia (d2):  {self.dimensions.get('d2', 0)*1000:.1f} mm")
        logger.info(f"Outlet Width (b2):{self.dimensions.get('b2', 0)*1000:.1f} mm")
        
        if self.velocity_triangle:
            logger.info("\n--- Blade Angles ---")
            logger.info(f"Inlet Angle (Beta1): {self.velocity_triangle['beta1']:.2f} deg")
            logger.info(f"Outlet Angle (Beta2): {self.velocity_triangle['beta2']:.2f} deg")
            logger.info(f"Number of Blades (Z): {self.velocity_triangle['Z']}")
        
        logger.info("--------------------------------")