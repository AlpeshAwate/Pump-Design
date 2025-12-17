import numpy as np
import math

class PerformanceAnalysis:
    """Performance analysis for centrifugal pumps using a more detailed loss model."""
    
    def __init__(self, impeller):
        self.impeller = impeller
        self.pump = impeller.pump
        self.performance_data = {}
        
        # Pre-calculate design point values
        self.Q_design = self.pump.Q_m3s
        self.H_design = self.pump.H
        self.n_rpm = self.pump.n_rpm
        self.d2 = self.impeller.dimensions['d2'] / 1000.0 # Convert mm to m
        self.b2 = self.impeller.dimensions['b2'] / 1000.0 # Convert mm to m
        self.u2 = self.impeller.velocity_triangle['u2']
        self.beta2_rad = math.radians(self.impeller.velocity_triangle['beta2'])
        self.Z = self.impeller.velocity_triangle['Z']

    def _get_fluid_properties(self, temperature_celsius):
        """
        Returns fluid properties (e.g., vapor pressure for water) based on temperature.
        Simplified for water.
        """
        # Vapor pressure of water (kPa) at various temperatures (Celsius)
        # Source: Engineering Toolbox, simplified data
        temp_points = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        pv_points_kpa = [0.61, 1.23, 2.34, 4.25, 7.38, 12.34, 19.92, 31.16, 47.36, 70.08, 101.325] # kPa
        
        if temperature_celsius <= temp_points[0]:
            P_v = pv_points_kpa[0] * 1000 # Pa
        elif temperature_celsius >= temp_points[-1]:
            P_v = pv_points_kpa[-1] * 1000 # Pa
        else:
            P_v = np.interp(temperature_celsius, temp_points, pv_points_kpa) * 1000 # Pa
            
        return {'P_v': P_v} # Returns vapor pressure in Pascals

    def _get_theoretical_head(self, Q):
        """Calculate theoretical head based on Euler's equation and slip factor."""
        if Q == 0:
            return self.H_design * 1.1 # Shutoff head approximation
            
        # Meridional velocity at outlet
        cm2 = Q / (math.pi * self.d2 * self.b2 * 0.85) # Assume 85% blockage factor
        
        # Ideal tangential velocity component
        cu2_ideal = self.u2 - (cm2 / math.tan(self.beta2_rad))
        
        # Slip factor (Stanitz)
        slip_factor = 1.0 - (0.63 * math.pi / self.Z)
        
        cu2 = cu2_ideal * slip_factor
        
        # Euler head
        H_th = (self.u2 * cu2) / self.pump.g
        return H_th

    def _get_hydraulic_losses(self, Q):
        """Calculate hydraulic losses (friction and shock)."""
        # Friction losses (proportional to Q^2)
        # Calibrate so that at design point, losses are a fraction of design head
        k_friction = (0.1 * self.H_design) / (self.Q_design**2) if self.Q_design > 0 else 0
        h_friction = k_friction * Q**2
        
        # Shock losses (due to off-design incidence)
        k_shock = (0.2 * self.H_design) / (self.Q_design**2) if self.Q_design > 0 else 0
        h_shock = k_shock * (self.Q_design - Q)**2
        
        return h_friction + h_shock

    def _calculate_suction_pipe_losses(self, Q, pipe_d, pipe_L, pipe_K, roughness_m):
        """
        Calculates head losses in the suction pipe for a given flow rate Q.
        Uses Darcy-Weisbach for major losses and K-factor for minor losses.
        Assumes water.
        """
        if Q <= 0 or pipe_d <= 0 or pipe_L <= 0:
            return 0
        
        Area = math.pi * (pipe_d / 2)**2
        V = Q / Area # Flow velocity in m/s
        
        # Reynolds number (for water at typical temp, kinematic viscosity ~1e-6 m^2/s)
        # Re = V * D / nu
        nu = 1.004e-6 # Kinematic viscosity of water at 20C
        Re = (V * pipe_d) / nu
        
        # Friction factor 'f' (Colebrook-White, simplified or for turbulent flow)
        # For simplicity, use an approximation for turbulent smooth pipes (Blasius, for Re < 1e5) or Nikuradse for rough pipes
        if Re < 2000: # Laminar
            f = 64 / Re
        elif Re > 4000: # Turbulent
            # Haaland equation approximation (explicit)
            f = (-1.8 * math.log10((roughness_m / (3.7 * pipe_d))**1.11 + 6.9 / Re))**-2
            if f < 0.008: f = 0.008 # Clamp to reasonable lower bound
        else: # Transition
            f = 0.02 # Assume transition friction factor
        
        # Major losses (friction)
        h_f_major = f * (pipe_L / pipe_d) * (V**2 / (2 * self.pump.g))
        
        # Minor losses (fittings, valves, entry/exit)
        h_f_minor = pipe_K * (V**2 / (2 * self.pump.g))
        
        return h_f_major + h_f_minor

    def calculate_hq_curve(self, q_range_factor=2.0, n_points=20):
        """Generate H-Q performance curve using a loss model."""
        Q_range = np.linspace(0, q_range_factor * self.Q_design, n_points)
        Q_range_m3h = Q_range * 3600
        
        H_curve = []
        for Q in Q_range:
            H_th = self._get_theoretical_head(Q)
            H_losses = self._get_hydraulic_losses(Q)
            H_actual = H_th - H_losses
            H_curve.append(max(0, H_actual))
            
        self.performance_data['Q_m3h'] = Q_range_m3h
        self.performance_data['H_curve'] = np.array(H_curve)
        return Q_range_m3h, H_curve

    def calculate_efficiency_curve(self):
        """Calculate overall efficiency vs flow rate."""
        if 'Q_m3h' not in self.performance_data:
            self.calculate_hq_curve()
            
        Q_range_m3s = self.performance_data['Q_m3h'] / 3600
        
        eta_curve = []
        for i, Q in enumerate(Q_range_m3s):
            H_th = self._get_theoretical_head(Q)
            H_actual = self.performance_data['H_curve'][i]
            
            # Hydraulic efficiency
            eta_h = H_actual / H_th if H_th > 0 else 0
            
            # Volumetric efficiency (leakage) - empirical
            eta_v = 1 - 0.05 * (self.Q_design / Q)**1.5 if Q > 0 else 0
            
            # Mechanical efficiency (disk friction, bearings) - empirical
            eta_m = 1 - 0.03 * (Q / self.Q_design)**-0.5 if Q > 0 else 0
            
            # Overall efficiency
            eta_overall = eta_h * eta_v * eta_m
            eta_curve.append(max(0, min(0.9, eta_overall))) # Clamp efficiency
            
        self.performance_data['efficiency'] = np.array(eta_curve)
        return eta_curve
    
    def calculate_power_curve(self):
        """Calculate power consumption vs flow rate"""
        if 'efficiency' not in self.performance_data:
            self.calculate_efficiency_curve()
        
        Q_range = self.performance_data['Q_m3h'] / 3600
        H_curve = self.performance_data['H_curve']
        eta_curve = self.performance_data['efficiency']
        
        # Power calculation: P = ρ * g * Q * H / η
        rho = self.pump.rho
        g = self.pump.g
        
        power_curve = []
        for i, Q in enumerate(Q_range):
            P_hydraulic = rho * g * Q * H_curve[i] / 1000  # kW
            P_shaft = P_hydraulic / eta_curve[i] if eta_curve[i] > 0 else 0
            power_curve.append(P_shaft)
        
        self.performance_data['power_kw'] = np.array(power_curve)
        return power_curve
    
    def calculate_npsh_required(self):
        """Calculate NPSH required vs flow rate"""
        if 'Q_m3h' not in self.performance_data:
            self.calculate_hq_curve()
        
        Q_range = self.performance_data['Q_m3h'] / 3600
        Q_design = self.pump.Q_m3s
        
        # NPSH required (empirical correlation)
        # NPSH_r = K * (Q/Q_design)^2 * (n/1000)^2 * (D1/1000)^2
        K_npshr = 0.6  # Empirical constant
        n_rpm_scaled = self.pump.n_rpm / 1000
        D1 = self.impeller.dimensions['d1']
        d1_scaled = D1 / 0.1 # Scale D1 to a reference (0.1m)
        
        npsh_curve = []
        for Q in Q_range:
            if Q <= 0: # NPSHr is typically highest at shutoff, but formula needs adjustment
                # At Q=0, q_ratio is 0, so (q_ratio**2) term makes NPSHr zero. This is incorrect.
                # Use a shutoff multiplier or a different correlation for Q=0.
                # For simplicity, assume NPSHr at shutoff is slightly higher than at design point.
                npsh_r_design = K_npshr * (n_rpm_scaled**2) * (d1_scaled**2)
                npsh_r = npsh_r_design * 1.2 # Approx 20% higher at shutoff
            else:
                q_ratio = Q / Q_design
                npsh_r = K_npshr * (q_ratio**2) * (n_rpm_scaled**2) * (d1_scaled**2)
            npsh_curve.append(max(0.5, npsh_r)) # Ensure a minimum NPSHr
        
        self.performance_data['npsh_required'] = np.array(npsh_curve)
        return npsh_curve

    def calculate_npsha_curve(self, P_atm, h_s, pipe_d, pipe_L, pipe_K, T_fluid_celsius, roughness_m=0.000045):
        """
        Calculates the Net Positive Suction Head Available (NPSHa) curve.
        
        P_atm (Pa): Atmospheric pressure
        h_s (m): Static suction head (positive if liquid level above pump centerline, negative if below)
        pipe_d (m): Suction pipe diameter
        pipe_L (m): Suction pipe total equivalent length (actual length + equivalent length of fittings)
        pipe_K (-): Sum of minor loss coefficients for all fittings in the suction line
        T_fluid_celsius (Celsius): Fluid temperature
        roughness_m (m): Absolute roughness of the suction pipe material (e.g., steel = 0.045mm)
        """
        if 'Q_m3h' not in self.performance_data:
            self.calculate_hq_curve()
            
        Q_range_m3s = self.performance_data['Q_m3h'] / 3600
        
        fluid_props = self._get_fluid_properties(T_fluid_celsius)
        P_v = fluid_props['P_v']
        
        rho = self.pump.rho
        g = self.pump.g
        
        npsha_curve = []
        for Q in Q_range_m3s:
            if Q < 0.0001: # Avoid division by zero at very low flow (use small non-zero Q or assume no loss)
                h_f = 0 # Assume negligible losses for very small flows
            else:
                h_f = self._calculate_suction_pipe_losses(Q, pipe_d, pipe_L, pipe_K, roughness_m)
            
            npsha = P_atm / (rho * g) + h_s - P_v / (rho * g) - h_f
            npsha_curve.append(max(0, npsha)) # NPSHa cannot be negative
            
        self.performance_data['npsha_curve'] = np.array(npsha_curve)
        return npsha_curve
    
    def get_operating_point(self, Q_operating_m3h):
        """Get performance at specific operating point"""
        # Ensure all necessary curves are calculated
        if 'Q_m3h' not in self.performance_data:
            # These will calculate hq, efficiency, power, and npshr
            self.calculate_hq_curve()
            self.calculate_efficiency_curve()
            self.calculate_power_curve()
            self.calculate_npsh_required()
        
        # Interpolate values at operating point
        Q_array = self.performance_data['Q_m3h']
        
        H_op = np.interp(Q_operating_m3h, Q_array, self.performance_data['H_curve'])
        eta_op = np.interp(Q_operating_m3h, Q_array, self.performance_data['efficiency'])
        P_op = np.interp(Q_operating_m3h, Q_array, self.performance_data['power_kw'])
        npsh_r_op = np.interp(Q_operating_m3h, Q_array, self.performance_data['npsh_required'])
        
        # NPSHa needs to be calculated and passed if available
        npsh_a_op = None
        if 'npsha_curve' in self.performance_data and len(self.performance_data['npsha_curve']) > 0:
            npsh_a_op = np.interp(Q_operating_m3h, Q_array, self.performance_data['npsha_curve'])
        
        return {
            'flow_m3h': Q_operating_m3h,
            'head_m': H_op,
            'efficiency': eta_op,
            'power_kw': P_op,
            'npsh_required_m': npsh_r_op,
            'npsh_available_m': npsh_a_op
        }
    
    def calculate_affinity_laws(self, new_speed_rpm=None, new_diameter_mm=None):
        """Calculate performance at different speed or diameter"""
        if not new_speed_rpm and not new_diameter_mm:
            return None
        
        # Current values
        n1 = self.pump.n_rpm
        d1 = self.impeller.dimensions['d2'] * 1000  # mm
        
        # New values
        n2 = new_speed_rpm if new_speed_rpm else n1
        d2 = new_diameter_mm if new_diameter_mm else d1
        
        # Affinity law ratios
        speed_ratio = n2 / n1
        diameter_ratio = d2 / d1
        
        # Calculate new performance
        Q_new = self.pump.Q_m3h * speed_ratio * (diameter_ratio**2)
        H_new = self.pump.H * (speed_ratio**2) * (diameter_ratio**2)
        P_new = self.pump.Q_m3s * self.pump.rho * self.pump.g * H_new / (0.7 * 1000)  # Assume 70% efficiency
        
        return {
            'speed_rpm': n2,
            'diameter_mm': d2,
            'flow_m3h': Q_new,
            'head_m': H_new,
            'power_kw': P_new
        }
    
    def performance_summary(self):
        """Generate performance summary"""
        if 'Q_m3h' not in self.performance_data: 
             self.calculate_hq_curve()
             self.calculate_efficiency_curve()
             self.calculate_power_curve()
             self.calculate_npsh_required()
        
        # Find best efficiency point
        eta_max_idx = np.argmax(self.performance_data['efficiency'])
        bep = self.get_operating_point(self.performance_data['Q_m3h'][eta_max_idx])
        
        # Design point
        design_point = self.get_operating_point(self.pump.Q_m3h)
        
        return {
            'design_point': design_point,
            'best_efficiency_point': bep,
            'max_efficiency': np.max(self.performance_data['efficiency']),
            'shutoff_head': self.performance_data['H_curve'][0],
            'max_flow': self.performance_data['Q_m3h'][-1]
        }