import numpy as np
import matplotlib.pyplot as plt
from core.blade_design import BladeDesign

# Mock Impeller class to hold the necessary data for the test
class MockImpeller:
    def __init__(self):
        self.d1 = 0.1
        self.d2 = 0.2
        self.u1 = 10
        self.u2 = 20
        self.cm1 = 5
        self.cm2 = 4
        self.pump = {'g': 9.81, 'H': 20}
        self.velocity_triangle = {
            'beta1': 30,
            'beta2': 60,
            'Z': 7,
            'cu2': 15
        }
        
        # Define more realistic, curved hub and shroud profiles with 4 points
        self.hub_curve = np.array([
            [0.0, 0.04],   # [z, r]
            [0.01, 0.045],
            [0.04, 0.048],
            [0.05, 0.05]
        ])
        self.shroud_curve = np.array([
            [0.0, 0.1],
            [0.02, 0.105],
            [0.03, 0.105],
            [0.05, 0.1]
        ])

def plot_blade_views(blade_design, filename="blade_views.png"):
    """
    Creates two plots: a meridional view and a top-down view of the blade.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
    
    # 1. Meridional View
    ax1.set_title('Meridional View')
    ax1.plot(blade_design.impeller.hub_curve[:, 0], blade_design.impeller.hub_curve[:, 1], 'k-', label='Hub')
    ax1.plot(blade_design.impeller.shroud_curve[:, 0], blade_design.impeller.shroud_curve[:, 1], 'k-', label='Shroud')
    if 'camber_z' in blade_design.blade_data:
        ax1.plot(blade_design.blade_data['camber_z'], blade_design.blade_data['camber_r'], 'r--', label='Camber Line')
    ax1.set_xlabel('Z (m)')
    ax1.set_ylabel('R (m)')
    ax1.legend()
    ax1.grid(True)
    ax1.axis('equal')

    # 2. Top-down View (single blade)
    ax2.set_title('Top-Down View of a Single Blade')
    if 'camber_x' in blade_design.blade_data:
        # Plot pressure and suction surfaces if they exist
        if 'pressure_surface_theta' in blade_design.blade_data:
            r = blade_design.blade_data['camber_r']
            theta_p = blade_design.blade_data['pressure_surface_theta']
            theta_s = blade_design.blade_data['suction_surface_theta']
            ax2.plot(r * np.cos(theta_p), r * np.sin(theta_p), 'b-', label='Pressure Side')
            ax2.plot(r * np.cos(theta_s), r * np.sin(theta_s), 'g-', label='Suction Side')
        else: # Fallback to camber line
            ax2.plot(blade_design.blade_data['camber_x'], blade_design.blade_data['camber_y'], 'r--', label='Camber Line')
            
    ax2.set_xlabel('X (m)')
    ax2.set_ylabel('Y (m)')
    ax2.legend()
    ax2.grid(True)
    ax2.axis('equal')
    
    plt.tight_layout()
    plt.savefig(filename)
    print(f"Blade visualization saved to {filename}")

def main():
    """
    Main function to test the BladeDesign module.
    """
    print("Starting BladeDesign module test...")
    
    # 1. Create a mock impeller
    mock_impeller = MockImpeller()
    
    # 2. Instantiate BladeDesign
    try:
        blade = BladeDesign(impeller=mock_impeller)
        print("BladeDesign instantiated successfully.")
    except (ValueError, AttributeError) as e:
        print(f"Error during instantiation: {e}")
        return

    # 3. Test new features
    print("\n--- Testing Feature: Advanced Angle Distribution ---")
    blade.calculate_blade_angles_distribution(
        beta1_hub_deg=25, beta1_shroud_deg=35,
        beta2_hub_deg=55, beta2_shroud_deg=65
    )
    print("Calculated with beta angles: Hub (25->55 deg), Shroud (35->65 deg)")
    print(f"Resulting Beta1 Dist: {blade.blade_data['beta1_distribution']}")
    print(f"Resulting Beta2 Dist: {blade.blade_data['beta2_distribution']}")

    print("\n--- Testing Feature: Parabolic Thickness Profile ---")
    blade.calculate_blade_thickness(
        profile='parabolic',
        t_inlet_mm=5.0,
        t_outlet_mm=3.0,
        t_max_mm=6.0,
        t_max_pos=0.4
    )
    print("Calculated parabolic thickness profile.")

    print("\n--- Generating Blade Surface with Rounded Edges ---")
    # This call implicitly tests the smooth camber line generation
    blade.generate_blade_surface(le_shape='rounded', te_shape='rounded')
    print("Generated blade surface with rounded leading and trailing edges.")
    
    # 4. Test exporting
    print("\n--- Testing Export Functionality ---")
    try:
        filename_surf = 'test_blade_surface.csv'
        blade.export_blade_coordinates(filename_surf, export_format='full_surface')
        print(f"Successfully exported full blade surface to {filename_surf}")
    except ValueError as e:
        print(f"Error during export: {e}")

    # 5. Test validation (example of invalid input)
    print("\n--- Testing Validation ---")
    try:
        blade.calculate_blade_thickness(t_inlet_mm=-1)
    except ValueError as e:
        print(f"Successfully caught invalid input: {e}")

    # 6. Generate visualizations
    print("\n--- Generating Plots ---")
    plot_blade_views(blade, "improved_blade_views.png")
    
    print("\nTest script finished.")
    print("Please inspect the generated CSV file and PNG image to verify the results.")

if __name__ == '__main__':
    # Advise user to install dependencies
    try:
        import matplotlib
    except ImportError:
        print("This test script requires matplotlib.")
        print("Please install it using: pip install matplotlib")
    else:
        main()
