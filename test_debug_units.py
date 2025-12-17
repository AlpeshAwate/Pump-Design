import sys
import os
import math
import numpy as np

# Mock QT classes to allow imports if needed, though we will likely just import core modules
# But gui_main_complete imports from PyQt, so importing it directly might fail if no display.
# So I will replicate logic using core modules directly.

from utils.unit_conversions import unit_converter
from core.pump import CentrifugalPump, Impeller
from core.blade_design import BladeDesign

def debug_calculation():
    print("--- DEBUGGING UNIT SCALING ---")
    
    # 1. Inputs (Defaults from GUI)
    Q_in = 100.0
    H_in = 50.0
    n_in = 2900.0
    stages = 1
    dh_in = 0.0
    
    print(f"Inputs: Q={Q_in} m3/h, H={H_in} m, n={n_in} rpm, dh={dh_in} mm")
    
    # 2. Conversion to SI (mimicking gui_main_complete.py)
    unit_converter.set_unit_system("Metric")
    
    Q_si = unit_converter.convert_flow_in_to_si(Q_in) # Metric: 100 * (1/3600) = 0.0277...
    H_si = unit_converter.convert_static_head_in_to_si(H_in) # Metric: 50
    dh_si = unit_converter.convert_hub_dia_in_to_si(dh_in) # Metric: 0 * 0.001 = 0
    
    print(f"SI Converted: Q_si={Q_si:.5f} m3/s, H_si={H_si:.5f} m, dh_si={dh_si:.5f} m")
    
    # 3. Pump Initialization
    Q_m3h = Q_si * 3600 
    print(f"Q_m3h passed to Pump: {Q_m3h}")
    
    pump = CentrifugalPump(Q_m3h, H_si, n_in, stages, hub_dia_mm=dh_si*1000)
    print(f"Pump initialized. pump.Q_m3s={pump.Q_m3s:.5f}, pump.hub_dia_m={pump.hub_dia_m:.5f}")
    
    # 4. Impeller Calculation
    impeller = Impeller(pump)
    impeller.calculate_main_dimensions()
    impeller.calculate_blade_angles() # Missing call
    
    d2 = impeller.dimensions['d2']
    print(f"Calculated d2: {d2:.5f} (Is this meters or mm?)")
    
    if d2 > 10:
        print("!! WARNING: d2 > 10. Likely in mm or huge.")
    else:
        print("OK: d2 seems to be in meters.")
        
    # 5. Meridional Contour
    # GUI logic:
    # ratio = float(z_ratio) if z_ratio else 0.4 (default)
    impeller.generate_meridional_contour_independent(axial_length_ratio=0.4)
    
    hub_curve = impeller.hub_curve
    print(f"Hub Curve P_hub[0] (inlet): {impeller.P_hub[0]}")
    print(f"Hub Curve P_hub[-1] (outlet): {impeller.P_hub[-1]}")
    print(f"Hub Curve last point: {hub_curve[-1]}")
    
    # 6. Blade Design
    blade_design = BladeDesign(impeller)
    blade_design.calculate_blade_angles_distribution()
    blade_design.generate_blade_camber_line()
    
    camber_r = blade_design.blade_data['camber_r']
    print(f"Camber Line Max R: {np.max(camber_r):.5f}")
    
    # 7. Plotting Logic Simulation
    # gui_main_complete.py: r = self.blade_design.blade_data['camber_r'] * 1000
    
    r_plot = camber_r * 1000
    print(f"Plot Max R (mm): {np.max(r_plot):.5f}")
    
    if np.max(r_plot) > 10000:
        print("!! CRITICAL: Plot R is > 10000. This matches user issue!")
    else:
        print(f"Plot R is ~{np.max(r_plot):.1f}. This is correct (mm).")

if __name__ == "__main__":
    debug_calculation()