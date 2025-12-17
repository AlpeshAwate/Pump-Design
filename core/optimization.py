import numpy as np
from scipy.optimize import minimize
from .pump import CentrifugalPump, Impeller
from .performance_analysis import PerformanceAnalysis
from .logger import logger

class PumpOptimizer:
    """Optimization engine for centrifugal pump design"""
    
    def __init__(self, Q_m3h, H_m, n_rpm, stages=1):
        self.Q_m3h = Q_m3h
        self.H_m = H_m
        self.n_rpm = n_rpm
        self.stages = stages
        self.best_design = None
        self.optimization_history = []
        self.fixed_hub_dia = 20.0
    
    def objective_function(self, params):
        """Objective function to maximize efficiency"""
        try:
            # Extract parameters (hub diameter is fixed)
            hub_p1_z, hub_p1_r, hub_p2_z, hub_p2_r, shroud_p1_z, shroud_p1_r, shroud_p2_z, shroud_p2_r, n_blades = params
            
            # Create pump with fixed hub diameter
            pump = CentrifugalPump(self.Q_m3h, self.H_m, self.n_rpm, stages=self.stages, hub_dia_mm=self.fixed_hub_dia)
            impeller = Impeller(pump)
            impeller.calculate_main_dimensions()
            impeller.calculate_blade_angles()
            
            # Update blade count
            impeller.velocity_triangle['Z'] = int(n_blades)
            
            # Generate meridional contour
            impeller.generate_meridional_contour_independent(
                hub_p1=(hub_p1_z, hub_p1_r), hub_p2=(hub_p2_z, hub_p2_r),
                shroud_p1=(shroud_p1_z, shroud_p1_r), shroud_p2=(shroud_p2_z, shroud_p2_r)
            )
            
            # Calculate performance
            performance = PerformanceAnalysis(impeller)
            performance.calculate_hq_curve()
            eta_curve = performance.calculate_efficiency_curve()
            
            # Get efficiency at design point
            design_point = performance.get_operating_point(self.Q_m3h)
            efficiency = design_point['efficiency']
            
            # Penalty for invalid designs
            penalties = 0
            
            # Check geometric constraints
            d1 = impeller.dimensions['d1'] * 1000
            d2 = impeller.dimensions['d2'] * 1000
            if d2 <= d1 * 1.1:  # d2 must be > d1
                penalties += 1000
            
            # Check blade loading
            if hasattr(impeller, 'velocity_triangle'):
                beta1 = impeller.velocity_triangle['beta1']
                beta2 = impeller.velocity_triangle['beta2']
                if beta1 < 10 or beta1 > 60:  # Reasonable blade angles
                    penalties += 100
                if beta2 < 15 or beta2 > 45:
                    penalties += 100
            
            # Check NPSH
            npsh_required = design_point['npsh_required_m']
            if npsh_required > 10:  # Excessive NPSH requirement
                penalties += 50
            
            # Objective: maximize efficiency (minimize negative efficiency)
            objective = -efficiency + penalties
            
            # Store in history
            self.optimization_history.append({
                'params': params.copy(),
                'efficiency': efficiency,
                'objective': objective,
                'penalties': penalties
            })
            
            return objective
            
        except Exception as e:
            logger.error(f"Error in objective function: {e}")
            return 1000  # Large penalty for failed evaluations
    
    def optimize_design(self, method='efficiency', fixed_hub_dia=None):
        """Run optimization to find best design"""
        
        # Set fixed hub diameter
        self.fixed_hub_dia = fixed_hub_dia if fixed_hub_dia is not None else 20.0
        
        # Initial guess (reasonable starting point, no hub diameter)
        x0 = [
            0.3,     # hub_p1_z
            0.0,     # hub_p1_r
            1.0,     # hub_p2_z
            0.6,     # hub_p2_r
            0.36,    # shroud_p1_z
            0.0,     # shroud_p1_r
            0.95,    # shroud_p2_z
            0.6,     # shroud_p2_r
            6.0      # n_blades
        ]
        
        # Parameter bounds (no hub diameter)
        bounds = [
            (0.1, 0.8),   # hub_p1_z
            (-0.2, 0.5),  # hub_p1_r
            (0.5, 1.5),   # hub_p2_z
            (0.3, 1.0),   # hub_p2_r
            (0.1, 0.8),   # shroud_p1_z
            (-0.2, 0.5),  # shroud_p1_r
            (0.5, 1.2),   # shroud_p2_z
            (0.3, 1.0),   # shroud_p2_r
            (4, 12)       # n_blades
        ]
        
        # Run optimization
        result = minimize(
            self.objective_function,
            x0,
            method='L-BFGS-B',
            bounds=bounds,
            options={'maxiter': 50, 'disp': False}
        )
        
        # Store best design
        if result.success:
            self.best_design = {
                'params': result.x,
                'fixed_hub_dia': self.fixed_hub_dia,
                'efficiency': -result.fun if result.fun < 0 else 0,
                'success': True,
                'message': 'Optimization completed successfully'
            }
        else:
            self.best_design = {
                'params': x0,
                'fixed_hub_dia': self.fixed_hub_dia,
                'efficiency': 0,
                'success': False,
                'message': f'Optimization failed: {result.message}'
            }
        
        return self.best_design
    
    def multi_objective_optimize(self, fixed_hub_dia=None):
        """Multi-objective optimization (efficiency + NPSH + cost)"""
        
        # Set fixed hub diameter
        self.fixed_hub_dia = fixed_hub_dia if fixed_hub_dia is not None else 20.0
        
        def multi_objective(params):
            try:
                hub_p1_z, hub_p1_r, hub_p2_z, hub_p2_r, shroud_p1_z, shroud_p1_r, shroud_p2_z, shroud_p2_r, n_blades = params
                
                pump = CentrifugalPump(self.Q_m3h, self.H_m, self.n_rpm, stages=self.stages, hub_dia_mm=self.fixed_hub_dia)
                impeller = Impeller(pump)
                impeller.calculate_main_dimensions()
                impeller.calculate_blade_angles()
                impeller.velocity_triangle['Z'] = int(n_blades)
                
                impeller.generate_meridional_contour_independent(
                    hub_p1=(hub_p1_z, hub_p1_r), hub_p2=(hub_p2_z, hub_p2_r),
                    shroud_p1=(shroud_p1_z, shroud_p1_r), shroud_p2=(shroud_p2_z, shroud_p2_r)
                )
                
                performance = PerformanceAnalysis(impeller)
                design_point = performance.get_operating_point(self.Q_m3h)
                
                # Multiple objectives
                efficiency = design_point['efficiency']
                npsh_penalty = max(0, design_point['npsh_required_m'] - 3) * 0.1  # Prefer NPSH < 3m
                size_penalty = (impeller.dimensions['d2'] * 1000 - 100) * 0.001  # Prefer smaller impellers
                
                # Combined objective (weighted sum)
                objective = -efficiency + npsh_penalty + size_penalty
                
                return objective
                
            except:
                return 1000
        
        # Run multi-objective optimization (no hub diameter)
        x0 = [0.3, 0.0, 1.0, 0.6, 0.36, 0.0, 0.95, 0.6, 6.0]
        bounds = [(0.1, 0.8), (-0.2, 0.5), (0.5, 1.5), (0.3, 1.0),
                  (0.1, 0.8), (-0.2, 0.5), (0.5, 1.2), (0.3, 1.0), (4, 12)]
        
        result = minimize(multi_objective, x0, method='L-BFGS-B', bounds=bounds, options={'maxiter': 30})
        
        return result
    
    def sensitivity_analysis(self, base_params):
        """Analyze sensitivity of design parameters"""
        sensitivities = {}
        param_names = ['hub_dia_mm', 'hub_p1_z', 'hub_p1_r', 'hub_p2_z', 'hub_p2_r',
                      'shroud_p1_z', 'shroud_p1_r', 'shroud_p2_z', 'shroud_p2_r', 'n_blades']
        
        base_efficiency = -self.objective_function(base_params)
        
        for i, param_name in enumerate(param_names):
            # Test +/- 5% variation
            params_plus = base_params.copy()
            params_minus = base_params.copy()
            
            delta = abs(base_params[i]) * 0.05 if base_params[i] != 0 else 0.1
            params_plus[i] += delta
            params_minus[i] -= delta
            
            eff_plus = -self.objective_function(params_plus)
            eff_minus = -self.objective_function(params_minus)
            
            # Sensitivity = change in efficiency / change in parameter
            sensitivity = (eff_plus - eff_minus) / (2 * delta)
            sensitivities[param_name] = sensitivity
        
        return sensitivities
    
    def get_optimization_summary(self):
        """Get summary of optimization results"""
        if not self.best_design:
            return "No optimization run yet"
        
        param_names = ['Hub P1 Z', 'Hub P1 R', 'Hub P2 Z', 'Hub P2 R',
                      'Shroud P1 Z', 'Shroud P1 R', 'Shroud P2 Z', 'Shroud P2 R', 'Blades']
        
        summary = f"Optimization Results:\n"
        summary += f"Success: {self.best_design['success']}\n"
        summary += f"Best Efficiency: {self.best_design['efficiency']:.3f}\n"
        summary += f"Fixed Hub Diameter: {self.best_design.get('fixed_hub_dia', 'N/A'):.1f} mm\n"
        summary += f"Iterations: {len(self.optimization_history)}\n\n"
        summary += "Optimal Parameters:\n"
        
        for i, (name, value) in enumerate(zip(param_names, self.best_design['params'])):
            if i == len(param_names) - 1:  # Blades
                summary += f"{name}: {int(value)}\n"
            else:
                summary += f"{name}: {value:.3f}\n"
        
        return summary