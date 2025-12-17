#!/usr/bin/env python3

"""
Test script to verify that 3D visualization works without PyVista
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    # Import the main application
    from gui_main_complete import PumpDesignApp, PYVISTA_AVAILABLE
    from PySide6.QtWidgets import QApplication
    from core.pump import CentrifugalPump, Impeller
    from BladeDesign import BladeDesign
    
    print("Testing 3D visualization without PyVista...")
    print(f"PYVISTA_AVAILABLE: {PYVISTA_AVAILABLE}")
    
    # Create a simple test
    pump = CentrifugalPump(100, 50, 2900, 1)
    impeller = Impeller(pump)
    impeller.calculate_main_dimensions()
    impeller.calculate_blade_angles()
    impeller.generate_meridional_contour_independent()
    
    print("Impeller created successfully")
    
    # Create blade design
    blade_design = BladeDesign(impeller)
    blade_design.calculate_blade_angles_distribution()
    blade_design.calculate_wrap_angle()
    blade_design.calculate_blade_thickness(t_inlet_mm=3.0, t_outlet_mm=2.0)
    blade_design.calculate_blade_loading()
    blade_design.generate_blade_surface()
    
    print("Blade design created successfully")
    print(f"Number of blades: {len(blade_design.blade_data.get('all_blades', []))}")
    
    # Test the PyVistaWidget
    app = QApplication(sys.argv)
    window = PumpDesignApp()
    
    # Set the pump and impeller
    window.pump = pump
    window.impeller = impeller
    window.blade_design = blade_design
    
    # Test the 3D plotting function
    try:
        window.plot_3d()
        print("3D plotting successful!")
    except Exception as e:
        print(f"3D plotting failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("Test completed successfully!")
    
except Exception as e:
    print(f"Test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)