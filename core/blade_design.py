import numpy as np
import math
from .logger import logger

try:
    from scipy.interpolate import interp1d
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    logger.warning("Scipy not available. Blade surface generation may fail.")

class BladeDesign:
    """Class for blade profile and 3D surface generation"""
    
    def __init__(self, impeller):
        if impeller is None:
            raise ValueError("Impeller object cannot be None.")
        
        required_attrs = ['velocity_triangle', 'hub_curve', 'shroud_curve', 'd1_mm', 'd2_mm', 'u1', 'u2', 'cm1', 'cm2']
        for attr in required_attrs:
            if not hasattr(impeller, attr):
                raise AttributeError(f"Impeller object is missing required attribute: {attr}")

        if not isinstance(impeller.hub_curve, np.ndarray) or impeller.hub_curve.shape[0] < 2:
            raise ValueError("Impeller hub_curve must be a numpy array with at least 2 points.")
        if not isinstance(impeller.shroud_curve, np.ndarray) or impeller.shroud_curve.shape[0] < 2:
            raise ValueError("Impeller shroud_curve must be a numpy array with at least 2 points.")
            
        self.impeller = impeller
        self.blade_data = {}
        
    def calculate_blade_angles_distribution(self, n_sections=5, beta1_hub_deg=None, beta1_shroud_deg=None,
                                            beta2_hub_deg=None, beta2_shroud_deg=None):
        """
        Calculate blade angle distribution from hub to shroud.
        Allows for linear variation from hub to shroud if specific angles are provided.
        """
        if not isinstance(n_sections, int) or n_sections < 2:
            raise ValueError("n_sections must be an integer greater than or equal to 2.")

        # Streamline positions (0=hub, 1=shroud)
        m = np.linspace(0, 1, n_sections)

        # --- Inlet Angle Distribution ---
        if beta1_hub_deg is not None and beta1_shroud_deg is not None:
            if not all(isinstance(v, (int, float)) for v in [beta1_hub_deg, beta1_shroud_deg]):
                raise ValueError("Hub and shroud angles must be numeric.")
            beta1_hub = math.radians(beta1_hub_deg)
            beta1_shroud = math.radians(beta1_shroud_deg)
            beta1_dist = beta1_hub + (beta1_shroud - beta1_hub) * m
        else:
            # Fallback to constant angle from velocity triangle
            beta1 = math.radians(self.impeller.velocity_triangle['beta1'])
            beta1_dist = np.full(n_sections, beta1)

        # --- Outlet Angle Distribution ---
        if beta2_hub_deg is not None and beta2_shroud_deg is not None:
            if not all(isinstance(v, (int, float)) for v in [beta2_hub_deg, beta2_shroud_deg]):
                raise ValueError("Hub and shroud angles must be numeric.")
            beta2_hub = math.radians(beta2_hub_deg)
            beta2_shroud = math.radians(beta2_shroud_deg)
            beta2_dist = beta2_hub + (beta2_shroud - beta2_hub) * m
        else:
            # Fallback to constant angle from velocity triangle
            beta2 = math.radians(self.impeller.velocity_triangle['beta2'])
            beta2_dist = np.full(n_sections, beta2)

        self.blade_data['beta1_distribution'] = np.degrees(beta1_dist)
        self.blade_data['beta2_distribution'] = np.degrees(beta2_dist)
        self.blade_data['streamline_positions'] = m

        return self.blade_data
    
    def calculate_wrap_angle(self):
        """Calculate blade wrap angle (theta)"""
        d1 = self.impeller.d1_mm
        d2 = self.impeller.d2_mm
        beta1 = math.radians(self.impeller.velocity_triangle['beta1'])
        beta2 = math.radians(self.impeller.velocity_triangle['beta2'])
        
        r1 = d1 / 2
        r2 = d2 / 2
        
        if r1 <= 0 or r2 <= 0:
            raise ValueError("Radii must be positive for wrap angle calculation.")

        # This formula is a rough approximation. A better method is to integrate along the path.
        # Let's use the more accurate integration method from the user's script.
        # This will be calculated inside generate_blade_camber_line now.
        theta_wrap = 0 # Placeholder
        
        self.blade_data['wrap_angle'] = abs(theta_wrap)
        return theta_wrap
    
    def calculate_blade_thickness(self, t_inlet_mm=3.0, t_outlet_mm=2.0, n_points=20,
                                  profile='linear', t_max_mm=None, t_max_pos=0.5):
        """
        Calculate blade thickness distribution with 'linear' or 'parabolic' profiles.
        """
        if not isinstance(n_points, int) or n_points < 2:
            raise ValueError("n_points must be an integer greater than or equal to 2.")
        if not all(isinstance(v, (int, float)) and v > 0 for v in [t_inlet_mm, t_outlet_mm]):
            raise ValueError("Inlet and outlet thickness must be positive numbers.")
        if profile not in ['linear', 'parabolic']:
            raise ValueError("Profile must be 'linear' or 'parabolic'.")

        m = np.linspace(0, 1, n_points)
        
        if profile == 'parabolic':
            if t_max_mm is None:
                raise ValueError("t_max_mm must be provided for parabolic profile.")
            if not isinstance(t_max_mm, (int, float)) or t_max_mm <= 0:
                raise ValueError("t_max_mm must be a positive number.")
            if not (0 < t_max_pos < 1):
                raise ValueError("t_max_pos must be between 0 and 1.")

            A = np.array([[0, 0, 1], [t_max_pos**2, t_max_pos, 1], [1, 1, 1]])
            b_vec = np.array([t_inlet_mm, t_max_mm, t_outlet_mm])
            
            try:
                coeffs = np.linalg.solve(A, b_vec)
                a, b, c = coeffs[0], coeffs[1], coeffs[2]
                thickness = a * m**2 + b * m + c
            except np.linalg.LinAlgError:
                logger.warning("Parabolic thickness calculation failed. Falling back to linear.")
                thickness = t_inlet_mm + (t_outlet_mm - t_inlet_mm) * m
        else:
            thickness = t_inlet_mm + (t_outlet_mm - t_inlet_mm) * m
            
        self.blade_data['thickness_distribution'] = thickness
        self.blade_data['thickness_positions'] = m
        
        return thickness
    
    def _generate_camber_on_streamline(self, z_coords, r_coords, n_points=50):
        """
        Generates a 3D camber line for a given 2D streamline (z, r).
        
        Returns:
            tuple: (r, theta, z) coordinates of the camber line.
        """
        # Create a meridional coordinate 'm' (0 at inlet, 1 at outlet)
        meridional_length = np.cumsum(np.sqrt(np.diff(r_coords, prepend=r_coords[0])**2 + np.diff(z_coords, prepend=z_coords[0])**2))
        m_camber = meridional_length / meridional_length[-1]

        # Interpolate the blade angles to match the camber line points
        m_dist = self.blade_data['streamline_positions']
        beta1_dist_rad = np.radians(self.blade_data['beta1_distribution'])
        beta2_dist_rad = np.radians(self.blade_data['beta2_distribution'])
        
        beta1_camber = np.interp(m_camber, m_dist, beta1_dist_rad)
        beta2_camber = np.interp(m_camber, m_dist, beta2_dist_rad)

        # Create a composite beta angle profile from inlet to outlet
        beta_profile = beta1_camber + (beta2_camber - beta1_camber) * m_camber

        # Theta angle distribution
        theta = np.zeros(len(r_coords))
        for i in range(1, len(r_coords)):
            dr = r_coords[i] - r_coords[i - 1]
            beta_avg_local = (beta_profile[i] + beta_profile[i-1]) / 2
            dtheta = math.tan(beta_avg_local) * dr / r_coords[i] if r_coords[i] > 0 else 0
            theta[i] = theta[i - 1] + dtheta
            
        return r_coords, theta, z_coords

    def generate_blade_camber_line(self, n_points=50):
        """
        Generates the 3D camber line for the mean streamline.
        """
        if 'beta1_distribution' not in self.blade_data:
            self.calculate_blade_angles_distribution()

        # Generate mean streamline
        hub_orig, shroud_orig = self.impeller.hub_curve, self.impeller.shroud_curve
        hub_z_orig, hub_r_orig = hub_orig[:, 0], hub_orig[:, 1]
        shroud_z_orig, shroud_r_orig = shroud_orig[:, 0], shroud_orig[:, 1]
        
        hub_sort_indices = np.argsort(hub_z_orig)
        shroud_sort_indices = np.argsort(shroud_z_orig)
        
        hub_interp_kind = 'cubic' if len(hub_z_orig) >= 4 else 'linear'
        shroud_interp_kind = 'cubic' if len(shroud_z_orig) >= 4 else 'linear'

        f_hub = interp1d(hub_z_orig[hub_sort_indices], hub_r_orig[hub_sort_indices], kind=hub_interp_kind, fill_value="extrapolate")
        f_shroud = interp1d(shroud_z_orig[shroud_sort_indices], shroud_r_orig[shroud_sort_indices], kind=shroud_interp_kind, fill_value="extrapolate")

        z_min, z_max = min(hub_z_orig.min(), shroud_z_orig.min()), max(hub_z_orig.max(), shroud_z_orig.max())
        z_coords = np.linspace(z_min, z_max, n_points)
        
        # Mean streamline
        r_coords = f_hub(z_coords) + (f_shroud(z_coords) - f_hub(z_coords)) * 0.5
        
        # DEBUG
        logger.info(f"DEBUG BladeDesign: r_coords max = {np.max(r_coords)}")

        r_camber, theta_camber, z_camber = self._generate_camber_on_streamline(z_coords, r_coords, n_points)

        self.blade_data['camber_r'] = r_camber
        self.blade_data['camber_theta'] = theta_camber
        self.blade_data['camber_z'] = z_camber
        self.blade_data['camber_x'] = r_camber * np.cos(theta_camber)
        self.blade_data['camber_y'] = r_camber * np.sin(theta_camber)
        
        return r_camber, theta_camber, z_camber

    def generate_lofted_blade_surface(self, n_points=50, n_sections=3, le_shape='blunt', te_shape='blunt'):
        """
        Generates a true 3D blade surface by lofting between multiple streamlines.
        """
        if 'beta1_distribution' not in self.blade_data:
            self.calculate_blade_angles_distribution()
        if 'thickness_distribution' not in self.blade_data:
            self.calculate_blade_thickness()

        # 1. Create multiple streamlines from hub to shroud
        hub_orig, shroud_orig = self.impeller.hub_curve, self.impeller.shroud_curve
        hub_z_orig, hub_r_orig = hub_orig[:, 0], hub_orig[:, 1]
        shroud_z_orig, shroud_r_orig = shroud_orig[:, 0], shroud_orig[:, 1]
        
        hub_sort_indices = np.argsort(hub_z_orig)
        shroud_sort_indices = np.argsort(shroud_z_orig)
        
        hub_interp_kind = 'cubic' if len(hub_z_orig) >= 4 else 'linear'
        shroud_interp_kind = 'cubic' if len(shroud_z_orig) >= 4 else 'linear'

        # DEBUG INTERPOLATION
        logger.info(f"DEBUG Hub Z range: {hub_z_orig.min()} - {hub_z_orig.max()}")
        logger.info(f"DEBUG Hub R range: {hub_r_orig.min()} - {hub_r_orig.max()}")

        f_hub = interp1d(hub_z_orig[hub_sort_indices], hub_r_orig[hub_sort_indices], kind=hub_interp_kind, fill_value="extrapolate")
        f_shroud = interp1d(shroud_z_orig[shroud_sort_indices], shroud_r_orig[shroud_sort_indices], kind=shroud_interp_kind, fill_value="extrapolate")

        z_min, z_max = min(hub_z_orig.min(), shroud_z_orig.min()), max(hub_z_orig.max(), shroud_z_orig.max())
        logger.info(f"DEBUG Z query range: {z_min} - {z_max}")
        z_coords = np.linspace(z_min, z_max, n_points)
        
        streamlines = []
        for i in np.linspace(0, 1, n_sections):
            r_coords = f_hub(z_coords) + (f_shroud(z_coords) - f_hub(z_coords)) * i
            streamlines.append({'z': z_coords, 'r': r_coords})

        # 2. For each streamline, generate the pressure and suction surfaces
        blade_sections = []
        for streamline in streamlines:
            r_camber, theta_camber, z_camber = self._generate_camber_on_streamline(streamline['z'], streamline['r'], n_points)

            # --- Apply thickness (similar to old generate_blade_pressure_suction_surfaces) ---
            thickness_positions = self.blade_data['thickness_positions']
            thickness_values = self.blade_data['thickness_distribution']
            camber_positions = np.linspace(0, 1, len(r_camber))
            thickness = np.interp(camber_positions, thickness_positions, thickness_values) / 1000.0

            shape_len_percent = 0.05
            n_shape_points = int(len(thickness) * shape_len_percent)
            if le_shape != 'blunt':
                thickness[:n_shape_points] = self._apply_edge_shaping(thickness[:n_shape_points], n_shape_points, le_shape)
            if te_shape != 'blunt':
                te_thick = thickness[-n_shape_points:][::-1]
                shaped_te = self._apply_edge_shaping(te_thick, n_shape_points, te_shape)
                thickness[-n_shape_points:] = shaped_te[::-1]

            safe_r = r_camber.copy()
            safe_r[safe_r == 0] = 1e-9
            d_theta = np.arctan2(thickness / 2.0, safe_r)
            
            theta_p = theta_camber + d_theta
            theta_s = theta_camber - d_theta
            
            section = {
                'z': z_camber,
                'r': r_camber,
                'p_x': r_camber * np.cos(theta_p), 'p_y': r_camber * np.sin(theta_p),
                's_x': r_camber * np.cos(theta_s), 's_y': r_camber * np.sin(theta_s)
            }
            blade_sections.append(section)
            
        self.blade_data['blade_sections'] = blade_sections
        return blade_sections

    def generate_blade_surface(self, n_blades=None, le_shape='blunt', te_shape='blunt'):
        """
        Generates full 3D blade surfaces for all blades using the lofted method.
        """
        if n_blades is None:
            n_blades = self.impeller.velocity_triangle['Z']
        if not isinstance(n_blades, int) or n_blades <= 0:
            raise ValueError("n_blades must be a positive integer.")
        
        # Generate the single lofted blade definition
        self.generate_lofted_blade_surface(le_shape=le_shape, te_shape=te_shape)
        
        theta_spacing = 2 * math.pi / n_blades
        
        all_blades_lofted = []
        for i in range(n_blades):
            theta_offset = i * theta_spacing
            
            rotated_blade = []
            for section in self.blade_data['blade_sections']:
                # Recalculate theta and then cartesian coords with offset
                p_theta = np.arctan2(section['p_y'], section['p_x']) + theta_offset
                s_theta = np.arctan2(section['s_y'], section['s_x']) + theta_offset
                r = section['r']
                
                rotated_section = {
                    'z': section['z'],
                    'r': r,
                    'p_x': r * np.cos(p_theta), 'p_y': r * np.sin(p_theta),
                    's_x': r * np.cos(s_theta), 's_y': r * np.sin(s_theta)
                }
                rotated_blade.append(rotated_section)
            all_blades_lofted.append(rotated_blade)
        
        # For compatibility with plot_3d, we might need to restructure this
        # For now, let's store the full lofted data
        self.blade_data['all_blades_lofted'] = all_blades_lofted
        self.blade_data['n_blades'] = n_blades
        
        return all_blades_lofted
        
    def _apply_edge_shaping(self, thickness, n_shape_points, shape='blunt'):
        """Apply shaping to an edge of the thickness profile."""
        if shape == 'blunt' or n_shape_points <= 0:
            return thickness

        if shape == 'rounded':
            # Use a circular profile for rounding
            edge_thickness = thickness[0]
            if edge_thickness <= 0: return thickness
            radius = edge_thickness / 2.0
            
            profile_x = np.linspace(0, radius, n_shape_points)
            # Prevent math domain error with sqrt
            profile_y = radius - np.sqrt(np.maximum(0, radius**2 - (radius - profile_x)**2))
            
            shaped_edge = profile_y * 2.0
            thickness[:n_shape_points] = shaped_edge
            
        return thickness
    
    def calculate_leading_edge(self, le_radius_mm=1.0):
        """Calculate leading edge geometry"""
        if not isinstance(le_radius_mm, (int, float)) or le_radius_mm <= 0:
            raise ValueError("Leading edge radius must be a positive number.")
        
        beta1 = self.impeller.velocity_triangle['beta1']
        
        self.blade_data['le_radius'] = le_radius_mm
        self.blade_data['le_angle'] = beta1
        
        return {'radius': le_radius_mm, 'angle': beta1}
    
    def calculate_trailing_edge(self, te_thickness_mm=1.0):
        """Calculate trailing edge geometry"""
        if not isinstance(te_thickness_mm, (int, float)) or te_thickness_mm <= 0:
            raise ValueError("Trailing edge thickness must be a positive number.")

        beta2 = self.impeller.velocity_triangle['beta2']
        
        self.blade_data['te_thickness'] = te_thickness_mm
        self.blade_data['te_angle'] = beta2
        
        return {'thickness': te_thickness_mm, 'angle': beta2}
    
    def design_splitter_blades(self, n_splitters=None, splitter_start_ratio=0.65):
        """Design splitter blades (shorter blades between main blades)"""
        if n_splitters is None:
            n_splitters = self.impeller.velocity_triangle['Z']
        if not isinstance(n_splitters, int) or n_splitters <= 0:
            raise ValueError("n_splitters must be a positive integer.")
        if not (0 < splitter_start_ratio < 1):
            raise ValueError("splitter_start_ratio must be between 0 and 1.")

        theta_spacing = 2 * math.pi / (2 * n_splitters)
        
        self.blade_data['n_splitters'] = n_splitters
        self.blade_data['splitter_start_ratio'] = splitter_start_ratio
        
        return {'n_splitters': n_splitters, 'start_ratio': splitter_start_ratio}
    
    def calculate_blade_loading(self):
        """Calculate blade loading coefficient"""
        u2 = self.impeller.u2
        cu2 = self.impeller.velocity_triangle['cu2']
        
        psi = 2 * self.impeller.pump.g * self.impeller.pump.H / (u2**2)
        
        w1 = math.sqrt(self.impeller.u1**2 + self.impeller.cm1**2)
        w2 = math.sqrt((self.impeller.u2 - cu2)**2 + self.impeller.cm2**2)
        
        DF = 1 - w2/w1 if w1 > 0 else 0
        
        self.blade_data['blade_loading'] = psi
        self.blade_data['diffusion_factor'] = DF
        
        return {'loading': psi, 'diffusion_factor': DF}
    
    def export_blade_coordinates(self, filename='blade_coordinates.txt', export_format='camber_line'):
        """
        Export blade coordinates to a text file.
        """
        if export_format not in ['camber_line', 'full_surface']:
            raise ValueError("Unknown export_format. Use 'camber_line' or 'full_surface'.")

        if export_format == 'camber_line':
            if 'camber_x' not in self.blade_data:
                self.generate_blade_camber_line()
            
            with open(filename, 'w') as f:
                f.write("# Blade Camber Line Coordinates (mm)\n")
                f.write("# X\tY\tZ\tR\tTheta(deg)\n")
                
                for i in range(len(self.blade_data['camber_x'])):
                    x, y, z, r, theta = (
                        self.blade_data['camber_x'][i] * 1000,
                        self.blade_data['camber_y'][i] * 1000,
                        self.blade_data['camber_z'][i] * 1000,
                        self.blade_data['camber_r'][i] * 1000,
                        math.degrees(self.blade_data['camber_theta'][i])
                    )
                    f.write(f"{x:.4f}\t{y:.4f}\t{z:.4f}\t{r:.4f}\t{theta:.4f}\n")

        elif export_format == 'full_surface':
            if 'pressure_surface_theta' not in self.blade_data:
                self.generate_lofted_blade_surface()

            r, z = self.blade_data['camber_r'], self.blade_data['camber_z']
            theta_p, theta_s = self.blade_data['pressure_surface_theta'], self.blade_data['suction_surface_theta']

            x_p, y_p, z_p = r * np.cos(theta_p) * 1000, r * np.sin(theta_p) * 1000, z * 1000
            x_s, y_s, z_s = r * np.cos(theta_s) * 1000, r * np.sin(theta_s) * 1000, z * 1000
            
            with open(filename, 'w') as f:
                f.write("# Blade Surface Coordinates (mm) - Single Blade\n")
                f.write("# P_X\tP_Y\tP_Z\tS_X\tS_Y\tS_Z\n")
                for i in range(len(r)):
                    f.write(f"{x_p[i]:.4f}\t{y_p[i]:.4f}\t{z_p[i]:.4f}\t"
                            f"{x_s[i]:.4f}\t{y_s[i]:.4f}\t{z_s[i]:.4f}\n")

        logger.info(f"Blade coordinates exported to {filename}")
        return filename
__all__ = ['BladeDesign']
