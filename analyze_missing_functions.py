"""
Function Comparison Report: Archived vs Current GUI
===================================================
Identifies which functions exist in archived versions but are missing from gui_main_complete.py
"""

import json
from pathlib import Path
from datetime import datetime

# Functions found in archived files
ARCHIVED_FUNCTIONS = {
    # From gui_main.py
    "gui_main.py": [
        "__init__",  # MplCanvas
        "__init__",  # PumpDesignApp
        "run_calculation",
        "update_meridional_plot",
        "update_velocity_plot"
    ],
    
    # From gui_main_final.py
    "gui_main_final.py": [
        "__init__",
        "create_design_tab",
        "run_calculations",
        "plot_meridional_view",
        "create_performance_tab",
        "run_performance_analysis",
        "create_validation_tab",
        "run_validation",
        "create_cfd_manufacturing_tab",
        "run_export",
        "create_optimization_tab",
        "run_optimization"
    ],
    
    # From gui_main_core.py  
    "gui_main_core.py": [
        "__init__",
        "setup_blade_geometry_tab",
        "setup_performance_tab",
        "setup_validation_tab",
        "generate_blade_geometry",
        "update_blade_visualization",
        "update_blade_ratios",
        "export_blade_coordinates",
        "calculate_performance",
        "get_operating_point",
        "run_design_validation"
    ],
    
    # From gui_main_enhanced.py
    "gui_main_enhanced.py": [
        "__init__",  # MplCanvas
        "__init__",  # DataCursor
        "__init__",  # PyVistaViewer
        "__init__",  # PumpDesignApp
        "schedule_recalculation",
        "connect_inputs_to_recalculation",
        "on_unit_system_changed",
        "run_calculation",
        "generate_blade_geometry",
        "export_data",
        "update_meridional_plot",
        "update_velocity_plot",
        "update_blade_plot",
        "update_3d_plot",
        "on_press",  # Event handlers
        "on_release",
        "on_motion",
        "update_calculations",
        "export_calculations",
        "update_performance_analysis",
        "run_optimization",
        "run_multi_optimization",
        "apply_optimal_design",
        "plot_optimization_history",
        "export_coordinates_csv",
        "export_technical_drawing",
        "export_dxf",
        "export_step",
        "validate_design",
        "save_design",
        "load_design",
        "list_designs"
    ],
    
    # From gui_main_comprehensive.py
    "gui_main_comprehensive.py": [
        "__init__",  # MplCanvas
        "__init__",  # LargeCanvas
        "__init__",  # MainApplication
        "create_design_tab",
        "create_blade_geometry_tab",
        "run_calculations",
        "plot_meridional_view",
        "plot_velocity_triangles",
        "generate_blade_geometry",
        "update_blade_ratios",
        "show_3d_blade_view",
        "export_blade_coordinates",
        "create_performance_tab",
        "run_performance_analysis",
        "create_validation_tab",
        "run_validation",
        "create_cfd_manufacturing_tab",
        "run_export",
        "create_optimization_tab",
        "run_optimization"
    ],
    
    # From gui_main_comprehensive_fixed.py
    "gui_main_comprehensive_fixed.py": [
        "__init__",  # MainApplication
        "__init__",  # (duplicate entries)
        "create_design_tab",
        "create_blade_geometry_tab",
        "run_calculations",
        "plot_meridional_view",
        "plot_velocity_triangles",
        "generate_blade_geometry",
        "update_blade_ratios",
        "show_3d_blade_view",
        "export_blade_coordinates",
        "create_performance_tab",
        "run_performance_analysis",
        "create_validation_tab",
        "run_validation",
        "create_cfd_manufacturing_tab",
        "run_export",
        "create_optimization_tab",
        "run_optimization"
    ]
}

