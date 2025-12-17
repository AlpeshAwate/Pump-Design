import math

class DesignValidator:
    def __init__(self, impeller, pump, material=None):
        self.impeller = impeller
        self.pump = pump
        self.material = material
        self.warnings = []
        self.errors = []
        self.info = []
        
    def validate_all(self):
        """Run all validation checks"""
        self.warnings = []
        self.errors = []
        self.info = []
        
        self.check_specific_speed()
        self.check_flow_coefficient()
        self.check_head_coefficient()
        self.check_blade_angles()
        self.check_blade_count()
        self.check_dimensions()
        self.check_velocities()
        self.check_npsh()
        self.check_manufacturing(self.material)
        self.check_stress(self.material)
        
        return {
            'errors': self.errors,
            'warnings': self.warnings,
            'info': self.info,
            'is_valid': len(self.errors) == 0
        }
    
    def check_specific_speed(self):
        """Check if specific speed is in reasonable range"""
        nq = self.impeller.dimensions['nq']
        
        if nq < 10:
            self.warnings.append(f"Very low specific speed (nq={nq:.1f}). Consider multi-stage design.")
        elif nq > 120:
            self.errors.append(f"Specific speed too high (nq={nq:.1f}). Use mixed-flow or axial design.")
        elif 10 <= nq <= 40:
            self.info.append(f"Radial impeller design (nq={nq:.1f}) - Good for high head, low flow.")
        elif 40 < nq <= 80:
            self.info.append(f"Francis-type impeller (nq={nq:.1f}) - Good general purpose design.")
        elif 80 < nq <= 120:
            self.warnings.append(f"High specific speed (nq={nq:.1f}). Consider mixed-flow design.")
    
    def check_flow_coefficient(self):
        """Check flow coefficient"""
        Q = self.pump.Q_m3s
        u2 = self.impeller.u2
        d2 = self.impeller.dimensions['d2']
        b2 = self.impeller.dimensions['b2']
        
        phi = Q / (math.pi * d2 * b2 * u2)
        
        if phi < 0.01:
            self.warnings.append(f"Very low flow coefficient (φ={phi:.4f}). Impeller may be oversized.")
        elif phi > 0.15:
            self.warnings.append(f"High flow coefficient (φ={phi:.4f}). Risk of flow separation.")
        else:
            self.info.append(f"Flow coefficient φ={phi:.4f} - Within normal range (0.01-0.15).")
    
    def check_head_coefficient(self):
        """Check head coefficient"""
        psi = self.impeller.psi
        
        if psi < 0.3:
            self.warnings.append(f"Low head coefficient (ψ={psi:.3f}). Low efficiency expected.")
        elif psi > 1.5:
            self.warnings.append(f"High head coefficient (ψ={psi:.3f}). Risk of cavitation.")
        else:
            self.info.append(f"Head coefficient ψ={psi:.3f} - Within normal range (0.3-1.5).")
    
    def check_blade_angles(self):
        """Check blade angles"""
        beta1 = self.impeller.velocity_triangle['beta1']
        beta2 = self.impeller.velocity_triangle['beta2']
        
        if beta1 < 10:
            self.warnings.append(f"Very small inlet angle (β1={beta1:.1f}°). Risk of flow separation.")
        elif beta1 > 45:
            self.warnings.append(f"Large inlet angle (β1={beta1:.1f}°). High incidence losses.")
        
        if beta2 < 15:
            self.errors.append(f"Outlet angle too small (β2={beta2:.1f}°). Minimum 15° recommended.")
        elif beta2 > 60:
            self.warnings.append(f"Large outlet angle (β2={beta2:.1f}°). Risk of backflow.")
        elif 20 <= beta2 <= 40:
            self.info.append(f"Outlet angle β2={beta2:.1f}° - Optimal range for radial impellers.")
    
    def check_blade_count(self):
        """Check number of blades"""
        Z = self.impeller.velocity_triangle['Z']
        nq = self.impeller.dimensions['nq']
        
        # Pfleiderer formula for optimal blade count
        Z_opt = 6.5 * (self.impeller.dimensions['d1'] + self.impeller.dimensions['d2']) / \
                (2 * self.impeller.dimensions['d2'] - self.impeller.dimensions['d1']) * \
                math.sin((self.impeller.velocity_triangle['beta1'] + self.impeller.velocity_triangle['beta2']) / 2 * math.pi / 180)
        
        if Z < 4:
            self.warnings.append(f"Too few blades (Z={Z}). Minimum 4-5 recommended.")
        elif Z > 12:
            self.warnings.append(f"Too many blades (Z={Z}). High friction losses expected.")
        
        if abs(Z - Z_opt) > 2:
            self.info.append(f"Current blade count Z={Z}, Pfleiderer optimal ≈{Z_opt:.0f}")
    
    def check_dimensions(self):
        """Check dimensional ratios"""
        d1 = self.impeller.dimensions['d1']
        d2 = self.impeller.dimensions['d2']
        b2 = self.impeller.dimensions['b2']
        
        # Diameter ratio
        d_ratio = d1 / d2
        if d_ratio < 0.3:
            self.warnings.append(f"Low diameter ratio (d1/d2={d_ratio:.2f}). High inlet velocities.")
        elif d_ratio > 0.8:
            self.warnings.append(f"High diameter ratio (d1/d2={d_ratio:.2f}). Low head generation.")
        else:
            self.info.append(f"Diameter ratio d1/d2={d_ratio:.2f} - Good range (0.3-0.8).")
        
        # Width ratio
        b_ratio = b2 / d2
        if b_ratio < 0.02:
            self.errors.append(f"Outlet width too small (b2/d2={b_ratio:.3f}). Manufacturing difficult.")
        elif b_ratio > 0.15:
            self.warnings.append(f"Large outlet width (b2/d2={b_ratio:.3f}). Disk friction losses.")
        else:
            self.info.append(f"Width ratio b2/d2={b_ratio:.3f} - Normal range (0.02-0.15).")
    
    def check_velocities(self):
        """Check velocity limits"""
        u2 = self.impeller.u2
        cm1 = self.impeller.cm1
        cm2 = self.impeller.cm2
        
        # Tip speed check
        if u2 > 80:
            self.warnings.append(f"High tip speed (u2={u2:.1f} m/s). Stress and cavitation risk.")
        elif u2 > 100:
            self.errors.append(f"Tip speed too high (u2={u2:.1f} m/s). Maximum 100 m/s for cast iron.")
        
        # Meridional velocity check
        if cm1 < 1:
            self.warnings.append(f"Very low inlet velocity (cm1={cm1:.2f} m/s). Large impeller size.")
        elif cm1 > 8:
            self.warnings.append(f"High inlet velocity (cm1={cm1:.2f} m/s). NPSH risk.")
        
        if cm2 < 2:
            self.warnings.append(f"Low outlet velocity (cm2={cm2:.2f} m/s). Poor diffusion.")
        elif cm2 > 15:
            self.warnings.append(f"High outlet velocity (cm2={cm2:.2f} m/s). High losses.")
    
    def check_npsh(self):
        """Check NPSH requirements"""
        # Thoma cavitation coefficient
        sigma = 0.1 + 0.0015 * self.impeller.dimensions['nq']
        NPSH_req = sigma * self.pump.H
        
        if NPSH_req > 10:
            self.warnings.append(f"High NPSH required ({NPSH_req:.1f} m). Cavitation risk.")
        else:
            self.info.append(f"NPSH required ≈{NPSH_req:.1f} m (Thoma correlation).")
        
        # Suction specific speed
        nss = self.pump.n_rpm * math.sqrt(self.pump.Q_m3s) / (NPSH_req ** 0.75)
        
        if nss > 11000:
            self.warnings.append(f"High suction specific speed (nss={nss:.0f}). Cavitation likely.")
        elif nss < 7000:
            self.info.append(f"Good suction specific speed (nss={nss:.0f}). Low cavitation risk.")
    
    def check_manufacturing(self, material=None):
        """Check manufacturing constraints"""
        d2_mm = self.impeller.dimensions['d2'] * 1000
        b2_mm = self.impeller.dimensions['b2'] * 1000
        
        # Minimum dimensions
        if d2_mm < 50:
            self.warnings.append(f"Manufacturing: Small impeller diameter ({d2_mm:.1f} mm). Precision machining required.")
        
        if b2_mm < 3:
            self.errors.append(f"Manufacturing: Outlet width too small ({b2_mm:.1f} mm). Minimum 3 mm for casting/machining.")
        elif b2_mm < 5 and material and "Casting" in material.get("manufacturability", []):
            self.warnings.append(f"Manufacturing: Narrow outlet width ({b2_mm:.1f} mm) may be difficult for casting.")
        
        # Blade thickness check (if available)
        beta2 = self.impeller.velocity_triangle['beta2']
        if beta2 < 20:
            self.warnings.append("Manufacturing: Small blade angle may result in a thin trailing edge. Consider thickening.")

    def check_stress(self, material=None):
        """Check mechanical stress due to rotation"""
        if material is None:
            self.info.append("Stress Analysis: Skipped (no material selected).")
            return

        u2 = self.impeller.u2
        material_density = material['density']
        yield_strength_mpa = material['yield_strength']
        
        # Simplified hoop stress calculation for a rotating disk: stress = rho * u2^2
        # This is a conservative first-order approximation.
        stress_mpa = (material_density * u2**2) / 1e6  # Convert to MPa
        
        safety_factor = 1.5
        allowable_stress_mpa = yield_strength_mpa / safety_factor
        
        if stress_mpa > allowable_stress_mpa:
            self.errors.append(f"Stress Analysis: FAILED. Estimated stress ({stress_mpa:.1f} MPa) exceeds allowable limit ({allowable_stress_mpa:.1f} MPa) for the selected material. (Yield: {yield_strength_mpa} MPa, Safety Factor: {safety_factor}).")
        else:
            self.info.append(f"Stress Analysis: PASSED. Estimated stress ({stress_mpa:.1f} MPa) is within the allowable limit ({allowable_stress_mpa:.1f} MPa).")
    
    def get_summary(self):
        """Get validation summary as formatted text"""
        result = self.validate_all()
        
        summary = "="*60 + "\n"
        summary += "DESIGN VALIDATION REPORT\n"
        summary += "="*60 + "\n\n"
        
        if result['is_valid']:
            summary += "✓ DESIGN IS VALID\n\n"
        else:
            summary += "✗ DESIGN HAS ERRORS - REVIEW REQUIRED\n\n"
        
        if result['errors']:
            summary += f"ERRORS ({len(result['errors'])}):\n"
            summary += "-"*60 + "\n"
            for i, err in enumerate(result['errors'], 1):
                summary += f"{i}. {err}\n"
            summary += "\n"
        
        if result['warnings']:
            summary += f"WARNINGS ({len(result['warnings'])}):\n"
            summary += "-"*60 + "\n"
            for i, warn in enumerate(result['warnings'], 1):
                summary += f"{i}. {warn}\n"
            summary += "\n"
        
        if result['info']:
            summary += f"INFORMATION ({len(result['info'])}):\n"
            summary += "-"*60 + "\n"
            for i, info in enumerate(result['info'], 1):
                summary += f"{i}. {info}\n"
            summary += "\n"
        
        summary += "="*60 + "\n"
        
        return summary