import sys
import numpy as np
import math
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QTabWidget, QFormLayout, QGroupBox, QTextEdit,
                               QSpinBox, QDoubleSpinBox, QCheckBox, QSlider,
                               QComboBox, QMessageBox, QFileDialog)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D

# Import backend modules
from Pump import CentrifugalPump, Impeller
from DesignValidation import DesignValidator
from PerformanceAnalysis import PerformanceAnalysis
from CFDExport import CFDExporter
from ManufacturingDrawing import ManufacturingDrawing
from Optimization import PumpOptimizer
from BladeDesign import BladeDesign

class MplCanvas(FigureCanvas):
    """Custom matplotlib canvas for 2D plots"""
    def __init__(self, width=5, height=4, dpi=100):
        self.figure = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.figure)

class Mpl3DCanvas(FigureCanvas):
    """Custom matplotlib canvas for 3D plots"""
    def __init__(self, width=8, height=6, dpi=100):
        self.figure = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.figure)

class MainApplication(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Centrifugal Pump Design Suite - Comprehensive")
        self.setGeometry(50, 50, 1800, 1000)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)

        # Initialize backend objects
        self.pump = None
        self.impeller = None
        self.blade_design = None

        # Create Tab Widget
        self.tabs = QTabWidget()
        self.main_layout.addWidget(self.tabs)

        # Add tabs
        self.create_design_tab()
        self.create_blade_geometry_tab()
        self.create_performance_tab()
        self.create_validation_tab()
        self.create_cfd_manufacturing_tab()
        self.create_optimization_tab()

    def create_design_tab(self):
        tab = QWidget()
        main_layout = QHBoxLayout(tab)

        # Left panel for inputs
        input_panel = QWidget()
        input_layout = QVBoxLayout(input_panel)
        input_panel.setFixedWidth(400)

        # -- Operating Conditions --
        op_conditions_group = QGroupBox("Operating Conditions")
        op_conditions_form = QFormLayout()
        self.input_Q = QLineEdit("100")
        self.input_H = QLineEdit("50")
        self.input_n = QLineEdit("2900")
        self.input_stages = QLineEdit("1")
        self.input_hub_dia = QLineEdit("0")

        op_conditions_form.addRow("Flow Rate (m³/h):", self.input_Q)
        op_conditions_form.addRow("Total Head (m):", self.input_H)
        op_conditions_form.addRow("Speed (rpm):", self.input_n)
        op_conditions_form.addRow("Number of Stages:", self.input_stages)
        op_conditions_form.addRow("Hub Diameter (mm):", self.input_hub_dia)
        op_conditions_group.setLayout(op_conditions_form)
        input_layout.addWidget(op_conditions_group)

        # -- Calculation Button --
        self.calculate_btn = QPushButton("Calculate Design")
        self.calculate_btn.clicked.connect(self.run_calculations)
        input_layout.addWidget(self.calculate_btn)
        
        # -- Results Display --
        results_group = QGroupBox("Calculated Dimensions")
        results_layout = QFormLayout()
        self.output_nq = QLabel("N/A")
        self.output_d1 = QLabel("N/A")
        self.output_d2 = QLabel("N/A")
        self.output_b1 = QLabel("N/A")
        self.output_b2 = QLabel("N/A")
        self.output_u2 = QLabel("N/A")

        results_layout.addRow("Specific Speed (nq):", self.output_nq)
        results_layout.addRow("Inlet Diameter d1 (mm):", self.output_d1)
        results_layout.addRow("Outlet Diameter d2 (mm):", self.output_d2)
        results_layout.addRow("Inlet Width b1 (mm):", self.output_b1)
        results_layout.addRow("Outlet Width b2 (mm):", self.output_b2)
        results_layout.addRow("Tip Speed u2 (m/s):", self.output_u2)
        results_group.setLayout(results_layout)
        input_layout.addWidget(results_group)

        input_layout.addStretch()
        main_layout.addWidget(input_panel)

        # Right panel for plots
        plot_panel = QWidget()
        plot_layout = QVBoxLayout(plot_panel)
        self.meridional_canvas = MplCanvas(figsize=(6, 5))
        plot_layout.addWidget(self.meridional_canvas)
        
        # Velocity triangles
        self.velocity_canvas = MplCanvas(figsize=(8, 4))
        plot_layout.addWidget(self.velocity_canvas)
        main_layout.addWidget(plot_panel)

        self.tabs.addTab(tab, "Design & Library")

    def create_blade_geometry_tab(self):
        tab = QWidget()
        main_layout = QHBoxLayout(tab)

        # Left panel - Blade Parameters
        param_panel = QWidget()
        param_layout = QVBoxLayout(param_panel)
        param_panel.setFixedWidth(350)

        # -- Blade Parameters --
        blade_params_group = QGroupBox("Blade Parameters")
        blade_params_form = QFormLayout()
        
        self.input_num_blades = QSpinBox()
        self.input_num_blades.setRange(3, 15)
        self.input_num_blades.setValue(7)
        
        self.input_leading_edge_angle = QDoubleSpinBox()
        self.input_leading_edge_angle.setRange(15, 45)
        self.input_leading_edge_angle.setValue(30)
        self.input_leading_edge_angle.setSuffix("°")
        
        self.input_trailing_edge_angle = QDoubleSpinBox()
        self.input_trailing_edge_angle.setRange(20, 40)
        self.input_trailing_edge_angle.setValue(25)
        self.input_trailing_edge_angle.setSuffix("°")
        
        self.input_blade_thickness = QDoubleSpinBox()
        self.input_blade_thickness.setRange(1, 10)
        self.input_blade_thickness.setValue(3)
        self.input_blade_thickness.setSuffix(" mm")

        blade_params_form.addRow("Number of Blades:", self.input_num_blades)
        blade_params_form.addRow("Leading Edge Angle:", self.input_leading_edge_angle)
        blade_params_form.addRow("Trailing Edge Angle:", self.input_trailing_edge_angle)
        blade_params_form.addRow("Blade Thickness:", self.input_blade_thickness)
        blade_params_group.setLayout(blade_params_form)
        param_layout.addWidget(blade_params_group)

        # -- Meridian Curve Controls --
        meridian_group = QGroupBox("Meridional Curve Controls")
        meridian_form = QFormLayout()
        
        self.axial_length_slider = QSlider()
        self.axial_length_slider.setRange(20, 80)
        self.axial_length_slider.setValue(40)
        self.axial_length_slider.setOrientation(1)  # Vertical
        
        self.hub_curve_smoothing = QCheckBox("Enable Hub Curve Smoothing")
        self.hub_curve_smoothing.setChecked(True)
        
        self.shroud_curve_smoothing = QCheckBox("Enable Shroud Curve Smoothing")
        self.shroud_curve_smoothing.setChecked(True)
        
        self.bezier_resolution = QSpinBox()
        self.bezier_resolution.setRange(50, 200)
        self.bezier_resolution.setValue(100)

        meridian_form.addRow("Axial Length Ratio (%):", self.axial_length_slider)
        meridian_form.addRow("", self.hub_curve_smoothing)
        meridian_form.addRow("", self.shroud_curve_smoothing)
        meridian_form.addRow("Bezier Resolution:", self.bezier_resolution)
        meridian_group.setLayout(meridian_form)
        param_layout.addWidget(meridian_group)

        # -- Blade Generation Buttons --
        generation_group = QGroupBox("Blade Generation")
        generation_layout = QVBoxLayout()
        
        self.generate_blades_btn = QPushButton("Generate Blade Geometry")
        self.generate_blades_btn.clicked.connect(self.generate_blade_geometry)
        generation_layout.addWidget(self.generate_blades_btn)
        
        self.show_3d_btn = QPushButton("Show 3D Blade View")
        self.show_3d_btn.clicked.connect(self.show_3d_blade_view)
        self.show_3d_btn.setEnabled(False)
        generation_layout.addWidget(self.show_3d_btn)
        
        self.export_blade_btn = QPushButton("Export Blade Coordinates")
        self.export_blade_btn.clicked.connect(self.export_blade_coordinates)
        self.export_blade_btn.setEnabled(False)
        generation_layout.addWidget(self.export_blade_btn)
        
        generation_group.setLayout(generation_layout)
        param_layout.addWidget(generation_group)

        param_layout.addStretch()
        main_layout.addWidget(param_panel)

        # Right panel - Results and Plots
        results_panel = QWidget()
        results_layout = QVBoxLayout(results_panel)

        # -- Blade Ratios Display --
        ratios_group = QGroupBox("Blade Ratios & Parameters")
        ratios_layout = QFormLayout()
        
        self.output_b2_d2_ratio = QLabel("N/A")
        self.output_blade_loading = QLabel("N/A")
        self.output_diffusion_factor = QLabel("N/A")
        self.output_wrap_angle = QLabel("N/A")
        self.output_psi = QLabel("N/A")
        self.output_sigma = QLabel("N/A")

        ratios_layout.addRow("b2/d2 Ratio:", self.output_b2_d2_ratio)
        ratios_layout.addRow("Blade Loading (ψ):", self.output_blade_loading)
        ratios_layout.addRow("Diffusion Factor:", self.output_diffusion_factor)
        ratios_layout.addRow("Wrap Angle (°):", self.output_wrap_angle)
        ratios_layout.addRow("Head Coefficient (ψ):", self.output_psi)
        ratios_layout.addRow("Slip Factor (σ):", self.output_sigma)
        ratios_group.setLayout(ratios_layout)
        results_layout.addWidget(ratios_group)

        # -- 3D Visualization Canvas --
        self.blade_3d_canvas = Mpl3DCanvas(figsize=(10, 8))
        results_layout.addWidget(self.blade_3d_canvas)

        main_layout.addWidget(results_panel)
        self.tabs.addTab(tab, "Blade Geometry")

    def run_calculations(self):
        try:
            Q = float(self.input_Q.text())
            H = float(self.input_H.text())
            n = float(self.input_n.text())
            stages = int(self.input_stages.text())
            hub_dia = float(self.input_hub_dia.text())

            self.pump = CentrifugalPump(Q, H, n, stages=stages, hub_dia_mm=hub_dia)
            
            # Create impeller with current parameters
            blade_thickness = self.input_blade_thickness.value() if hasattr(self, 'input_blade_thickness') else 2.0
            leading_edge_angle = self.input_leading_edge_angle.value() if hasattr(self, 'input_leading_edge_angle') else 30.0
            trailing_edge_angle = self.input_trailing_edge_angle.value() if hasattr(self, 'input_trailing_edge_angle') else 25.0
            num_blades = self.input_num_blades.value() if hasattr(self, 'input_num_blades') else 7
            
            self.impeller = Impeller(self.pump, 
                                   blade_thickness_mm=blade_thickness,
                                   leading_edge_angle_deg=leading_edge_angle,
                                   trailing_edge_angle_deg=trailing_edge_angle,
                                   num_blades=num_blades)
            
            self.impeller.calculate_main_dimensions()
            self.impeller.calculate_blade_angles()
            
            # Use meridional curve controls if available
            if hasattr(self, 'axial_length_slider'):
                axial_ratio = self.axial_length_slider.value() / 100.0
                self.impeller.generate_meridional_contour(axial_length_ratio=axial_ratio)
            else:
                self.impeller.generate_meridional_contour()

            # Update results
            self.output_nq.setText(f"{self.pump.nq:.2f}")
            self.output_d1.setText(f"{self.impeller.dimensions['d1']*1000:.2f}")
            self.output_d2.setText(f"{self.impeller.dimensions['d2']*1000:.2f}")
            self.output_b1.setText(f"{self.impeller.dimensions['b1']*1000:.2f}")
            self.output_b2.setText(f"{self.impeller.dimensions['b2']*1000:.2f}")
            self.output_u2.setText(f"{self.impeller.u2:.2f}")

            # Plot meridional view
            self.plot_meridional_view()
            
            # Plot velocity triangles
            self.plot_velocity_triangles()

        except ValueError as e:
            QMessageBox.warning(self, "Input Error", f"Invalid input: {e}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An error occurred: {e}")

    def plot_meridional_view(self):
        self.meridional_canvas.figure.clear()
        ax = self.meridional_canvas.figure.subplots()
        if self.impeller:
            self.impeller.plot_meridional_view(ax=ax)
        ax.set_title("Meridional View")
        ax.set_xlabel("Axial (z)")
        ax.set_ylabel("Radial (r)")
        ax.grid(True)
        ax.axis('equal')
        self.meridional_canvas.draw()

    def plot_velocity_triangles(self):
        self.velocity_canvas.figure.clear()
        if self.impeller:
            self.impeller.plot_velocity_triangles()
            
            # Clear the current figure and recreate manually for the GUI
            self.velocity_canvas.figure.clear()
            ax1 = self.velocity_canvas.figure.add_subplot(1, 2, 1)
            ax2 = self.velocity_canvas.figure.add_subplot(1, 2, 2)
            
            # Get velocity data
            vt = self.impeller.velocity_triangle
            
            # Plot inlet triangle
            u1, cm1 = vt['u1'], vt['cm1']
            ax1.quiver(0, 0, u1, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u1')
            ax1.quiver(0, 0, 0, cm1, angles='xy', scale_units='xy', scale=1, color='r', label='c1')
            ax1.quiver(u1, 0, -u1, cm1, angles='xy', scale_units='xy', scale=1, color='g', label='w1')
            ax1.set_xlim(-u1*0.2, u1*1.2)
            ax1.set_ylim(-1, cm1*1.5)
            ax1.grid(True)
            ax1.legend()
            ax1.set_title(f"Inlet Triangle (D1={self.impeller.dimensions['d1']*1000:.0f}mm)")
            ax1.set_xlabel('m/s')
            
            # Plot outlet triangle
            u2, cm2, cu2 = vt['u2'], vt['cm2'], vt['cu2']
            ax2.quiver(0, 0, u2, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u2')
            ax2.quiver(0, 0, cu2, cm2, angles='xy', scale_units='xy', scale=1, color='r', label='c2')
            ax2.quiver(u2, 0, cu2-u2, cm2, angles='xy', scale_units='xy', scale=1, color='g', label='w2')
            ax2.set_xlim(-u2*0.2, u2*1.2)
            ax2.set_ylim(-1, cm2*2.0)
            ax2.grid(True)
            ax2.legend()
            ax2.set_title(f"Outlet Triangle (D2={self.impeller.dimensions['d2']*1000:.0f}mm)")
            ax2.set_xlabel('m/s')
            
        self.velocity_canvas.draw()

    def generate_blade_geometry(self):
        if not self.impeller:
            QMessageBox.warning(self, "Warning", "Please calculate design first!")
            return
            
        try:
            # Create blade design object
            self.blade_design = BladeDesign(self.impeller)
            
            # Calculate blade geometry steps
            self.blade_design.calculate_blade_angles_distribution()
            self.blade_design.calculate_wrap_angle()
            self.blade_design.calculate_blade_thickness()
            self.blade_design.generate_blade_camber_line()
            self.blade_design.generate_blade_pressure_suction_surfaces()
            self.blade_design.calculate_leading_edge()
            self.blade_design.calculate_trailing_edge()
            self.blade_design.calculate_blade_loading()
            
            # Update blade ratios display
            self.update_blade_ratios()
            
            # Enable 3D view and export buttons
            self.show_3d_btn.setEnabled(True)
            self.export_blade_btn.setEnabled(True)
            
            # Show initial 3D view
            self.show_3d_blade_view()
            
            QMessageBox.information(self, "Success", "Blade geometry generated successfully!")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error generating blade geometry: {e}")

    def update_blade_ratios(self):
        if not self.blade_design or not self.impeller:
            return
            
        # Calculate ratios
        b2_d2_ratio = self.impeller.b2 / self.impeller.d2
        blade_loading = self.blade_design.blade_data.get('blade_loading', 0)
        diffusion_factor = self.blade_design.blade_data.get('diffusion_factor', 0)
        wrap_angle = abs(self.blade_design.blade_data.get('wrap_angle', 0))
        
        # Calculate head coefficient and slip factor
        psi = 2 * self.impeller.pump.g * self.impeller.pump.H / (self.impeller.u2**2)
        sigma = 1.0 - 0.63 * (math.pi / self.impeller.Z)
        
        # Update display
        self.output_b2_d2_ratio.setText(f"{b2_d2_ratio:.4f}")
        self.output_blade_loading.setText(f"{blade_loading:.4f}")
        self.output_diffusion_factor.setText(f"{diffusion_factor:.4f}")
        self.output_wrap_angle.setText(f"{wrap_angle:.2f}")
        self.output_psi.setText(f"{psi:.4f}")
        self.output_sigma.setText(f"{sigma:.4f}")

    def show_3d_blade_view(self):
        if not self.blade_design:
            QMessageBox.warning(self, "Warning", "Please generate blade geometry first!")
            return
            
        self.blade_3d_canvas.figure.clear()
        ax = self.blade_3d_canvas.figure.add_subplot(111, projection='3d')
        
        # Generate all blades
        blades = self.blade_design.generate_blade_surface()
        
        # Plot first few blades for clarity
        n_blades_to_plot = min(3, len(blades))
        colors = ['b', 'r', 'g']
        
        for i in range(n_blades_to_plot):
            blade = blades[i]
            
            # Plot camber line
            ax.plot(blade['x']*1000, blade['y']*1000, blade['z']*1000, 
                   colors[i], linewidth=2, label=f'Blade {i+1} Camber')
            
            # Plot pressure surface
            ax.plot(blade['x_p']*1000, blade['y_p']*1000, blade['z_p']*1000, 
                   colors[i], linewidth=1, alpha=0.7, linestyle='--')
            
            # Plot suction surface
            ax.plot(blade['x_s']*1000, blade['y_s']*1000, blade['z_s']*1000, 
                   colors[i], linewidth=1, alpha=0.7, linestyle=':')
        
        # Set labels and title
        ax.set_xlabel('X (mm)')
        ax.set_ylabel('Y (mm)')
        ax.set_zlabel('Z (mm)')
        ax.set_title('3D Blade Geometry')
        ax.legend()
        
        # Set equal aspect ratio
        max_range = max([ax.get_xlim()[1] - ax.get_xlim()[0],
                        ax.get_ylim()[1] - ax.get_ylim()[0],
                        (ax.get_zlim()[1] - ax.get_zlim()[0]) / 2])
        mid_x = (ax.get_xlim()[0] + ax.get_xlim()[1]) / 2
        mid_y = (ax.get_ylim()[0] + ax.get_ylim()[1]) / 2
        mid_z = (ax.get_zlim()[0] + ax.get_zlim()[1]) / 2
        ax.set_xlim(mid_x - max_range/2, mid_x + max_range/2)
        ax.set_ylim(mid_y - max_range/2, mid_y + max_range/2)
        ax.set_zlim(mid_z - max_range/2, mid_z + max_range/2)
        
        self.blade_3d_canvas.draw()

    def export_blade_coordinates(self):
        if not self.blade_design:
            QMessageBox.warning(self, "Warning", "Please generate blade geometry first!")
            return
            
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Export Blade Coordinates", "blade_coordinates.txt", "Text Files (*.txt)")
            
            if filename:
                self.blade_design.export_blade_coordinates(filename)
                QMessageBox.information(self, "Success", f"Blade coordinates exported to {filename}")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error exporting coordinates: {e}")

    def create_performance_tab(self):
        tab = QWidget()
        main_layout = QHBoxLayout(tab)

        # Left panel for controls
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_panel.setFixedWidth(300)

        self.run_perf_analysis_btn = QPushButton("Run Performance Analysis")
        self.run_perf_analysis_btn.clicked.connect(self.run_performance_analysis)
        control_layout.addWidget(self.run_perf_analysis_btn)
        
        control_layout.addStretch()
        main_layout.addWidget(control_panel)

        # Right panel for plots
        plot_panel = QWidget()
        plot_layout = QVBoxLayout(plot_panel)
        
        # Create 4 canvases for performance curves
        self.hq_canvas = MplCanvas(figsize=(5, 4))
        self.eff_canvas = MplCanvas(figsize=(5, 4))
        self.pow_canvas = MplCanvas(figsize=(5, 4))
        self.npsh_canvas = MplCanvas(figsize=(5, 4))
        
        plot_grid = QWidget()
        grid = QVBoxLayout(plot_grid)
        grid.addWidget(self.hq_canvas)
        grid.addWidget(self.eff_canvas)
        grid.addWidget(self.pow_canvas)
        grid.addWidget(self.npsh_canvas)

        plot_layout.addWidget(plot_grid)
        main_layout.addWidget(plot_panel)

        self.tabs.addTab(tab, "Performance")

    def run_performance_analysis(self):
        if not self.impeller:
            QMessageBox.warning(self, "Warning", "Calculate a design first.")
            return

        try:
            perf_analyzer = PerformanceAnalysis(self.impeller)
            
            # Calculate all curves
            q_m3h, h_curve = perf_analyzer.calculate_hq_curve()
            eff_curve = perf_analyzer.calculate_efficiency_curve()
            pow_curve = perf_analyzer.calculate_power_curve()
            npsh_r_curve = perf_analyzer.calculate_npsh_required()

            # Plot HQ Curve
            self.hq_canvas.figure.clear()
            ax_hq = self.hq_canvas.figure.subplots()
            ax_hq.plot(q_m3h, h_curve, label='H-Q Curve')
            ax_hq.set_title('Head vs. Flow')
            ax_hq.set_xlabel('Flow Rate (m³/h)')
            ax_hq.set_ylabel('Head (m)')
            ax_hq.grid(True)
            ax_hq.legend()
            self.hq_canvas.draw()
            
            # Plot Efficiency Curve
            self.eff_canvas.figure.clear()
            ax_eff = self.eff_canvas.figure.subplots()
            ax_eff.plot(q_m3h, eff_curve, label='Efficiency Curve')
            ax_eff.set_title('Efficiency vs. Flow')
            ax_eff.set_xlabel('Flow Rate (m³/h)')
            ax_eff.set_ylabel('Efficiency (%)')
            ax_eff.grid(True)
            ax_eff.legend()
            self.eff_canvas.draw()
            
            # Plot Power Curve
            self.pow_canvas.figure.clear()
            ax_pow = self.pow_canvas.figure.subplots()
            ax_pow.plot(q_m3h, pow_curve, label='Power Curve')
            ax_pow.set_title('Power vs. Flow')
            ax_pow.set_xlabel('Flow Rate (m³/h)')
            ax_pow.set_ylabel('Power (kW)')
            ax_pow.grid(True)
            ax_pow.legend()
            self.pow_canvas.draw()
            
            # Plot NPSHr Curve
            self.npsh_canvas.figure.clear()
            ax_npsh = self.npsh_canvas.figure.subplots()
            ax_npsh.plot(q_m3h, npsh_r_curve, label='NPSHr Curve')
            ax_npsh.set_title('NPSHrequired vs. Flow')
            ax_npsh.set_xlabel('Flow Rate (m³/h)')
            ax_npsh.set_ylabel('NPSHr (m)')
            ax_npsh.grid(True)
            ax_npsh.legend()
            self.npsh_canvas.draw()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error during performance analysis: {e}")

    def create_validation_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        self.validate_btn = QPushButton("Validate Design")
        self.validate_btn.clicked.connect(self.run_validation)
        layout.addWidget(self.validate_btn)
        
        self.validation_results_text = QTextEdit()
        self.validation_results_text.setReadOnly(True)
        self.validation_results_text.setFontFamily("Courier")
        layout.addWidget(self.validation_results_text)
        
        self.tabs.addTab(tab, "Validation")

    def run_validation(self):
        if not self.impeller:
            self.validation_results_text.setText("Please calculate a design first.")
            return
            
        validator = DesignValidator(self.impeller, self.pump)
        summary = validator.get_summary()
        self.validation_results_text.setText(summary)

    def create_cfd_manufacturing_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # CFD Export Group
        cfd_group = QGroupBox("CFD Export")
        cfd_layout = QHBoxLayout()
        self.export_fluent_btn = QPushButton("Export ANSYS Fluent (.msh)")
        self.export_fluent_btn.clicked.connect(lambda: self.run_export('fluent'))
        self.export_openfoam_btn = QPushButton("Export OpenFOAM Case")
        self.export_openfoam_btn.clicked.connect(lambda: self.run_export('openfoam'))
        self.export_stl_btn = QPushButton("Export STL")
        self.export_stl_btn.clicked.connect(lambda: self.run_export('stl'))
        cfd_layout.addWidget(self.export_fluent_btn)
        cfd_layout.addWidget(self.export_openfoam_btn)
        cfd_layout.addWidget(self.export_stl_btn)
        cfd_group.setLayout(cfd_layout)
        layout.addWidget(cfd_group)

        # Manufacturing Export Group
        mfg_group = QGroupBox("Manufacturing Export")
        mfg_layout = QHBoxLayout()
        self.export_step_btn = QPushButton("Export STEP")
        self.export_step_btn.clicked.connect(lambda: self.run_export('step'))
        self.export_pdf_btn = QPushButton("Generate PDF Drawing")
        self.export_pdf_btn.clicked.connect(lambda: self.run_export('pdf'))
        self.export_dxf_btn = QPushButton("Export DXF")
        self.export_dxf_btn.clicked.connect(lambda: self.run_export('dxf'))
        mfg_layout.addWidget(self.export_step_btn)
        mfg_layout.addWidget(self.export_pdf_btn)
        mfg_layout.addWidget(self.export_dxf_btn)
        mfg_group.setLayout(mfg_layout)
        layout.addWidget(mfg_group)
        
        # Output Console
        self.export_console = QTextEdit()
        self.export_console.setReadOnly(True)
        layout.addWidget(self.export_console)

        self.tabs.addTab(tab, "CFD & Manufacturing")

    def run_export(self, export_type):
        if not self.impeller or not self.blade_design:
            self.export_console.setText("Please calculate a design and generate blades first.")
            return

        try:
            cfd_exporter = CFDExporter(self.impeller, self.blade_design)
            mfg_exporter = ManufacturingDrawing(self.impeller, self.blade_design)
            
            output_path = ""
            if export_type == 'fluent':
                output_path = cfd_exporter.export_ansys_fluent()
            elif export_type == 'openfoam':
                output_path = cfd_exporter.export_openfoam()
            elif export_type == 'stl':
                output_path = cfd_exporter.export_stl()
            elif export_type == 'step':
                output_path = cfd_exporter.export_step()
            elif export_type == 'pdf':
                output_path = mfg_exporter.create_technical_drawing()
            elif export_type == 'dxf':
                output_path = mfg_exporter.export_dxf()

            summary = f"Successfully exported {export_type.upper()} file to:\n{output_path}\n\n"
            if export_type in ['fluent', 'openfoam', 'stl']:
                summary += cfd_exporter.get_cfd_summary()
                
            self.export_console.setText(summary)

        except Exception as e:
            self.export_console.setText(f"Error during {export_type} export:\n{e}")

    def create_optimization_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        self.optimize_btn = QPushButton("Run Design Optimization")
        self.optimize_btn.clicked.connect(self.run_optimization)
        layout.addWidget(self.optimize_btn)
        
        self.optimization_results_text = QTextEdit()
        self.optimization_results_text.setReadOnly(True)
        self.optimization_results_text.setFontFamily("Courier")
        layout.addWidget(self.optimization_results_text)
        
        self.tabs.addTab(tab, "Optimization")

    def run_optimization(self):
        try:
            Q = float(self.input_Q.text())
            H = float(self.input_H.text())
            n = float(self.input_n.text())
            stages = int(self.input_stages.text())
            
            optimizer = PumpOptimizer(Q, H, n, stages)
            self.optimization_results_text.setText("Running optimization... please wait.")
            QApplication.processEvents() # Update GUI
            
            best_design = optimizer.optimize_design()
            summary = optimizer.get_optimization_summary()
            self.optimization_results_text.setText(summary)
            
        except ValueError:
            self.optimization_results_text.setText("Error: Invalid operating conditions input.")
        except Exception as e:
            self.optimization_results_text.setText(f"Error during optimization:\n{e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = MainApplication()
    main_window.show()
    sys.exit(app.exec())
