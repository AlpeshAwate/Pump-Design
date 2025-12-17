import json
import os
from datetime import datetime

class DesignLibrary:
    def __init__(self):
        self.library_dir = "design_library"
        if not os.path.exists(self.library_dir):
            os.makedirs(self.library_dir)
    
    def save_design(self, pump, impeller, blade_design=None, name=None):
        """Save current design to library"""
        if name is None:
            name = f"design_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        design_data = {
            'name': name,
            'timestamp': datetime.now().isoformat(),
            'pump': {
                'Q_m3h': pump.Q_m3h,
                'H_total': pump.H_total,
                'n_rpm': pump.n_rpm,
                'stages': pump.stages,
                'hub_dia_mm': pump.hub_dia_m * 1000
            },
            'impeller': {
                'd1': impeller.dimensions['d1'] * 1000,
                'd2': impeller.dimensions['d2'] * 1000,
                'b1': impeller.dimensions['b1'] * 1000,
                'b2': impeller.dimensions['b2'] * 1000,
                'nq': impeller.dimensions['nq'],
                'beta1': impeller.velocity_triangle['beta1'],
                'beta2': impeller.velocity_triangle['beta2'],
                'Z': impeller.velocity_triangle['Z'],
                'u2': impeller.u2,
                'psi': impeller.psi
            },
            'bezier_params': {
                'hub_p1_z': impeller.P_hub[1, 0] / (impeller.P_hub[-1, 0] if impeller.P_hub[-1, 0] > 0 else 1),
                'hub_p1_r': (impeller.P_hub[1, 1] - impeller.P_hub[0, 1]) / (impeller.P_hub[-1, 1] - impeller.P_hub[0, 1]) if (impeller.P_hub[-1, 1] - impeller.P_hub[0, 1]) > 0 else 0,
                'hub_p2_z': impeller.P_hub[2, 0] / (impeller.P_hub[-1, 0] if impeller.P_hub[-1, 0] > 0 else 1),
                'hub_p2_r': impeller.P_hub[2, 1] / impeller.P_hub[-1, 1] if impeller.P_hub[-1, 1] > 0 else 0,
                'shroud_p1_z': impeller.P_shroud[1, 0] / (impeller.P_shroud[-1, 0] if impeller.P_shroud[-1, 0] > 0 else 1),
                'shroud_p1_r': (impeller.P_shroud[1, 1] - impeller.P_shroud[0, 1]) / (impeller.P_shroud[-1, 1] - impeller.P_shroud[0, 1]) if (impeller.P_shroud[-1, 1] - impeller.P_shroud[0, 1]) > 0 else 0,
                'shroud_p2_z': impeller.P_shroud[2, 0] / (impeller.P_shroud[-1, 0] if impeller.P_shroud[-1, 0] > 0 else 1),
                'shroud_p2_r': impeller.P_shroud[2, 1] / impeller.P_shroud[-1, 1] if impeller.P_shroud[-1, 1] > 0 else 0
            }
        }
        
        if blade_design:
            design_data['blade'] = {
                'wrap_angle': blade_design.blade_data.get('wrap_angle', 0),
                'blade_loading': blade_design.blade_data.get('blade_loading', 0),
                'diffusion_factor': blade_design.blade_data.get('diffusion_factor', 0),
                't_inlet': blade_design.blade_data.get('t_inlet', 3),
                't_outlet': blade_design.blade_data.get('t_outlet', 2)
            }
        
        filename = os.path.join(self.library_dir, f"{name}.json")
        with open(filename, 'w') as f:
            json.dump(design_data, f, indent=2)
        
        return filename
    
    def load_design(self, filename):
        """Load design from library"""
        filepath = os.path.join(self.library_dir, filename) if not os.path.isabs(filename) else filename
        
        with open(filepath, 'r') as f:
            design_data = json.load(f)
        
        return design_data
    
    def list_designs(self):
        """List all saved designs"""
        designs = []
        for filename in os.listdir(self.library_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.library_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        designs.append({
                            'filename': filename,
                            'name': data.get('name', filename),
                            'timestamp': data.get('timestamp', 'Unknown'),
                            'Q': data['pump']['Q_m3h'],
                            'H': data['pump']['H_total'],
                            'n': data['pump']['n_rpm'],
                            'nq': data['impeller']['nq']
                        })
                except:
                    pass
        
        return sorted(designs, key=lambda x: x['timestamp'], reverse=True)
    
    def delete_design(self, filename):
        """Delete design from library"""
        filepath = os.path.join(self.library_dir, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    
    def compare_designs(self, design_list):
        """Compare multiple designs"""
        comparison = {
            'designs': [],
            'parameters': ['Q', 'H', 'n', 'd2', 'b2', 'beta2', 'Z', 'nq', 'u2']
        }
        
        for design_data in design_list:
            comparison['designs'].append({
                'name': design_data['name'],
                'Q': design_data['pump']['Q_m3h'],
                'H': design_data['pump']['H_total'],
                'n': design_data['pump']['n_rpm'],
                'd2': design_data['impeller']['d2'],
                'b2': design_data['impeller']['b2'],
                'beta2': design_data['impeller']['beta2'],
                'Z': design_data['impeller']['Z'],
                'nq': design_data['impeller']['nq'],
                'u2': design_data['impeller']['u2']
            })
        
        return comparison
    
    def export_comparison_csv(self, comparison, filename='design_comparison.csv'):
        """Export comparison to CSV"""
        with open(filename, 'w') as f:
            # Header
            f.write("Parameter," + ",".join([d['name'] for d in comparison['designs']]) + "\n")
            
            # Data rows
            params = {
                'Q': 'Flow Rate (m³/h)',
                'H': 'Head (m)',
                'n': 'Speed (rpm)',
                'd2': 'Outlet Dia (mm)',
                'b2': 'Outlet Width (mm)',
                'beta2': 'Outlet Angle (°)',
                'Z': 'Blade Count',
                'nq': 'Specific Speed',
                'u2': 'Tip Speed (m/s)'
            }
            
            for param, label in params.items():
                values = [str(d[param]) for d in comparison['designs']]
                f.write(f"{label}," + ",".join(values) + "\n")
        
        return filename