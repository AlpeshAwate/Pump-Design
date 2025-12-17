"""
Calculation Collector Service

This service collects and organizes all calculations from the pump design process
for display and export to Word documents.
"""

import math
from datetime import datetime
from typing import Dict, List, Any, Optional

class CalculationCollector:
    """Collects and organizes pump design calculations for review and export."""
    
    def __init__(self):
        self.calculations = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'version': '1.0'
            },
            'units': {},
            'design_inputs': {},
            'specific_speed': {},
            'impeller_inlet': {},
            'impeller_outlet': {},
            'blade_angles': {},
            'diffuser': {},
            'volute': {},
            'performance': {},
            'summary': {}
        }
    
    def set_units(self):
        """Define unit definitions for the report."""
        self.calculations['units'] = {
            'flow_rate': 'm³/h (cubic meters per hour)',
            'head': 'm (meters)',
            'speed': 'rpm (revolutions per minute)',
            'diameter': 'mm (millimeters)',
            'pressure': 'Pa (Pascals), bar (1 bar = 100,000 Pa)',
            'temperature': '°C (degrees Celsius)',
            'density': 'kg/m³ (kilograms per cubic meter)',
            'power': 'kW (kilowatts)',
            'efficiency': '% (percentage)',
            'angle': '° (degrees)',
            'velocity': 'm/s (meters per second)'
        }
    
    def collect_from_pump(self, pump):
        """Collect calculations from the pump object."""
        if not pump:
            return
            
        self.calculations['design_inputs'] = {
            'flow_rate_m3h': pump.Q_m3h,
            'flow_rate_m3s': pump.Q_m3s,
            'total_head': pump.H_total,
            'head_per_stage': pump.H,
            'speed_rpm': pump.n_rpm,
            'stages': pump.stages,
            'hub_diameter_mm': pump.hub_dia_m * 1000,
            'fluid_density': pump.rho,
            'gravity': pump.g
        }
    
    def collect_from_impeller(self, impeller):
        """Collect calculations from the impeller object."""
        if not impeller:
            return
            
        # Specific speed calculation
        self.calculations['specific_speed'] = {
            'nq': impeller.dimensions['nq'],
            'formula': 'nq = n × √Q / H^0.75',
            'calculation_steps': {
                'n_rpm': impeller.pump.n_rpm,
                'Q_m3s': impeller.pump.Q_m3s,
                'H_m': impeller.pump.H,
                'sqrt_Q': math.sqrt(impeller.pump.Q_m3s),
                'H_075': impeller.pump.H ** 0.75,
                'result': impeller.dimensions['nq']
            },
            'pump_type': self._get_pump_type(impeller.dimensions['nq'])
        }
        
        # Impeller inlet design
        self.calculations['impeller_inlet'] = {
            'suction_diameter_mm': impeller.ds * 1000,
            'inlet_diameter_mm': impeller.dimensions['d1'] * 1000,
            'inlet_width_mm': impeller.dimensions['b1'] * 1000,
            'inlet_velocity_mps': impeller.cm1,
            'calculations': {
                'suction_diameter': {
                    'formula': 'ds = √(4Q/(π×cm1) + dh²)',
                    'Q': impeller.pump.Q_m3s,
                    'cm1': impeller.cm1,
                    'dh': impeller.pump.hub_dia_m,
                    'result_mm': impeller.ds * 1000
                },
                'inlet_diameter': {
                    'formula': 'd1 = ds × 1.05',
                    'ds_mm': impeller.ds * 1000,
                    'result_mm': impeller.dimensions['d1'] * 1000
                }
            }
        }
        
        # Impeller outlet design
        self.calculations['impeller_outlet'] = {
            'head_coefficient': impeller.psi,
            'tip_speed_mps': impeller.u2,
            'outlet_diameter_mm': impeller.dimensions['d2'] * 1000,
            'outlet_width_mm': impeller.dimensions['b2'] * 1000,
            'calculations': {
                'head_coefficient': {
                    'formula': 'ψ = 1.2 - 0.006×nq',
                    'nq': impeller.dimensions['nq'],
                    'result': impeller.psi
                },
                'tip_speed': {
                    'formula': 'u2 = √(2gH/ψ)',
                    'g': impeller.pump.g,
                    'H': impeller.pump.H,
                    'psi': impeller.psi,
                    'result_mps': impeller.u2
                },
                'outlet_diameter': {
                    'formula': 'd2 = u2×60/(π×n)',
                    'u2': impeller.u2,
                    'n': impeller.pump.n_rpm,
                    'result_mm': impeller.dimensions['d2'] * 1000
                }
            }
        }
        
        # Blade angles
        self.calculations['blade_angles'] = {
            'inlet_angle_deg': impeller.velocity_triangle['beta1'],
            'outlet_angle_deg': impeller.velocity_triangle['beta2'],
            'number_of_blades': impeller.velocity_triangle['Z'],
            'calculations': {
                'inlet_angle': {
                    'formula': 'β1 = arctan(cm1/u1) + incidence',
                    'cm1': impeller.cm1,
                    'u1': impeller.u1,
                    'flow_angle': math.degrees(math.atan(impeller.cm1/impeller.u1)),
                    'incidence_deg': 3.0,
                    'result_deg': impeller.velocity_triangle['beta1']
                },
                'outlet_angle': {
                    'formula': 'β2 = arctan(cm2/(u2 - cu2/σ))',
                    'cm2': impeller.cm2,
                    'u2': impeller.u2,
                    'cu2': impeller.velocity_triangle['cu2'],
                    'slip_factor': 1.0 - 0.63 * math.pi / impeller.velocity_triangle['Z'],
                    'result_deg': impeller.velocity_triangle['beta2']
                }
            }
        }
    
    def collect_from_diffuser(self, diffuser):
        """Collect calculations from the diffuser object."""
        if not diffuser:
            return
            
        self.calculations['diffuser'] = {
            'inlet_diameter_mm': diffuser.dimensions['d3'] * 1000,
            'outlet_diameter_mm': diffuser.dimensions['d4'] * 1000,
            'calculations': {
                'inlet_diameter': {
                    'formula': 'd3 = d2 × 1.08',
                    'd2_mm': diffuser.impeller.dimensions['d2'] * 1000,
                    'result_mm': diffuser.dimensions['d3'] * 1000
                },
                'outlet_diameter': {
                    'formula': 'd4 = d2 × 1.20',
                    'd2_mm': diffuser.impeller.dimensions['d2'] * 1000,
                    'result_mm': diffuser.dimensions['d4'] * 1000
                }
            }
        }
    
    def collect_from_volute(self, volute):
        """Collect calculations from the volute object."""
        if not volute:
            return
            
        self.calculations['volute'] = {
            'throat_diameter_mm': volute.dimensions['d_throat'] * 1000,
            'base_circle_mm': volute.dimensions['d_base'] * 1000,
            'throat_area_m2': volute.dimensions['A_throat'],
            'calculations': {
                'throat_velocity': {
                    'formula': 'c_v = k×√(2gH)',
                    'k': 0.35,
                    'g': volute.diffuser.impeller.pump.g,
                    'H': volute.diffuser.impeller.pump.H,
                    'result_mps': 0.35 * math.sqrt(2 * volute.diffuser.impeller.pump.g * volute.diffuser.impeller.pump.H)
                },
                'throat_area': {
                    'formula': 'A_throat = Q/c_v',
                    'Q': volute.diffuser.impeller.pump.Q_m3s,
                    'c_v': 0.35 * math.sqrt(2 * volute.diffuser.impeller.pump.g * volute.diffuser.impeller.pump.H),
                    'result_m2': volute.dimensions['A_throat']
                }
            }
        }
    
    def collect_from_performance(self, performance):
        """Collect performance calculations."""
        if not performance:
            return
            
        # This would be populated with actual performance data
        self.calculations['performance'] = {
            'efficiency_curve': 'See performance plot',
            'power_curve': 'See performance plot',
            'npsh_calculations': 'See performance plot'
        }
    
    def create_summary_table(self):
        """Create a summary table of key parameters."""
        inputs = self.calculations['design_inputs']
        specific_speed = self.calculations['specific_speed']
        impeller_inlet = self.calculations['impeller_inlet']
        impeller_outlet = self.calculations['impeller_outlet']
        blade_angles = self.calculations['blade_angles']
        
        self.calculations['summary'] = {
            'parameters': [
                {'name': 'Flow Rate', 'value': inputs['flow_rate_m3h'], 'unit': 'm³/h'},
                {'name': 'Total Head', 'value': inputs['total_head'], 'unit': 'm'},
                {'name': 'Speed', 'value': inputs['speed_rpm'], 'unit': 'rpm'},
                {'name': 'Stages', 'value': inputs['stages'], 'unit': ''},
                {'name': 'Specific Speed (nq)', 'value': specific_speed['nq'], 'unit': ''},
                {'name': 'Pump Type', 'value': specific_speed['pump_type'], 'unit': ''},
                {'name': 'Suction Diameter', 'value': impeller_inlet['suction_diameter_mm'], 'unit': 'mm'},
                {'name': 'Inlet Diameter (d1)', 'value': impeller_inlet['inlet_diameter_mm'], 'unit': 'mm'},
                {'name': 'Outlet Diameter (d2)', 'value': impeller_outlet['outlet_diameter_mm'], 'unit': 'mm'},
                {'name': 'Inlet Width (b1)', 'value': impeller_inlet['inlet_width_mm'], 'unit': 'mm'},
                {'name': 'Outlet Width (b2)', 'value': impeller_outlet['outlet_width_mm'], 'unit': 'mm'},
                {'name': 'Inlet Blade Angle (β1)', 'value': blade_angles['inlet_angle_deg'], 'unit': '°'},
                {'name': 'Outlet Blade Angle (β2)', 'value': blade_angles['outlet_angle_deg'], 'unit': '°'},
                {'name': 'Number of Blades', 'value': blade_angles['number_of_blades'], 'unit': ''}
            ]
        }
    
    def get_formatted_calculations(self) -> str:
        """Return calculations as a formatted string for display."""
        lines = []
        lines.append("="*80)
        lines.append("CENTRIFUGAL PUMP DESIGN CALCULATION REVIEW")
        lines.append("="*80)
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(""*80)
        
        # Add units section
        lines.append("\n1. UNIT DEFINITIONS")
        lines.append("-"*80)
        for unit, description in self.calculations['units'].items():
            lines.append(f"   {unit.upper()}: {description}")
        
        # Add design inputs
        lines.append("\n2. DESIGN INPUTS")
        lines.append("-"*80)
        inputs = self.calculations['design_inputs']
        lines.append(f"   Flow Rate: {inputs['flow_rate_m3h']:.2f} m³/h ({inputs['flow_rate_m3s']:.6f} m³/s)")
        lines.append(f"   Total Head: {inputs['total_head']:.2f} m")
        lines.append(f"   Speed: {inputs['speed_rpm']:.1f} rpm")
        lines.append(f"   Stages: {inputs['stages']}")
        lines.append(f"   Head per Stage: {inputs['head_per_stage']:.2f} m")
        lines.append(f"   Hub Diameter: {inputs['hub_diameter_mm']:.1f} mm")
        
        # Add specific speed
        lines.append("\n3. SPECIFIC SPEED CALCULATION")
        lines.append("-"*80)
        ss = self.calculations['specific_speed']
        lines.append(f"   Formula: {ss['formula']}")
        lines.append(f"   Calculation: {inputs['speed_rpm']:.1f} × √{inputs['flow_rate_m3s']:.6f} / {inputs['head_per_stage']:.2f}^0.75")
        lines.append(f"   Result: nq = {ss['nq']:.2f}")
        lines.append(f"   Pump Type: {ss['pump_type']}")
        
        # Add more sections...
        lines.append("\n... (additional calculation sections)")
        
        return "\n".join(lines)
    
    def _get_pump_type(self, nq: float) -> str:
        """Determine pump type based on specific speed."""
        if nq < 40:
            return "Radial Flow"
        elif nq < 80:
            return "Mixed Flow"
        else:
            return "Axial Flow"