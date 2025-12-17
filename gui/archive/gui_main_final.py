import sys
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QTabWidget, QFormLayout, QGroupBox, QTextEdit)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# Import backend modules
from Pump import CentrifugalPump, Impeller
from DesignValidation import DesignValidator
from PerformanceAnalysis import PerformanceAnalysis
from CFDExport import CFDExporter
from ManufacturingDrawing import ManufacturingDrawing
from Optimization import PumpOptimizer

class MainApplication(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Centrifugal Pump Design Suite")
        self.setGeometry(100, 100, 1600, 900)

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
        self.create_performance_tab()
        self.create_validation_tab()
        self.create_cfd_manufacturing_tab()
        self.create_optimization_tab()

    def create_design_tab(self):
        tab = QWidget()
        main_layout = QHBoxLayout(tab) # Main layout for the tab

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
        self.output_d2 = QLabel("N/A")
        self.output_b2 = QLabel("N/A")

        results_layout.addRow("Specific Speed (nq):", self.output_nq)
        results_layout.addRow("Outlet Diameter d2 (mm):", self.output_d2)
        results_layout.addRow("Outlet Width b2 (mm):", self.output_b2)
        results_group.setLayout(results_layout)
        input_layout.addWidget(results_group)

        input_layout.addStretch()
        main_layout.addWidget(input_panel)

        # Right panel for plots
        plot_panel = QWidget()
        plot_layout = QVBoxLayout(plot_panel)
        self.meridional_canvas = FigureCanvas(Figure(figsize=(5, 5)))
        plot_layout.addWidget(self.meridional_canvas)
        main_layout.addWidget(plot_panel)

        self.tabs.addTab(tab, "Design & Library")

    def run_calculations(self):
        try:
            Q = float(self.input_Q.text())
            H = float(self.input_H.text())
            n = float(self.input_n.text())
            stages = int(self.input_stages.text())
            hub_dia = float(self.input_hub_dia.text())

            self.pump = CentrifugalPump(Q, H, n, stages=stages, hub_dia_mm=hub_dia)
            self.impeller = Impeller(self.pump)
            self.impeller.calculate_main_dimensions()
            self.impeller.calculate_blade_angles()
            self.impeller.generate_meridional_contour()

            # Update results
            self.output_nq.setText(f"{self.pump.nq:.2f}")
            self.output_d2.setText(f"{self.impeller.dimensions['d2']*1000:.2f}")
            self.output_b2.setText(f"{self.impeller.dimensions['b2']*1000:.2f}")

            # Plot meridional view
            self.plot_meridional_view()

        except ValueError as e:
            print(f"Error: Invalid input - {e}")
        except Exception as e:
            print(f"An error occurred: {e}")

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
        self.hq_canvas = FigureCanvas(Figure(figsize=(5, 4)))
        self.eff_canvas = FigureCanvas(Figure(figsize=(5, 4)))
        self.pow_canvas = FigureCanvas(Figure(figsize=(5, 4)))
        self.npsh_canvas = FigureCanvas(Figure(figsize=(5, 4)))
        
        plot_grid = QWidget()
        grid = QVBoxLayout(plot_grid) # Simple vertical layout for now
        grid.addWidget(self.hq_canvas)
        grid.addWidget(self.eff_canvas)
        grid.addWidget(self.pow_canvas)
        grid.addWidget(self.npsh_canvas)

        plot_layout.addWidget(plot_grid)
        main_layout.addWidget(plot_panel)

        self.tabs.addTab(tab, "Performance")

    def run_performance_analysis(self):
        if not self.impeller:
            # You might want to show a message box here
            print("Calculate a design first.")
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
            print(f"Error during performance analysis: {e}")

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