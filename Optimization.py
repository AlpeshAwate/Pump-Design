import numpy as np

try:
    from scipy.optimize import minimize
except Exception as e:  # pragma: no cover
    minimize = None

from core.pump import CentrifugalPump, Impeller
from PerformanceAnalysis import PerformanceAnalysis
from logger import logger


class PumpOptimizer:
    """Optimization engine for centrifugal pump design."""

    def __init__(self, Q_m3h, H_m, n_rpm, stages=1):
        self.Q_m3h = Q_m3h
        self.H_m = H_m
        self.n_rpm = n_rpm
        self.stages = stages
        self.best_design = None
        self.optimization_history = []
        self.fixed_hub_dia = 20.0

    def objective_function(self, params):
        """Objective function to maximize efficiency."""

        try:
            (
                hub_p1_z,
                hub_p1_r,
                hub_p2_z,
                hub_p2_r,
                shroud_p1_z,
                shroud_p1_r,
                shroud_p2_z,
                shroud_p2_r,
                n_blades,
            ) = params

            pump = CentrifugalPump(self.Q_m3h, self.H_m, self.n_rpm, stages=self.stages, hub_dia_mm=self.fixed_hub_dia)
            impeller = Impeller(pump)
            impeller.calculate_main_dimensions()
            impeller.calculate_blade_angles()
            impeller.velocity_triangle['Z'] = int(n_blades)

            impeller.generate_meridional_contour_independent(
                hub_p1=(hub_p1_z, hub_p1_r),
                hub_p2=(hub_p2_z, hub_p2_r),
                shroud_p1=(shroud_p1_z, shroud_p1_r),
                shroud_p2=(shroud_p2_z, shroud_p2_r),
            )

            performance = PerformanceAnalysis(impeller)
            performance.calculate_hq_curve()
            performance.calculate_efficiency_curve()
            performance.calculate_power_curve()
            performance.calculate_npsh_required()

            design_point = performance.get_operating_point(self.Q_m3h)
            efficiency = design_point['efficiency']

            penalties = 0

            d1 = impeller.dimensions['d1'] * 1000
            d2 = impeller.dimensions['d2'] * 1000
            if d2 <= d1 * 1.1:
                penalties += 1000

            beta1 = impeller.velocity_triangle['beta1']
            beta2 = impeller.velocity_triangle['beta2']
            if beta1 < 10 or beta1 > 60:
                penalties += 100
            if beta2 < 15 or beta2 > 45:
                penalties += 100

            npsh_required = design_point['npsh_required_m']
            if npsh_required > 10:
                penalties += 50

            objective = -efficiency + penalties

            self.optimization_history.append(
                {
                    'params': params.copy(),
                    'efficiency': efficiency,
                    'objective': objective,
                    'penalties': penalties,
                }
            )

            return objective

        except Exception as e:
            logger.error(f'Error in objective function: {e}')
            return 1000

    def optimize_design(self, method='efficiency', fixed_hub_dia=None):
        """Run optimization to find best design."""

        if minimize is None:
            raise ImportError('SciPy is required for optimization. Install with: pip install scipy')

        self.fixed_hub_dia = fixed_hub_dia if fixed_hub_dia is not None else 20.0

        x0 = [0.3, 0.0, 1.0, 0.6, 0.36, 0.0, 0.95, 0.6, 6.0]
        bounds = [
            (0.1, 0.8),
            (-0.2, 0.5),
            (0.5, 1.5),
            (0.3, 1.0),
            (0.1, 0.8),
            (-0.2, 0.5),
            (0.5, 1.2),
            (0.3, 1.0),
            (4, 12),
        ]

        result = minimize(
            self.objective_function,
            x0,
            method='L-BFGS-B',
            bounds=bounds,
            options={'maxiter': 50, 'disp': False},
        )

        if result.success:
            self.best_design = {
                'params': result.x,
                'fixed_hub_dia': self.fixed_hub_dia,
                'efficiency': -result.fun if result.fun < 0 else 0,
                'success': True,
                'message': 'Optimization completed successfully',
            }
        else:
            self.best_design = {
                'params': x0,
                'fixed_hub_dia': self.fixed_hub_dia,
                'efficiency': 0,
                'success': False,
                'message': f'Optimization failed: {result.message}',
            }

        return self.best_design

    def multi_objective_optimize(self, fixed_hub_dia=None):
        """Multi-objective optimization (efficiency + NPSH + size)."""

        if minimize is None:
            raise ImportError('SciPy is required for optimization. Install with: pip install scipy')

        self.fixed_hub_dia = fixed_hub_dia if fixed_hub_dia is not None else 20.0

        def multi_objective(params):
            try:
                (
                    hub_p1_z,
                    hub_p1_r,
                    hub_p2_z,
                    hub_p2_r,
                    shroud_p1_z,
                    shroud_p1_r,
                    shroud_p2_z,
                    shroud_p2_r,
                    n_blades,
                ) = params

                pump = CentrifugalPump(self.Q_m3h, self.H_m, self.n_rpm, stages=self.stages, hub_dia_mm=self.fixed_hub_dia)
                impeller = Impeller(pump)
                impeller.calculate_main_dimensions()
                impeller.calculate_blade_angles()
                impeller.velocity_triangle['Z'] = int(n_blades)

                impeller.generate_meridional_contour_independent(
                    hub_p1=(hub_p1_z, hub_p1_r),
                    hub_p2=(hub_p2_z, hub_p2_r),
                    shroud_p1=(shroud_p1_z, shroud_p1_r),
                    shroud_p2=(shroud_p2_z, shroud_p2_r),
                )

                performance = PerformanceAnalysis(impeller)
                design_point = performance.get_operating_point(self.Q_m3h)

                efficiency = design_point['efficiency']
                npsh_penalty = max(0, design_point['npsh_required_m'] - 3) * 0.1
                size_penalty = (impeller.dimensions['d2'] * 1000 - 100) * 0.001
                return -efficiency + npsh_penalty + size_penalty
            except Exception:
                return 1000

        x0 = [0.3, 0.0, 1.0, 0.6, 0.36, 0.0, 0.95, 0.6, 6.0]
        bounds = [
            (0.1, 0.8),
            (-0.2, 0.5),
            (0.5, 1.5),
            (0.3, 1.0),
            (0.1, 0.8),
            (-0.2, 0.5),
            (0.5, 1.2),
            (0.3, 1.0),
            (4, 12),
        ]

        return minimize(multi_objective, x0, method='L-BFGS-B', bounds=bounds, options={'maxiter': 30})

    def sensitivity_analysis(self, base_params):
        """Analyze sensitivity of design parameters."""

        sensitivities = {}
        param_names = [
            'hub_dia_mm',
            'hub_p1_z',
            'hub_p1_r',
            'hub_p2_z',
            'hub_p2_r',
            'shroud_p1_z',
            'shroud_p1_r',
            'shroud_p2_z',
            'shroud_p2_r',
            'n_blades',
        ]

        base_efficiency = -self.objective_function(base_params)

        for i, param_name in enumerate(param_names):
            params_plus = base_params.copy()
            params_minus = base_params.copy()
            delta = abs(base_params[i]) * 0.05 if base_params[i] != 0 else 0.1
            params_plus[i] += delta
            params_minus[i] -= delta
            eff_plus = -self.objective_function(params_plus)
            eff_minus = -self.objective_function(params_minus)
            sensitivities[param_name] = (eff_plus - eff_minus) / (2 * delta)

        return sensitivities

    def get_optimization_summary(self):
        """Get summary of optimization results."""

        if not self.best_design:
            return 'No optimization run yet'

        param_names = [
            'Hub P1 Z',
            'Hub P1 R',
            'Hub P2 Z',
            'Hub P2 R',
            'Shroud P1 Z',
            'Shroud P1 R',
            'Shroud P2 Z',
            'Shroud P2 R',
            'Blades',
        ]

        summary = 'Optimization Results:\n'
        summary += f"Success: {self.best_design['success']}\n"
        summary += f"Best Efficiency: {self.best_design['efficiency']:.3f}\n"
        summary += f"Fixed Hub Diameter: {self.best_design.get('fixed_hub_dia', 'N/A'):.1f} mm\n"
        summary += f"Iterations: {len(self.optimization_history)}\n\n"
        summary += 'Optimal Parameters:\n'

        for i, (name, value) in enumerate(zip(param_names, self.best_design['params'])):
            if i == len(param_names) - 1:
                summary += f"{name}: {int(value)}\n"
            else:
                summary += f"{name}: {value:.3f}\n"

        return summary


__all__ = ['PumpOptimizer']