# Functions in gui_main_complete.py
CURRENT_FUNCTIONS = [
    # Canvas classes
    "on_hover",           # MplCanvas
    "on_click",           # MplCanvas
    "__init__",           # VtkViewer
    "plotter",            # VtkViewer
    "clear",              # VtkViewer
    "render",             # VtkViewer
    "add_text",           # VtkViewer
    "reset_camera",       # VtkViewer
    "add_bounding_box",   # VtkViewer
    "set_background",     # VtkViewer
    
    # Main app
    "__init__",           # PumpDesignApp
    "create_left_panel",
    "create_right_panel",
    
    # Tab creation
    "create_optimization_tab",
    "create_validation_tab",
    "create_library_tab",
    "create_export_tab",
    
    # Calculation
    "schedule_recalculation",
    "connect_inputs_to_recalculation",
    "on_unit_system_changed",
    "run_calculation",
    "generate_blade_geometry",
    "update_results_summary",
    
    # Meridional plotting
    "plot_meridional",
    "on_meridional_press",
    "on_meridional_release",
    "on_meridional_motion",
    
    # Preset loaders
    "set_preset_standard",
    "set_preset_high_flow",
    "set_preset_low_nps",
    "set_preset_optimized",
    
    # Velocity & blade
    "plot_velocity",
    "plot_blade_profile",
    "plot_meridional_section",
    
    # 3D
    "plot_3d",
    "set_3d_view",
    
    # Performance
    "add_performance_annotations",
    "on_canvas_click",
    "edit_performance_point",
    
    # Reports
    "update_calculation_report",
    
    # Optimization
    "run_optimization",
    "run_multi_optimization",
    "apply_optimal_design",
    
    # Validation
    "run_validation",
    
    # Library
    "save_design",
    "load_design",
    "list_designs",
    
    # Export
    "export_csv",
    "export_dxf",
    "export_step",
    "export_stl",
    "export_fluent",
    "export_openfoam",
    "export_pdf",
    "export_calculations_doc"
]

def compare_functions():
    """Compare archived vs current functions"""
    
    # Collect all unique archived functions
    all_archived = set()
    for file_funcs in ARCHIVED_FUNCTIONS.values():
        all_archived.update(file_funcs)
    
    # Identify missing
    missing = all_archived - set(CURRENT_FUNCTIONS)
    
    print("\n" + "="*80)
    print("FUNCTION COMPARISON: ARCHIVED vs CURRENT")
    print("="*80 + "\n")
    
    print(f"Current file functions: {len(CURRENT_FUNCTIONS)}")
    print(f"Archived files functions: {len(all_archived)}")
    print(f"Missing from current: {len(missing)}\n")
    
    if missing:
        print("MISSING FUNCTIONS IN CURRENT VERSION:")
        print("-" * 80 + "\n")
        
        # Group by function name
        missing_by_name = {}
        for file, funcs in ARCHIVED_FUNCTIONS.items():
            for func in funcs:
                if func in missing:
                    if func not in missing_by_name:
                        missing_by_name[func] = []
                    missing_by_name[func].append(file)
        
        for func in sorted(missing_by_name.keys()):
            files = missing_by_name[func]
            print(f"❌ {func:40} (from: {', '.join(set(files))})")
        
    else:
        print("✓ All archived functions are present in current version!")
    
    print("\n" + "="*80)
    print("NEW FUNCTIONS ADDED TO CURRENT VERSION")
    print("="*80 + "\n")
    
    new = set(CURRENT_FUNCTIONS) - all_archived
    if new:
        print(f"Found {len(new)} new functions added in current version:\n")
        for func in sorted(new):
            print(f"✓ {func}")
    else:
        print("No new functions added (only reorganized existing ones)")
    
    print("\n" + "="*80)
    print("SUMMARY & ANALYSIS")
    print("="*80 + "\n")
    
    if missing:
        print("KEY FINDINGS:")
        print("-" * 80)
        
        # Categorize missing functions
        update_funcs = [f for f in missing if 'update' in f.lower()]
        setup_funcs = [f for f in missing if 'setup' in f.lower()]
        plot_funcs = [f for f in missing if 'plot' in f.lower()]
        
        if update_funcs:
            print(f"  • Update functions ({len(update_funcs)}): {', '.join(update_funcs)}")
        if setup_funcs:
            print(f"  • Setup functions ({len(setup_funcs)}): {', '.join(setup_funcs)}")
        if plot_funcs:
            print(f"  • Plot functions ({len(plot_funcs)}): {', '.join(plot_funcs)}")
        
        print("\n" + "-" * 80)
        print("ASSESSMENT:")
        print("-" * 80)
        
        # Analyze impact
        critical_missing = ['setup_blade_geometry_tab', 'show_3d_blade_view', 'get_operating_point']
        critical_found = [f for f in critical_missing if f in missing]
        
        if critical_found:
            print(f"\n⚠️  CRITICAL FUNCTIONS MISSING: {len(critical_found)}")
            for func in critical_found:
                print(f"    • {func} - Check if functionality is duplicated/renamed")
        else:
            print("\n✓ No critical functions appear to be missing")
        
        print("\nPossible reasons for missing functions:")
        print("  1. Functionality merged into other methods")
        print("  2. Functionality no longer needed")
        print("  3. Renamed with different name")
        print("  4. Moved to core modules")
        
    else:
        print("✓ Current version has all functions from archived versions")
        print("✓ Current version is more complete/improved")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    compare_functions()
