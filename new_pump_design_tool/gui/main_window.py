import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QGroupBox, QFormLayout, QTextEdit, QSplitter)
from PySide6.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("New Pump Design Tool")
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.layout = QVBoxLayout(central_widget)

        # Initialize pump and impeller objects
        self.pump = None
        self.impeller = None

        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface components."""
        # Create main splitter for left panel and right area
        splitter = QSplitter(Qt.Horizontal)
        self.layout.addWidget(splitter)

        # Left panel for inputs
        self.create_input_panel()
        splitter.addWidget(self.left_panel)

        # Right panel for results
        self.create_results_panel()
        splitter.addWidget(self.right_panel)

        # Set splitter proportions
        splitter.setSizes([400, 800])

    def create_input_panel(self):
        """Create the input panel with design parameters."""
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)

        # Operating Conditions Group
        input_group = QGroupBox("Operating Conditions")
        input_form = QFormLayout()

        self.input_flow = QLineEdit("100")
        self.input_head = QLineEdit("50")
        self.input_speed = QLineEdit("2900")
        self.input_stages = QLineEdit("1")
        self.input_hub_dia = QLineEdit("0")

        input_form.addRow("Flow Rate (m³/h):", self.input_flow)
        input_form.addRow("Head (m):", self.input_head)
        input_form.addRow("Speed (rpm):", self.input_speed)
        input_form.addRow("Stages:", self.input_stages)
        input_form.addRow("Hub Diameter (mm):", self.input_hub_dia)

        input_group.setLayout(input_form)
        left_layout.addWidget(input_group)

        # Calculate Button
        self.btn_calculate = QPushButton("Calculate Design")
        self.btn_calculate.clicked.connect(self.run_calculation)
        self.btn_calculate.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        left_layout.addWidget(self.btn_calculate)

        # Results Summary
        self.results_summary = QTextEdit()
        self.results_summary.setReadOnly(True)
        self.results_summary.setMaximumHeight(200)
        left_layout.addWidget(QLabel("Results Summary:"))
        left_layout.addWidget(self.results_summary)

        left_layout.addStretch()

    def create_results_panel(self):
        """Create the results panel for displaying calculations."""
        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)

        # Placeholder for future plots and detailed results
        self.results_display = QTextEdit()
        self.results_display.setReadOnly(True)
        right_layout.addWidget(QLabel("Detailed Calculations:"))
        right_layout.addWidget(self.results_display)

    def run_calculation(self):
        """Run the pump design calculation."""
        try:
            # Get input values
            flow_rate = float(self.input_flow.text())
            head = float(self.input_head.text())
            speed = float(self.input_speed.text())
            stages = int(self.input_stages.text())
            hub_dia = float(self.input_hub_dia.text())

            # Import calculation classes
            from ..calculations.pump_calcs import CentrifugalPump, Impeller

            # Create pump and impeller objects
            self.pump = CentrifugalPump(flow_rate, head, speed, stages, hub_dia)
            self.impeller = Impeller(self.pump)

            # Calculate dimensions and angles
            self.impeller.calculate_main_dimensions()
            self.impeller.calculate_blade_angles()

            # Update results display
            self.update_results_display()

        except Exception as e:
            self.results_summary.setText(f"Error: {str(e)}")
            self.results_display.setText("")

    def update_results_display(self):
        """Update the results display with calculation results."""
        if not self.pump or not self.impeller:
            return

        # Summary results
        summary = f"""Pump Design Results:

Flow Rate: {self.pump.Q_m3h:.1f} m³/h
Head: {self.pump.H_total:.1f} m
Speed: {self.pump.n_rpm:.0f} rpm
Specific Speed: {self.impeller.dimensions['nq']:.1f}

Impeller Dimensions:
- Inlet Diameter: {self.impeller.dimensions['d1']:.1f} mm
- Outlet Diameter: {self.impeller.dimensions['d2']:.1f} mm
- Inlet Width: {self.impeller.dimensions['b1']:.1f} mm
- Outlet Width: {self.impeller.dimensions['b2']:.1f} mm

Blade Angles:
- Inlet (β1): {self.impeller.velocity_triangle['beta1']:.1f}°
- Outlet (β2): {self.impeller.velocity_triangle['beta2']:.1f}°
"""

        self.results_summary.setText(summary)

        # Detailed calculations
        details = f"""Detailed Calculations:

Pump Parameters:
- Flow Rate: {self.pump.Q_m3h:.3f} m³/h ({self.pump.Q_m3s:.6f} m³/s)
- Total Head: {self.pump.H_total:.3f} m
- Head per Stage: {self.pump.H:.3f} m
- Speed: {self.pump.n_rpm:.1f} rpm
- Stages: {self.pump.stages}
- Hub Diameter: {self.pump.hub_dia_mm:.1f} mm

Specific Speed Calculation:
- nq = n × √Q / H^0.75
- nq = {self.pump.n_rpm:.1f} × √{self.pump.Q_m3s:.6f} / {self.pump.H:.3f}^0.75
- nq = {self.impeller.dimensions['nq']:.3f}

Impeller Inlet Design:
- Suction Diameter (ds): {self.impeller.ds_mm:.1f} mm
- Inlet Diameter (d1): {self.impeller.dimensions['d1']:.1f} mm
- Inlet Width (b1): {self.impeller.dimensions['b1']:.1f} mm

Impeller Outlet Design:
- Outlet Diameter (d2): {self.impeller.dimensions['d2']:.1f} mm
- Outlet Width (b2): {self.impeller.dimensions['b2']:.1f} mm
- Tip Speed (u2): {self.impeller.u2:.1f} m/s

Velocity Triangle:
- Inlet Angle (β1): {self.impeller.velocity_triangle['beta1']:.1f}°
- Outlet Angle (β2): {self.impeller.velocity_triangle['beta2']:.1f}°
- Number of Blades: {self.impeller.velocity_triangle['Z']}
"""

        self.results_display.setText(details)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())