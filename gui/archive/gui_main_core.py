import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFormLayout, QHBoxLayout, QGroupBox
from PySide6.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

# Import core modules
from core.pump import CentrifugalPump, Impeller
from core.blade_design import BladeDesign
from core.performance_analysis import PerformanceAnalysis
from core.design_validation import DesignValidator
from core.cfd_export import CFDExporter
from core.optimization import PumpOptimizer
from core.manufacturing_drawing import ManufacturingDrawing
from core.design_library import DesignLibrary
from core.logger import setup_logger
from materials import MATERIALS

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Impeller Design Application")
        self.setGeometry(100, 100, 1400, 900)

        # Setup logger
        self.logger = setup_logger()

        # Initialize shared backend objects
        self.pump = CentrifugalPump(flow_rate_m3h=100, head_m=20, speed_rpm=2900)
        self.impeller = Impeller(self.pump)
        self.blade_design = BladeDesign(self.impeller)

        # Initialize other core objects (some will be created when needed)
        self.performance_analysis = None
        self.design_validator = None
        self.cfd_exporter = None
        self.optimizer = PumpOptimizer(self.pump.Q_m3h, self.pump.H_total, self.pump.n_rpm)
        self.manufacturing_drawing = None
        self.design_library = DesignLibrary()

        # Create tab widget
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)

        # Create tabs
        self.design_tab = QWidget()
        self.blade_geometry_tab = QWidget()
        self.performance_tab = QWidget()
        self.validation_tab = QWidget()
        self.export_tab = QWidget()
        self.optimization_tab = QWidget()

        # Add tabs to widget
        self.tab_widget.addTab(self.design_tab, "Design & Library")
        self.tab_widget.addTab(self.blade_geometry_tab, "Blade Geometry")
        self.tab_widget.addTab(self.performance_tab, "Performance")
        self.tab_widget.addTab(self.validation_tab, "Validation")
        self.tab_widget.addTab(self.export_tab, "Export")
        self.tab_widget.addTab(self.optimization_tab, "Optimization")

        # Set up basic layouts for each tab with placeholders
        tabs = [
            (self.design_tab, "Design parameters and pump configuration"),
            (self.performance_tab, "Performance analysis and curves"),
            (self.validation_tab, "Design validation and checks"),
            (self.export_tab, "Export options (CFD, CAD, etc.)"),
            (self.optimization_tab, "Optimization tools")
        ]

        for tab, description in tabs:
            layout = QVBoxLayout()
            tab.setLayout(layout)
            label = QLabel(description)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)

        # Setup blade geometry tab
        self.setup_blade_geometry_tab()

        # Setup performance tab
        self.setup_performance_tab()

        # Setup validation tab
        self.setup_validation_tab()

    def setup_blade_geometry_tab(self):
        """Setup the blade geometry tab with controls and visualization"""
        from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QGroupBox, QFormLayout, QLabel, QSpinBox, QDoubleSpinBox, QPushButton, QSplitter
        from PySide6.QtCore import Qt

        # Main horizontal layout
        main_layout = QHBoxLayout()
        self.blade_geometry_tab.setLayout(main_layout)

        # Left side: Controls
        controls_widget = QWidget()
        controls_layout = QVBoxLayout()
        controls_widget.setLayout(controls_layout)
        controls_widget.setMaximumWidth(400)

        # Blade Parameters Group
        blade_group = QGroupBox("Blade Parameters")
        blade_layout = QFormLayout()
        blade_group.setLayout(blade_layout)

        # Number of blades
        self.num_blades_spin = QSpinBox()
        self.num_blades_spin.setRange(3, 12)
        self.num_blades_spin.setValue(7)
        blade_layout.addRow("Number of Blades (Z):", self.num_blades_spin)

        # Beta1
        self.beta1_spin = QDoubleSpinBox()
        self.beta1_spin.setRange(10, 45)
        self.beta1_spin.setValue(25)
        self.beta1_spin.setSuffix(" °")
        blade_layout.addRow("Inlet Angle (β₁):", self.beta1_spin)

        # Beta2
        self.beta2_spin = QDoubleSpinBox()
        self.beta2_spin.setRange(15, 50)
        self.beta2_spin.setValue(25)
        self.beta2_spin.setSuffix(" °")
        blade_layout.addRow("Outlet Angle (β₂):", self.beta2_spin)

        # Thickness
        self.thickness_inlet_spin = QDoubleSpinBox()
        self.thickness_inlet_spin.setRange(1, 10)
        self.thickness_inlet_spin.setValue(3)
        self.thickness_inlet_spin.setSuffix(" mm")
        blade_layout.addRow("Inlet Thickness:", self.thickness_inlet_spin)

        self.thickness_outlet_spin = QDoubleSpinBox()
        self.thickness_outlet_spin.setRange(0.5, 5)
        self.thickness_outlet_spin.setValue(2)
        self.thickness_outlet_spin.setSuffix(" mm")
        blade_layout.addRow("Outlet Thickness:", self.thickness_outlet_spin)

        controls_layout.addWidget(blade_group)

        # Meridional Curve Controls Group
        meridional_group = QGroupBox("Meridional Curve Controls")
        meridional_layout = QFormLayout()
        meridional_group.setLayout(meridional_layout)

        # Hub control points
        self.hub_p1_z_spin = QDoubleSpinBox()
        self.hub_p1_z_spin.setRange(0.1, 0.8)
        self.hub_p1_z_spin.setValue(0.3)
        self.hub_p1_z_spin.setSingleStep(0.05)
        meridional_layout.addRow("Hub P1 Z-factor:", self.hub_p1_z_spin)

        self.hub_p1_r_spin = QDoubleSpinBox()
        self.hub_p1_r_spin.setRange(0, 0.5)
        self.hub_p1_r_spin.setValue(0.0)
        self.hub_p1_r_spin.setSingleStep(0.05)
        meridional_layout.addRow("Hub P1 R-factor:", self.hub_p1_r_spin)

        self.hub_p2_z_spin = QDoubleSpinBox()
        self.hub_p2_z_spin.setRange(0.5, 1.2)
        self.hub_p2_z_spin.setValue(1.0)
        self.hub_p2_z_spin.setSingleStep(0.05)
        meridional_layout.addRow("Hub P2 Z-factor:", self.hub_p2_z_spin)

        self.hub_p2_r_spin = QDoubleSpinBox()
        self.hub_p2_r_spin.setRange(0.3, 1.0)
        self.hub_p2_r_spin.setValue(0.6)
        self.hub_p2_r_spin.setSingleStep(0.05)
        meridional_layout.addRow("Hub P2 R-factor:", self.hub_p2_r_spin)

        # Shroud control points
        self.shroud_p1_z_spin = QDoubleSpinBox()
        self.shroud_p1_z_spin.setRange(0.1, 0.8)
        self.shroud_p1_z_spin.setValue(0.36)
        self.shroud_p1_z_spin.setSingleStep(0.05)
        meridional_layout.addRow("Shroud P1 Z-factor:", self.shroud_p1_z_spin)

        self.shroud_p1_r_spin = QDoubleSpinBox()
        self.shroud_p1_r_spin.setRange(0, 0.5)
        self.shroud_p1_r_spin.setValue(0.0)
        self.shroud_p1_r_spin.setSingleStep(0.05)
        meridional_layout.addRow("Shroud P1 R-factor:", self.shroud_p1_r_spin)

        self.shroud_p2_z_spin = QDoubleSpinBox()
        self.shroud_p2_z_spin.setRange(0.5, 1.2)
        self.shroud_p2_z_spin.setValue(0.95)
        self.shroud_p2_z_spin.setSingleStep(0.05)
        meridional_layout.addRow("Shroud P2 Z-factor:", self.shroud_p2_z_spin)

        self.shroud_p2_r_spin = QDoubleSpinBox()
        self.shroud_p2_r_spin.setRange(0.3, 1.0)
        self.shroud_p2_r_spin.setValue(0.6)
        self.shroud_p2_r_spin.setSingleStep(0.05)
        meridional_layout.addRow("Shroud P2 R-factor:", self.shroud_p2_r_spin)

        controls_layout.addWidget(meridional_group)

        # Generate button
        self.generate_button = QPushButton("Generate Blade Geometry")
        self.generate_button.clicked.connect(self.generate_blade_geometry)
        controls_layout.addWidget(self.generate_button)

        # Blade ratios display
        ratios_group = QGroupBox("Blade Ratios")
        ratios_layout = QVBoxLayout()
        ratios_group.setLayout(ratios_layout)

        self.ratios_label = QLabel("Generate geometry to see ratios")
        ratios_layout.addWidget(self.ratios_label)

        controls_layout.addWidget(ratios_group)

        # Export button
        self.export_button = QPushButton("Export Blade Coordinates")
        self.export_button.clicked.connect(self.export_blade_coordinates)
        self.export_button.setEnabled(False)
        controls_layout.addWidget(self.export_button)

        controls_layout.addStretch()

        # Right side: Visualization
        viz_widget = QWidget()
        viz_layout = QVBoxLayout()
        viz_widget.setLayout(viz_layout)

        # Matplotlib canvas for 3D blade visualization
        self.blade_canvas = FigureCanvas(Figure(figsize=(8, 6)))
        viz_layout.addWidget(self.blade_canvas)

        # Splitter to allow resizing
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(controls_widget)
        splitter.addWidget(viz_widget)
        splitter.setSizes([400, 800])

        main_layout.addWidget(splitter)

    def setup_performance_tab(self):
        """Setup the performance analysis tab with controls and plots"""
        from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QGroupBox, QFormLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QSplitter

        # Main horizontal layout
        main_layout = QHBoxLayout()
        self.performance_tab.setLayout(main_layout)

        # Left side: Controls
        controls_widget = QWidget()
        controls_layout = QVBoxLayout()
        controls_widget.setLayout(controls_layout)
        controls_widget.setMaximumWidth(300)

        # Performance Analysis Group
        analysis_group = QGroupBox("Performance Analysis")
        analysis_layout = QVBoxLayout()
        analysis_group.setLayout(analysis_layout)

        # Calculate button
        self.calc_performance_btn = QPushButton("Calculate Performance")
        self.calc_performance_btn.clicked.connect(self.calculate_performance)
        analysis_layout.addWidget(self.calc_performance_btn)

        # Operating Point Group
        op_group = QGroupBox("Operating Point")
        op_layout = QFormLayout()
        op_group.setLayout(op_layout)

        self.op_flow_edit = QLineEdit("100")
        op_layout.addRow("Flow Rate (m³/h):", self.op_flow_edit)

        # Get operating point button
        self.get_op_btn = QPushButton("Get Operating Point")
        self.get_op_btn.clicked.connect(self.get_operating_point)
        analysis_layout.addWidget(self.get_op_btn)

        controls_layout.addWidget(analysis_group)
        controls_layout.addWidget(op_group)
        controls_layout.addStretch()

        # Right side: Plots
        plots_widget = QWidget()
        plots_layout = QVBoxLayout()
        plots_widget.setLayout(plots_layout)

        # Scroll area for plots
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)

        # H-Q Curve plot
        hq_group = QGroupBox("H-Q Curve")
        hq_layout = QVBoxLayout(hq_group)
        self.hq_figure = Figure(figsize=(8, 4))
        self.hq_canvas = FigureCanvas(self.hq_figure)
        self.hq_toolbar = NavigationToolbar(self.hq_canvas, hq_group)
        hq_layout.addWidget(self.hq_toolbar)
        hq_layout.addWidget(self.hq_canvas)
        scroll_layout.addWidget(hq_group)

        # Efficiency Curve plot
        eta_group = QGroupBox("Efficiency Curve")
        eta_layout = QVBoxLayout(eta_group)
        self.eta_figure = Figure(figsize=(8, 4))
        self.eta_canvas = FigureCanvas(self.eta_figure)
        self.eta_toolbar = NavigationToolbar(self.eta_canvas, eta_group)
        eta_layout.addWidget(self.eta_toolbar)
        eta_layout.addWidget(self.eta_canvas)
        scroll_layout.addWidget(eta_group)

        # Power Curve plot
        power_group = QGroupBox("Power Curve")
        power_layout = QVBoxLayout(power_group)
        self.power_figure = Figure(figsize=(8, 4))
        self.power_canvas = FigureCanvas(self.power_figure)
        self.power_toolbar = NavigationToolbar(self.power_canvas, power_group)
        power_layout.addWidget(self.power_toolbar)
        power_layout.addWidget(self.power_canvas)
        scroll_layout.addWidget(power_group)

        # NPSH Curve plot
        npsh_group = QGroupBox("NPSH Required Curve")
        npsh_layout = QVBoxLayout(npsh_group)
        self.npsh_figure = Figure(figsize=(8, 4))
        self.npsh_canvas = FigureCanvas(self.npsh_figure)
        self.npsh_toolbar = NavigationToolbar(self.npsh_canvas, npsh_group)
        npsh_layout.addWidget(self.npsh_toolbar)
        npsh_layout.addWidget(self.npsh_canvas)
        scroll_layout.addWidget(npsh_group)

        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        plots_layout.addWidget(scroll_area)

        # Results display
        self.performance_results_text = QLabel("Performance results will appear here")
        self.performance_results_text.setWordWrap(True)
        self.performance_results_text.setStyleSheet("border: 1px solid #ccc; padding: 5px;")
        plots_layout.addWidget(self.performance_results_text)

        # Splitter to allow resizing
        splitter = QSplitter()
        splitter.addWidget(controls_widget)
        splitter.addWidget(plots_widget)
        splitter.setSizes([300, 800])

        main_layout.addWidget(splitter)

    def setup_validation_tab(self):
        """Setup the validation tab with design validation controls and results"""
        from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QGroupBox, QFormLayout, QLabel, QComboBox, QPushButton, QTextEdit, QSplitter

        # Main horizontal layout
        main_layout = QHBoxLayout()
        self.validation_tab.setLayout(main_layout)

        # Left side: Controls
        controls_widget = QWidget()
        controls_layout = QVBoxLayout()
        controls_widget.setLayout(controls_layout)
        controls_widget.setMaximumWidth(300)

        # Material Selection Group
        material_group = QGroupBox("Material Selection")
        material_layout = QFormLayout()
        material_group.setLayout(material_layout)

        self.material_combo = QComboBox()
        self.material_combo.addItems(list(MATERIALS.keys()))
        self.material_combo.setCurrentText("Cast Iron (ASTM A48)")  # Default
        material_layout.addRow("Material:", self.material_combo)

        controls_layout.addWidget(material_group)

        # Validation Controls Group
        validation_group = QGroupBox("Validation Controls")
        validation_layout = QVBoxLayout()
        validation_group.setLayout(validation_layout)

        # Run validation button
        self.run_validation_btn = QPushButton("Run Design Validation")
        self.run_validation_btn.clicked.connect(self.run_design_validation)
        validation_layout.addWidget(self.run_validation_btn)

        controls_layout.addWidget(validation_group)
        controls_layout.addStretch()

        # Right side: Results
        results_widget = QWidget()
        results_layout = QVBoxLayout()
        results_widget.setLayout(results_layout)

        # Validation Results Group
        results_group = QGroupBox("Validation Results")
        results_group_layout = QVBoxLayout()
        results_group.setLayout(results_group_layout)

        self.validation_results_text = QTextEdit()
        self.validation_results_text.setReadOnly(True)
        self.validation_results_text.setPlainText("Click 'Run Design Validation' to check the current design against engineering standards.")
        results_group_layout.addWidget(self.validation_results_text)

        results_layout.addWidget(results_group)

        # Splitter to allow resizing
        splitter = QSplitter()
        splitter.addWidget(controls_widget)
        splitter.addWidget(results_widget)
        splitter.setSizes([300, 700])

        main_layout.addWidget(splitter)

    def generate_blade_geometry(self):
        """Generate blade geometry and update visualization"""
        # Update impeller parameters
        self.impeller.num_blades = self.num_blades_spin.value()
        self.impeller.velocity_triangle['Z'] = self.num_blades_spin.value()
        self.impeller.velocity_triangle['beta1'] = self.beta1_spin.value()
        self.impeller.velocity_triangle['beta2'] = self.beta2_spin.value()

        # Update blade design thickness
        self.blade_design.calculate_blade_thickness(
            t_inlet_mm=self.thickness_inlet_spin.value(),
            t_outlet_mm=self.thickness_outlet_spin.value()
        )

        # Generate meridional contour with custom control points
        hub_p1 = (self.hub_p1_z_spin.value(), self.hub_p1_r_spin.value())
        hub_p2 = (self.hub_p2_z_spin.value(), self.hub_p2_r_spin.value())
        shroud_p1 = (self.shroud_p1_z_spin.value(), self.shroud_p1_r_spin.value())
        shroud_p2 = (self.shroud_p2_z_spin.value(), self.shroud_p2_r_spin.value())

        self.impeller.generate_meridional_contour_independent(
            hub_p1=hub_p1, hub_p2=hub_p2,
            shroud_p1=shroud_p1, shroud_p2=shroud_p2
        )

        # Generate blade surfaces
        blades = self.blade_design.generate_blade_surface(n_blades=self.num_blades_spin.value())

        # Create performance analysis now that impeller has dimensions
        self.performance_analysis = PerformanceAnalysis(self.impeller)

        # Update visualization
        self.update_blade_visualization()

        # Update ratios display
        self.update_blade_ratios()

        # Enable export
        self.export_button.setEnabled(True)

    def update_blade_visualization(self):
        """Update the 3D blade visualization"""
        self.blade_canvas.figure.clear()

        ax = self.blade_canvas.figure.add_subplot(111, projection='3d')

        if hasattr(self.blade_design, 'blade_data') and 'all_blades' in self.blade_design.blade_data:
            blades = self.blade_design.blade_data['all_blades']
            for blade in blades:
                # Plot camber line
                ax.plot(blade['x'], blade['y'], blade['z'], 'b-', linewidth=2, label='Camber' if blade['blade_num'] == 1 else "")
                # Plot pressure surface
                ax.plot(blade['x_p'], blade['y_p'], blade['z_p'], 'r--', linewidth=1, label='Pressure' if blade['blade_num'] == 1 else "")
                # Plot suction surface
                ax.plot(blade['x_s'], blade['y_s'], blade['z_s'], 'g--', linewidth=1, label='Suction' if blade['blade_num'] == 1 else "")

        ax.set_xlabel('X (mm)')
        ax.set_ylabel('Y (mm)')
        ax.set_zlabel('Z (mm)')
        ax.set_title('3D Blade Geometry')
        ax.legend()
        ax.set_box_aspect([1,1,0.5])  # Equal aspect ratio

        self.blade_canvas.draw()

    def update_blade_ratios(self):
        """Update the blade ratios display"""
        if not self.impeller.dimensions:
            return

        d1 = self.impeller.dimensions['d1']
        d2 = self.impeller.dimensions['d2']
        b1 = self.impeller.dimensions['b1']
        b2 = self.impeller.dimensions['b2']

        ratios_text = f"""
        D₂/D₁ = {d2/d1:.3f}
        B₂/B₁ = {b2/b1:.3f}
        B₂/D₂ = {b2/d2:.3f}
        B₁/D₁ = {b1/d1:.3f}
        """

        if hasattr(self.blade_design, 'blade_data') and 'wrap_angle' in self.blade_design.blade_data:
            wrap_angle = self.blade_design.blade_data['wrap_angle']
            ratios_text += f"Wrap Angle = {wrap_angle:.1f}°\n"

        self.ratios_label.setText(ratios_text.strip())

    def export_blade_coordinates(self):
        """Export blade coordinates to file"""
        filename = self.blade_design.export_blade_coordinates()
        # Could show a message box here
        print(f"Exported to {filename}")

    def calculate_performance(self):
        """Calculate and display performance curves"""
        try:
            # Calculate performance curves
            Q_range, H_curve = self.performance_analysis.calculate_hq_curve()
            eta_curve = self.performance_analysis.calculate_efficiency_curve()
            power_curve = self.performance_analysis.calculate_power_curve()
            npsh_curve = self.performance_analysis.calculate_npsh_required()

            # Plot H-Q curve
            self.hq_figure.clear()
            ax = self.hq_figure.add_subplot(111)
            ax.plot(Q_range, H_curve, 'b-', linewidth=2, label='H-Q Curve')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Head (m)')
            ax.set_title('H-Q Performance Curve')
            ax.grid(True)
            ax.legend()
            self.hq_canvas.draw()

            # Plot efficiency curve
            self.eta_figure.clear()
            ax = self.eta_figure.add_subplot(111)
            ax.plot(Q_range, eta_curve * 100, 'g-', linewidth=2, label='Efficiency')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Efficiency (%)')
            ax.set_title('Efficiency Curve')
            ax.grid(True)
            ax.legend()
            self.eta_canvas.draw()

            # Plot power curve
            self.power_figure.clear()
            ax = self.power_figure.add_subplot(111)
            ax.plot(Q_range, power_curve, 'r-', linewidth=2, label='Power')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Power (kW)')
            ax.set_title('Power Consumption Curve')
            ax.grid(True)
            ax.legend()
            self.power_canvas.draw()

            # Plot NPSH curve
            self.npsh_figure.clear()
            ax = self.npsh_figure.add_subplot(111)
            ax.plot(Q_range, npsh_curve, 'm-', linewidth=2, label='NPSH Required')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('NPSH Required (m)')
            ax.set_title('NPSH Required Curve')
            ax.grid(True)
            ax.legend()
            self.npsh_canvas.draw()

            # Display results
            results = "Performance Analysis Results:\n\n"
            results += f"Design Point:\n"
            results += f"Flow Rate: {self.pump.Q_m3h} m³/h\n"
            results += f"Head: {self.pump.H} m\n"
            results += f"Power: {self.pump.power_kw:.2f} kW\n"
            results += f"Efficiency: {self.pump.eta:.2%}\n\n"

            # Best efficiency point
            eta_max_idx = np.argmax(eta_curve)
            Q_bep = Q_range[eta_max_idx]
            H_bep = H_curve[eta_max_idx]
            eta_bep = eta_curve[eta_max_idx]
            P_bep = power_curve[eta_max_idx]

            results += f"Best Efficiency Point:\n"
            results += f"Flow Rate: {Q_bep:.1f} m³/h\n"
            results += f"Head: {H_bep:.2f} m\n"
            results += f"Power: {P_bep:.2f} kW\n"
            results += f"Efficiency: {eta_bep:.2%}\n"

            self.performance_results_text.setText(results)

        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Calculation Error", f"Performance calculation failed: {e}")

    def get_operating_point(self):
        """Calculate and display operating point performance"""
        try:
            Q_op = float(self.op_flow_edit.text())
            op_point = self.performance_analysis.get_operating_point(Q_op)

            # Plot operating point on all curves
            Q_range = self.performance_analysis.performance_data['Q_m3h']

            # H-Q curve with operating point
            self.hq_figure.clear()
            ax = self.hq_figure.add_subplot(111)
            ax.plot(Q_range, self.performance_analysis.performance_data['H_curve'], 'b-', linewidth=2, label='H-Q Curve')
            ax.plot(Q_op, op_point['head_m'], 'ro', markersize=8, label=f'Operating Point ({Q_op} m³/h)')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Head (m)')
            ax.set_title('H-Q Performance Curve')
            ax.grid(True)
            ax.legend()
            self.hq_canvas.draw()

            # Efficiency curve with operating point
            self.eta_figure.clear()
            ax = self.eta_figure.add_subplot(111)
            ax.plot(Q_range, self.performance_analysis.performance_data['efficiency'] * 100, 'g-', linewidth=2, label='Efficiency')
            ax.plot(Q_op, op_point['efficiency'] * 100, 'ro', markersize=8, label=f'Operating Point ({Q_op} m³/h)')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Efficiency (%)')
            ax.set_title('Efficiency Curve')
            ax.grid(True)
            ax.legend()
            self.eta_canvas.draw()

            # Power curve with operating point
            self.power_figure.clear()
            ax = self.power_figure.add_subplot(111)
            ax.plot(Q_range, self.performance_analysis.performance_data['power_kw'], 'r-', linewidth=2, label='Power')
            ax.plot(Q_op, op_point['power_kw'], 'ro', markersize=8, label=f'Operating Point ({Q_op} m³/h)')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('Power (kW)')
            ax.set_title('Power Consumption Curve')
            ax.grid(True)
            ax.legend()
            self.power_canvas.draw()

            # NPSH curve with operating point
            self.npsh_figure.clear()
            ax = self.npsh_figure.add_subplot(111)
            ax.plot(Q_range, self.performance_analysis.performance_data['npsh_required'], 'm-', linewidth=2, label='NPSH Required')
            ax.plot(Q_op, op_point['npsh_required_m'], 'ro', markersize=8, label=f'Operating Point ({Q_op} m³/h)')
            ax.set_xlabel('Flow Rate (m³/h)')
            ax.set_ylabel('NPSH Required (m)')
            ax.set_title('NPSH Required Curve')
            ax.grid(True)
            ax.legend()
            self.npsh_canvas.draw()

            # Display results
            results = f"Operating Point at {Q_op} m³/h:\n"
            results += f"Head: {op_point['head_m']:.2f} m\n"
            results += f"Efficiency: {op_point['efficiency']:.2%}\n"
            results += f"Power: {op_point['power_kw']:.2f} kW\n"
            results += f"NPSH Required: {op_point['npsh_required_m']:.2f} m\n"
            if op_point['npsh_available_m'] is not None:
                results += f"NPSH Available: {op_point['npsh_available_m']:.2f} m\n"

            self.performance_results_text.setText(results)

        except ValueError:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Input Error", "Please enter a valid flow rate")
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Calculation Error", f"Operating point calculation failed: {e}")

    def run_design_validation(self):
        """Run design validation using DesignValidator"""
        try:
            # Get selected material
            material_name = self.material_combo.currentText()
            material = MATERIALS[material_name]

            # Create design validator
            self.design_validator = DesignValidator(self.impeller, self.pump, material)

            # Run validation
            results = self.design_validator.validate_all()

            # Format results for display
            result_text = self.design_validator.get_summary()

            # Update the text area
            self.validation_results_text.setPlainText(result_text)

        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Validation Error", f"Design validation failed: {e}")
            self.validation_results_text.setPlainText(f"Validation Error: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())