    import sys
    import math
    import os
    from materials import MATERIALS
    from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                                QHBoxLayout, QLabel, QLineEdit, QPushButton,
                                QTabWidget, QFormLayout, QGroupBox, QScrollArea, QTextEdit, QComboBox)
    from PySide6.QtCore import Qt, QTimer
    from unit_conversions import UnitConverter, unit_converter
    try:
        from scipy.optimize import minimize
        SCIPY_AVAILABLE = True
    except ImportError:
        SCIPY_AVAILABLE = False
    import numpy as np
    from datetime import datetime
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        DOCX_AVAILABLE = True
    except ImportError:
        DOCX_AVAILABLE = False
    try:
        import pyvista as pv
        from pyvistaqt import QtInteractor
        PYVISTA_AVAILABLE = True
    except ImportError:
        PYVISTA_AVAILABLE = False
    try:
        import qdarktheme
        QDARKTHEME_AVAILABLE = True
    except ImportError:
        QDARKTHEME_AVAILABLE = False
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
    from matplotlib.figure import Figure
    from matplotlib.ticker import MultipleLocator
    import matplotlib.pyplot as plt

    if QDARKTHEME_AVAILABLE:
        plt.style.use('dark_background')


    from Pump import CentrifugalPump, Impeller, Diffuser, Volute
    from BladeDesign import BladeDesign
    from PerformanceAnalysis import PerformanceAnalysis
    from Optimization import PumpOptimizer
    from ManufacturingDrawing import ManufacturingDrawing
    from DesignValidation import DesignValidator
    from DesignLibrary import DesignLibrary
    from CFDExport import CFDExporter

    class MplCanvas(FigureCanvas):
        def __init__(self, parent=None, width=5, height=4, dpi=100, projection=None):
            self.fig = Figure(figsize=(width, height), dpi=dpi)
            if projection == '3d' and not PYVISTA_AVAILABLE: # Fallback for Matplotlib 3D if PyVista not available
                self.axes = self.fig.add_subplot(111, projection='3d')
            else:
                self.axes = self.fig.add_subplot(111)
            super().__init__(self.fig)

    if PYVISTA_AVAILABLE:
        class PyVistaWidget(QtInteractor):
            def __init__(self, parent=None):
                super().__init__(parent)
                self.plotter.show_grid()
                self.plotter.camera_position = 'iso'
                self.add_text("3D Blade View (PyVista)", font_size=10, position='upper_left')
    else:
        class PyVistaWidget(QWidget):
            def __init__(self, parent=None):
                super().__init__(parent)
                layout = QVBoxLayout(self)
                message = QLabel("PyVista not available. Please install 'pyvista' and 'pyvistaqt' for interactive 3D view.")
                message.setAlignment(Qt.AlignCenter)
                layout.addWidget(message)

    class PumpDesignApp(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Centrifugal Pump Design Tool - Complete Workflow")
            self.setGeometry(100, 100, 1400, 900)
            
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            main_layout = QHBoxLayout(central_widget)
            
            # Left Panel
            left_panel = QWidget()
            left_layout = QVBoxLayout(left_panel)
            left_panel.setFixedWidth(320)
            
            # Operating Conditions
            input_group = QGroupBox("Operating Conditions")
            input_form = QFormLayout()
            
            self.unit_system_selector = QComboBox()
            self.unit_system_selector.addItems(["Metric", "Imperial"])
            self.unit_system_selector.currentTextChanged.connect(self.on_unit_system_changed)
            input_form.addRow("Unit System:", self.unit_system_selector)
            
            self.input_Q = QLineEdit("100")
            self.input_H = QLineEdit("50")
            self.input_n = QLineEdit("2900")
            self.input_stages = QLineEdit("1")
            self.input_dh = QLineEdit("0")
            self.input_axial_mm = QLineEdit("")
            self.input_z_ratio = QLineEdit("0.4")
            
            self.label_Q = QLabel("Flow Rate (m³/h):")
            input_form.addRow(self.label_Q, self.input_Q)
            self.label_H = QLabel("Head (m):")
            input_form.addRow(self.label_H, self.input_H)
            self.label_n = QLabel("Speed (rpm):")
            input_form.addRow(self.label_n, self.input_n)
            input_form.addRow("Stages:", self.input_stages)
            self.label_dh = QLabel("Hub Dia (mm):")
            input_form.addRow(self.label_dh, self.input_dh)
            self.label_axial_length = QLabel("Axial Length (mm):")
            input_form.addRow(self.label_axial_length, self.input_axial_mm)
            self.label_length_ratio = QLabel("Length Ratio (L/d2):")
            input_form.addRow(self.label_length_ratio, self.input_z_ratio)
            input_group.setLayout(input_form)
            left_layout.addWidget(input_group)
            
            # Material & Manufacturing
            mat_mfg_group = QGroupBox("Material & Manufacturing")
            mat_mfg_form = QFormLayout()
            self.input_material = QComboBox()
            self.input_material.addItems(MATERIALS.keys())
            self.input_n_blades = QLineEdit("6")
            self.input_t_inlet = QLineEdit("3.0")
            self.input_t_outlet = QLineEdit("2.0")
            self.input_splitters = QLineEdit("0")
            mat_mfg_form.addRow("Impeller Material:", self.input_material)
            mat_mfg_form.addRow("Number of Blades:", self.input_n_blades)
            mat_mfg_form.addRow("Inlet Thickness (mm):", self.input_t_inlet)
            mat_mfg_form.addRow("Outlet Thickness (mm):", self.input_t_outlet)
            mat_mfg_form.addRow("Splitter Blades:", self.input_splitters)
            mat_mfg_group.setLayout(mat_mfg_form)
            left_layout.addWidget(mat_mfg_group)
            

                    
            # System & NPSH Parameters - REMOVED as per request
            # Diffuser & Volute Parameters - REMOVED as per request
            
            # Bezier Controls
            bezier_group = QGroupBox("Bezier Controls (Drag points on plot)")
            bezier_form = QFormLayout()
            self.input_hub_p1_z = QLineEdit("0.3")
            self.input_hub_p1_r = QLineEdit("0.0")
            self.input_hub_p2_z = QLineEdit("1.0")
            self.input_hub_p2_r = QLineEdit("0.6")
            self.input_shroud_p1_z = QLineEdit("0.36")
            self.input_shroud_p1_r = QLineEdit("0.0")
            self.input_shroud_p2_z = QLineEdit("0.95")
            self.input_shroud_p2_r = QLineEdit("0.6")
            for inp in [self.input_hub_p1_z, self.input_hub_p1_r, self.input_hub_p2_z, self.input_hub_p2_r,
                        self.input_shroud_p1_z, self.input_shroud_p1_r, self.input_shroud_p2_z, self.input_shroud_p2_r]:
                inp.textChanged.connect(lambda: self.run_calculation() if self.impeller else None)
            bezier_form.addRow("Hub P1 Z:", self.input_hub_p1_z)
            bezier_form.addRow("Hub P1 R:", self.input_hub_p1_r)
            bezier_form.addRow("Hub P2 Z:", self.input_hub_p2_z)
            bezier_form.addRow("Hub P2 R:", self.input_hub_p2_r)
            bezier_form.addRow("Shroud P1 Z:", self.input_shroud_p1_z)
            bezier_form.addRow("Shroud P1 R:", self.input_shroud_p1_r)
            bezier_form.addRow("Shroud P2 Z:", self.input_shroud_p2_z)
            bezier_form.addRow("Shroud P2 R:", self.input_shroud_p2_r)
            bezier_group.setLayout(bezier_form)
            left_layout.addWidget(bezier_group)
            
            # Buttons
            self.btn_calc = QPushButton("Calculate Design")
            self.btn_calc.clicked.connect(self.run_calculation)
            self.btn_calc.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
            left_layout.addWidget(self.btn_calc)
            
            self.btn_blade = QPushButton("Generate Blade Geometry")
            self.btn_blade.clicked.connect(self.generate_blade_geometry)
            self.btn_blade.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 10px;")
            left_layout.addWidget(self.btn_blade)
            
            self.btn_export = QPushButton("Export Coordinates")
            self.btn_export.clicked.connect(self.export_data)
            self.btn_export.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold; padding: 10px;")
            left_layout.addWidget(self.btn_export)
            
            # Results
            self.results_label = QLabel("Click Calculate to start...")
            self.results_label.setAlignment(Qt.AlignmentFlag.AlignTop)
            self.results_label.setWordWrap(True)
            scroll = QScrollArea()
            scroll.setWidget(self.results_label)
            scroll.setWidgetResizable(True)
            left_layout.addWidget(scroll)
            
            main_layout.addWidget(left_panel)
            
            # Right Panel - Tabs
            self.tabs = QTabWidget()
            
            # Tab 1: Meridional
            self.tab_meridional = QWidget()
            self.layout_meridional = QVBoxLayout(self.tab_meridional)
            self.canvas_meridional = MplCanvas(self, width=6, height=6, dpi=100)
            self.toolbar_meridional = NavigationToolbar(self.canvas_meridional, self)
            self.layout_meridional.addWidget(self.toolbar_meridional)
            self.layout_meridional.addWidget(self.canvas_meridional)
            self.tabs.addTab(self.tab_meridional, "Meridional View")
            
            # Tab 2: Velocity Triangles
            self.tab_velocity = QWidget()
            self.layout_velocity = QVBoxLayout(self.tab_velocity)
            self.canvas_velocity = MplCanvas(self, width=6, height=5, dpi=100)
            self.layout_velocity.addWidget(self.canvas_velocity)
            self.tabs.addTab(self.tab_velocity, "Velocity Triangles")
            
            # Tab 3: Blade Profile
            self.tab_blade = QWidget()
            self.layout_blade = QVBoxLayout(self.tab_blade)
            self.canvas_blade = MplCanvas(self, width=6, height=5, dpi=100)
            self.layout_blade.addWidget(self.canvas_blade)
            self.tabs.addTab(self.tab_blade, "Blade Profile")
            
            # Tab 4: 3D View
            self.tab_3d = QWidget()
            self.layout_3d = QVBoxLayout(self.tab_3d)
            self.canvas_3d = PyVistaWidget(self) # Replaced MplCanvas with PyVistaWidget
            self.layout_3d.addWidget(self.canvas_3d)
            self.tabs.addTab(self.tab_3d, "3D Blade View")
            
            # Tab 5: Calculations
            self.tab_calc = QWidget()
            self.layout_calc = QVBoxLayout(self.tab_calc)
            self.calc_text = QTextEdit()
            self.calc_text.setReadOnly(True)
            self.calc_text.setFontFamily("Courier New")
            self.btn_export_calc = QPushButton("Export Calculation Sheet")
            self.btn_export_calc.clicked.connect(self.export_calculations)
            self.btn_export_calc.setStyleSheet("background-color: #9C27B0; color: white; font-weight: bold; padding: 8px;")
            self.layout_calc.addWidget(self.calc_text)
            self.layout_calc.addWidget(self.btn_export_calc)
            self.tabs.addTab(self.tab_calc, "Calculations")
            
            # Tab 6: Performance
            self.tab_performance = QWidget()
            self.layout_performance = QVBoxLayout(self.tab_performance)
            self.canvas_performance = MplCanvas(self, width=8, height=6, dpi=100)
            self.layout_performance.addWidget(self.canvas_performance)
            self.tabs.addTab(self.tab_performance, "Performance")
            
            # Tab 7: Optimization
            self.tab_optimization = QWidget()
            self.layout_optimization = QVBoxLayout(self.tab_optimization)
            
            # Optimization controls
            opt_controls = QHBoxLayout()
            self.btn_optimize = QPushButton("Optimize for Efficiency")
            self.btn_optimize.clicked.connect(self.run_optimization)
            self.btn_optimize.setStyleSheet("background-color: #E91E63; color: white; font-weight: bold; padding: 10px;")
            
            self.btn_multi_opt = QPushButton("Multi-Objective Optimize")
            self.btn_multi_opt.clicked.connect(self.run_multi_optimization)
            self.btn_multi_opt.setStyleSheet("background-color: #673AB7; color: white; font-weight: bold; padding: 10px;")
            
            self.btn_apply_optimal = QPushButton("Apply Optimal Design")
            self.btn_apply_optimal.clicked.connect(self.apply_optimal_design)
            self.btn_apply_optimal.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
            
            opt_controls.addWidget(self.btn_optimize)
            opt_controls.addWidget(self.btn_multi_opt)
            opt_controls.addWidget(self.btn_apply_optimal)
            
            self.layout_optimization.addLayout(opt_controls)
            
            # Optimization results
            self.opt_results = QTextEdit()
            self.opt_results.setReadOnly(True)
            self.opt_results.setFontFamily("Courier New")
            self.opt_results.setMaximumHeight(200)
            self.layout_optimization.addWidget(self.opt_results)
            
            # Optimization plots
            self.canvas_optimization = MplCanvas(self, width=8, height=5, dpi=100)
            self.layout_optimization.addWidget(self.canvas_optimization)
            
            self.tabs.addTab(self.tab_optimization, "Optimization")
            
            # Tab 8: Export & Documentation
            self.tab_export = QWidget()
            self.layout_export = QVBoxLayout(self.tab_export)
            
            # Coordinate Export
            coord_group = QGroupBox("Coordinate Export (CSV)")
            coord_layout = QVBoxLayout()
            coord_buttons = QHBoxLayout()
            
            self.btn_export_csv = QPushButton("Export All Coordinates (CSV)")
            self.btn_export_csv.clicked.connect(self.export_coordinates_csv)
            self.btn_export_csv.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
            coord_buttons.addWidget(self.btn_export_csv)
            
            coord_layout.addLayout(coord_buttons)
            self.coord_results = QTextEdit()
            self.coord_results.setReadOnly(True)
            self.coord_results.setFontFamily("Courier New")
            self.coord_results.setMaximumHeight(120)
            coord_layout.addWidget(self.coord_results)
            coord_group.setLayout(coord_layout)
            
            # CAD Export
            cad_group = QGroupBox("CAD Export")
            cad_layout = QVBoxLayout()
            cad_buttons = QHBoxLayout()
            
            self.btn_export_dxf = QPushButton("Export DXF (2D Curves)")
            self.btn_export_dxf.clicked.connect(self.export_dxf)
            self.btn_export_dxf.setStyleSheet("background-color: #795548; color: white; font-weight: bold; padding: 10px;")
            cad_buttons.addWidget(self.btn_export_dxf)

            self.btn_export_step = QPushButton("Export STEP (3D)")
            self.btn_export_step.setStyleSheet("background-color: #00BCD4; color: white; font-weight: bold; padding: 10px;")
            self.btn_export_step.clicked.connect(self.export_step)
            cad_buttons.addWidget(self.btn_export_step)
            
            cad_layout.addLayout(cad_buttons)
            self.cad_results = QTextEdit()
            self.cad_results.setReadOnly(True)
            self.cad_results.setFontFamily("Courier New")
            self.cad_results.setMaximumHeight(120)
            cad_layout.addWidget(self.cad_results)
            cad_group.setLayout(cad_layout)
            
            # Technical Drawing Export
            drawing_group = QGroupBox("Technical Documentation")
            drawing_layout = QVBoxLayout()
            drawing_buttons = QHBoxLayout()
            
            self.btn_export_drawing = QPushButton("Generate Technical Drawing (PDF)")
            self.btn_export_drawing.clicked.connect(self.export_technical_drawing)
            self.btn_export_drawing.setStyleSheet("background-color: #3F51B5; color: white; font-weight: bold; padding: 10px;")
            drawing_buttons.addWidget(self.btn_export_drawing)
            
            drawing_layout.addLayout(drawing_buttons)
            self.drawing_results = QTextEdit()
            self.drawing_results.setReadOnly(True)
            self.drawing_results.setFontFamily("Courier New")
            self.drawing_results.setMaximumHeight(120)
            drawing_layout.addWidget(self.drawing_results)
            drawing_group.setLayout(drawing_layout)
            
            self.layout_export.addWidget(coord_group)
            self.layout_export.addWidget(cad_group)
            self.layout_export.addWidget(drawing_group)
            
            # Info text
            info_label = QLabel("<b>Export Formats:</b><br>"
                            "• <b>CSV</b>: Hub/shroud curves, blade coordinates (import into any CAD)<br>"
                            "• <b>DXF</b>: 2D meridional curves (AutoCAD, SolidWorks compatible)<br>"
                            "• <b>PDF</b>: Technical drawing with dimensions and specifications")
            info_label.setWordWrap(True)
            info_label.setStyleSheet("padding: 10px; background-color: #E3F2FD; border-radius: 5px;")
            self.layout_export.addWidget(info_label)
            
            self.layout_export.addStretch()
            
            self.tabs.addTab(self.tab_export, "Export")
            
            # Tab 9: Validation & Library
            self.tab_validation = QWidget()
            self.layout_validation = QVBoxLayout(self.tab_validation)
            
            # Validation section
            validation_group = QGroupBox("Design Validation")
            validation_layout = QVBoxLayout()
            
            self.btn_validate = QPushButton("Validate Design")
            self.btn_validate.clicked.connect(self.validate_design)
            self.btn_validate.setStyleSheet("background-color: #F44336; color: white; font-weight: bold; padding: 10px;")
            validation_layout.addWidget(self.btn_validate)
            
            self.validation_results = QTextEdit()
            self.validation_results.setReadOnly(True)
            self.validation_results.setFontFamily("Courier New")
            self.validation_results.setMaximumHeight(250)
            validation_layout.addWidget(self.validation_results)
            validation_group.setLayout(validation_layout)
            
            # Design Library section
            library_group = QGroupBox("Design Library")
            library_layout = QVBoxLayout()
            
            library_buttons = QHBoxLayout()
            self.btn_save_design = QPushButton("Save Design")
            self.btn_save_design.clicked.connect(self.save_design)
            self.btn_save_design.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
            
            self.btn_load_design = QPushButton("Load Design")
            self.btn_load_design.clicked.connect(self.load_design)
            self.btn_load_design.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 8px;")
            
            self.btn_list_designs = QPushButton("List Designs")
            self.btn_list_designs.clicked.connect(self.list_designs)
            self.btn_list_designs.setStyleSheet("background-color: #9C27B0; color: white; font-weight: bold; padding: 8px;")
            
            library_buttons.addWidget(self.btn_save_design)
            library_buttons.addWidget(self.btn_load_design)
            library_buttons.addWidget(self.btn_list_designs)
            library_layout.addLayout(library_buttons)
            
            self.library_results = QTextEdit()
            self.library_results.setReadOnly(True)
            self.library_results.setFontFamily("Courier New")
            self.library_results.setMaximumHeight(200)
            library_layout.addWidget(self.library_results)
            library_group.setLayout(library_layout)
            
            self.layout_validation.addWidget(validation_group)
            self.layout_validation.addWidget(library_group)
            self.layout_validation.addStretch()
            
            self.tabs.addTab(self.tab_validation, "Validation")
            
            main_layout.addWidget(self.tabs)
            
            self.pump = None
            self.impeller = None
            self.diffuser = None
            self.volute = None
            self.blade_design = None
            self.performance = None
            self.optimizer = None
            self.mfg_drawing = None
            self.validator = None
            self.design_library = DesignLibrary()
            
            # Fixed axis limits
            self.axis_limits = {
                'meridional': None,
                'velocity': None,
                'blade': None,
                '3d': None
            }
            
            # Interactive control points
            self.dragging_point = None
            self.control_points = []
            self.canvas_meridional.mpl_connect('button_press_event', self.on_press)
            self.canvas_meridional.mpl_connect('button_release_event', self.on_release)
            self.canvas_meridional.mpl_connect('motion_notify_event', self.on_motion)
            
            # Debounce timer for real-time feedback
            self.recalculation_timer = QTimer(self)
            self.recalculation_timer.setSingleShot(True)
            self.recalculation_timer.setInterval(500)  # 500 ms delay
            self.recalculation_timer.timeout.connect(self.run_calculation)

            # Connect all input widgets to the debouncer
            self.connect_inputs_to_recalculation()

        def schedule_recalculation(self):
            """Starts the debounce timer to schedule a recalculation."""
            if self.impeller:  # Only auto-recalculate after the first manual calculation
                self.recalculation_timer.start()

        def connect_inputs_to_recalculation(self):
            """Connects all relevant input widgets to the recalculation scheduler."""
            # List of all QLineEdit widgets
            line_edits = [
                self.input_Q, self.input_H, self.input_n, self.input_stages, self.input_dh,
                self.input_axial_mm, self.input_z_ratio, self.input_n_blades, self.input_t_inlet,
                self.input_t_outlet, self.input_splitters, self.input_hub_p1_z, self.input_hub_p1_r,
                self.input_hub_p2_z, self.input_hub_p2_r, self.input_shroud_p1_z,
                self.input_shroud_p1_r, self.input_shroud_p2_z, self.input_shroud_p2_r
            ]

            for line_edit in line_edits:
                # Disconnect any previous connections to be safe, then reconnect
                try:
                    line_edit.textChanged.disconnect()
                except (TypeError, RuntimeError):
                    pass # No connections to disconnect
                line_edit.textChanged.connect(self.schedule_recalculation)

            # Connect QComboBox
            try:
                self.input_material.currentTextChanged.disconnect()
            except (TypeError, RuntimeError):
                pass
            self.input_material.currentTextChanged.connect(self.schedule_recalculation)
            
        def on_unit_system_changed(self, text):
            """Handle unit system change."""
            # For now, just log the change or show a message.
            # Full unit conversion logic would go here.
            print(f"Unit system changed to: {text}")
            if text == "Imperial":
                self.label_Q.setText("Flow Rate (gpm):")
                self.label_H.setText("Head (ft):")
                self.label_dh.setText("Hub Dia (in):")
                self.label_axial_length.setText("Axial Length (in):")
            else:
                self.label_Q.setText("Flow Rate (m³/h):")
                self.label_H.setText("Head (m):")
                self.label_dh.setText("Hub Dia (mm):")
                self.label_axial_length.setText("Axial Length (mm):")

        def run_calculation(self):
            try:
                Q_val = float(self.input_Q.text())
                H_val = float(self.input_H.text())
                n_val = float(self.input_n.text())
                stages_val = int(self.input_stages.text())
                dh_val = float(self.input_dh.text())
                
                self.pump = CentrifugalPump(Q_val, H_val, n_val, stages=stages_val, hub_dia_mm=dh_val)
                self.impeller = Impeller(self.pump)
                self.impeller.calculate_main_dimensions()
                self.impeller.calculate_blade_angles()
                
                # Update blade count
                self.impeller.velocity_triangle['Z'] = int(self.input_n_blades.text())
                
                axial_mm = self.input_axial_mm.text().strip()
                z_ratio = self.input_z_ratio.text().strip()
                hub_p1 = (float(self.input_hub_p1_z.text()), float(self.input_hub_p1_r.text()))
                hub_p2 = (float(self.input_hub_p2_z.text()), float(self.input_hub_p2_r.text()))
                shroud_p1 = (float(self.input_shroud_p1_z.text()), float(self.input_shroud_p1_r.text()))
                shroud_p2 = (float(self.input_shroud_p2_z.text()), float(self.input_shroud_p2_r.text()))
                
                # Retrieve NPSHa parameters (Defaults)
                patm_val = 101325.0
                tfluid_val = 20.0
                hs_val = 0.0
                piped_m = 0.1
                pipel_m = 5.0
                pipek_val = 2.0
                piperoughness_m = 0.000045

                # Retrieve Diffuser and Volute parameters (Defaults)
                d3_d2_ratio_val = 1.08
                b3_b2_ratio_val = 1.05
                k_volute_val = 0.35
                
                if axial_mm:
                    self.impeller.generate_meridional_contour_independent(axial_length=float(axial_mm)/1000.0, 
                        hub_p1=hub_p1, hub_p2=hub_p2, shroud_p1=shroud_p1, shroud_p2=shroud_p2)
                elif z_ratio:
                    self.impeller.generate_meridional_contour_independent(axial_length_ratio=float(z_ratio), 
                        hub_p1=hub_p1, hub_p2=hub_p2, shroud_p1=shroud_p1, shroud_p2=shroud_p2)
                else:
                    self.impeller.generate_meridional_contour_independent(hub_p1=hub_p1, hub_p2=hub_p2, 
                        shroud_p1=shroud_p1, shroud_p2=shroud_p2)
                
                self.diffuser = Diffuser(self.impeller, d3_d2_ratio=d3_d2_ratio_val, b3_b2_ratio=b3_b2_ratio_val)
                self.diffuser.calculate_dimensions()
                self.diffuser.generate_contour() # Generate contour after dimensions calculated

                self.volute = Volute(self.diffuser, k_volute=k_volute_val)
                self.volute.calculate_dimensions()
                self.volute.generate_contour() # Generate contour after dimensions calculated
                
                report_text = f"<b>Design Point:</b><br>Q={Q_val} m³/h, H={H_val} m (Total), n={n_val} rpm<br>"
                report_text += f"Stages: {stages_val}, Head/Stage: {self.pump.H_stage:.2f} m<br>"
                report_text += f"Specific Speed (nq): {self.impeller.dimensions['nq']:.2f}<br>"
                report_text += f"Impeller Material: {self.input_material.currentText()}<br><br>"
                report_text += "<b>Impeller:</b><br>"
                report_text += f"d1: {self.impeller.dimensions['d1']*1000:.1f} mm<br>"
                report_text += f"d2: {self.impeller.dimensions['d2']*1000:.1f} mm<br>"
                report_text += f"b2: {self.impeller.dimensions['b2']*1000:.1f} mm<br>"
                report_text += f"β1: {self.impeller.velocity_triangle['beta1']:.1f}°<br>"
                report_text += f"β2: {self.impeller.velocity_triangle['beta2']:.1f}°<br>"
                report_text += f"Z: {self.impeller.velocity_triangle['Z']}<br><br>"
                report_text += "<b>Diffuser:</b><br>"
                report_text += f"d3: {self.diffuser.dimensions['d3']*1000:.1f} mm<br>"
                report_text += f"d4: {self.diffuser.dimensions['d4']*1000:.1f} mm<br><br>"
                report_text += "<b>Volute:</b><br>"
                report_text += f"Base: {self.volute.dimensions['d_base']*1000:.1f} mm<br>"
                report_text += f"Throat: {self.volute.dimensions['d_throat']*1000:.1f} mm<br>"
                
                self.results_label.setText(report_text)
                self.update_meridional_plot()
                self.update_velocity_plot()
                self.update_calculations()
                self.update_performance_analysis(
                    P_atm=patm_val, T_fluid_celsius=tfluid_val, h_s=hs_val,
                    pipe_d=piped_m, pipe_L=pipel_m, pipe_K=pipek_val, roughness_m=piperoughness_m
                )
                
            except Exception as e:
                self.results_label.setText(f"<font color='red'>Error: {str(e)}</font>")
                print(e)

        def generate_blade_geometry(self):
            if not self.impeller:
                self.results_label.setText("<font color='red'>Run calculation first!</font>")
                return
            
            try:
                self.blade_design = BladeDesign(self.impeller)
                self.blade_design.calculate_blade_angles_distribution()
                self.blade_design.calculate_wrap_angle()
                self.blade_design.calculate_blade_thickness(
                    float(self.input_t_inlet.text()),
                    float(self.input_t_outlet.text())
                )
                self.blade_design.calculate_blade_loading()
                self.blade_design.generate_blade_camber_line()
                self.blade_design.generate_blade_surface()
                
                self.update_blade_plot()
                self.update_3d_plot()
                self.update_calculations()
                self.update_performance_analysis()
                
                report = self.results_label.text()
                report += "<br><b>Blade Design:</b><br>"
                report += f"Wrap Angle: {self.blade_design.blade_data['wrap_angle']:.1f}°<br>"
                report += f"Loading: {self.blade_design.blade_data['blade_loading']:.3f}<br>"
                report += f"Diffusion Factor: {self.blade_design.blade_data['diffusion_factor']:.3f}<br>"
                self.results_label.setText(report)
                
            except Exception as e:
                self.results_label.setText(f"<font color='red'>Blade Error: {str(e)}</font>")
                print(e)

        def export_data(self):
            if self.blade_design:
                filename = self.blade_design.export_blade_coordinates()
                self.results_label.setText(self.results_label.text() + f"<br><font color='green'>Exported to {filename}</font>")

        def update_meridional_plot(self):
            self.canvas_meridional.axes.cla()
            ax = self.canvas_meridional.axes
            ax.plot(self.impeller.hub_curve[:,0]*1000, self.impeller.hub_curve[:,1]*1000, 'b-', label='Hub', linewidth=2)
            ax.plot(self.impeller.shroud_curve[:,0]*1000, self.impeller.shroud_curve[:,1]*1000, 'g-', label='Shroud', linewidth=2)
            p_hub = self.impeller.P_hub * 1000
            p_shroud = self.impeller.P_shroud * 1000
            ax.plot([p_hub[0,0], p_shroud[0,0]], [p_hub[0,1], p_shroud[0,1]], 'k--', label='Inlet')
            ax.plot([p_hub[-1,0], p_shroud[-1,0]], [p_hub[-1,1], p_shroud[-1,1]], 'r--', label='Outlet')
            
            # Plot Diffuser contour
            if self.diffuser and self.diffuser.contour:
                ax.plot(self.diffuser.contour['hub'][:,0]*1000, self.diffuser.contour['hub'][:,1]*1000, 'c-', linewidth=2, label='Diffuser Hub')
                ax.plot(self.diffuser.contour['shroud'][:,0]*1000, self.diffuser.contour['shroud'][:,1]*1000, 'm-', linewidth=2, label='Diffuser Shroud')

            # Plot Volute contour
            if self.volute and self.volute.contour is not None:
                ax.plot(self.volute.contour[:,0]*1000, self.volute.contour[:,1]*1000, 'k-', linewidth=1.5, label='Volute')
            
            # Draw Bezier control points
            self.control_points = []
            for i, pt in enumerate([p_hub[1], p_hub[2]]):
                point, = ax.plot(pt[0], pt[1], 'ro', markersize=8, picker=5)
                self.control_points.append(point)
            for i, pt in enumerate([p_shroud[1], p_shroud[2]]):
                point, = ax.plot(pt[0], pt[1], 'gs', markersize=8, picker=5)
                self.control_points.append(point)
            ax.plot([p_hub[0,0], p_hub[1,0], p_hub[2,0], p_hub[3,0]], 
                    [p_hub[0,1], p_hub[1,1], p_hub[2,1], p_hub[3,1]], 'r--', alpha=0.3, linewidth=1, label='Hub CP')
            ax.plot([p_shroud[0,0], p_shroud[1,0], p_shroud[2,0], p_shroud[3,0]], 
                    [p_shroud[0,1], p_shroud[1,1], p_shroud[2,1], p_shroud[3,1]], 'g--', alpha=0.3, linewidth=1, label='Shroud CP')
            
            # Dimension annotations
            d1 = self.impeller.dimensions['d1'] * 1000
            d2 = self.impeller.dimensions['d2'] * 1000
            b2 = self.impeller.dimensions['b2'] * 1000
            dh = self.pump.hub_dia_m * 1000
            
            ax.annotate('', xy=(p_shroud[0,0], d1/2), xytext=(p_shroud[0,0], 0),
                    arrowprops=dict(arrowstyle='<->', color='red', lw=1.5))
            ax.text(p_shroud[0,0]+2, d1/4, f'd1={d1:.1f}', color='red', fontsize=9, weight='bold')
            
            ax.annotate('', xy=(p_shroud[-1,0], d2/2), xytext=(p_shroud[-1,0], 0),
                    arrowprops=dict(arrowstyle='<->', color='blue', lw=1.5))
            ax.text(p_shroud[-1,0]+2, d2/4, f'd2={d2:.1f}', color='blue', fontsize=9, weight='bold')
            
            ax.annotate('', xy=(p_hub[-1,0], p_hub[-1,1]), xytext=(p_shroud[-1,0], p_shroud[-1,1]),
                    arrowprops=dict(arrowstyle='<->', color='green', lw=1.5))
            ax.text(p_hub[-1,0]-8, (p_hub[-1,1]+p_shroud[-1,1])/2, f'b2={b2:.1f}', color='green', fontsize=9, weight='bold')
            
            if dh > 0:
                ax.plot([p_hub[0,0]-5, p_hub[0,0]+5], [dh/2, dh/2], 'k-', linewidth=1.5)
                ax.text(p_hub[0,0]+2, dh/2+2, f'dh={dh:.1f}', color='black', fontsize=9, weight='bold')

            # Diffuser and Volute dimensions
            if self.diffuser and self.diffuser.dimensions:
                d3 = self.diffuser.dimensions['d3'] * 1000
                d4 = self.diffuser.dimensions['d4'] * 1000
                
                # Simplified drawing of d3 and d4 for visibility
                diffuser_start_z = self.impeller.P_shroud[-1, 0] * 1000
                diffuser_end_z = self.diffuser.contour['shroud'][-1,0] * 1000
                
                ax.annotate('', xy=(diffuser_start_z, d3/2), xytext=(diffuser_start_z - 5, d3/2),
                            arrowprops=dict(arrowstyle='<->', color='orange', lw=1.5))
                ax.text(diffuser_start_z - 10, d3/4, f'd3={d3:.1f}', color='orange', fontsize=9, weight='bold')

                ax.annotate('', xy=(diffuser_end_z, d4/2), xytext=(diffuser_end_z + 5, d4/2),
                            arrowprops=dict(arrowstyle='<->', color='brown', lw=1.5))
                ax.text(diffuser_end_z + 10, d4/4, f'd4={d4:.1f}', color='brown', fontsize=9, weight='bold')


            if self.volute and self.volute.dimensions:
                d_throat = self.volute.dimensions['d_throat'] * 1000
                # Assuming volute starts around d4, drawing d_throat annotation
                volute_approx_z = self.volute.contour[0,0]*1000 + 5 # Small offset
                ax.annotate('', xy=(volute_approx_z, d_throat/2), xytext=(volute_approx_z + 5, d_throat/2),
                            arrowprops=dict(arrowstyle='<->', color='gray', lw=1.5))
                ax.text(volute_approx_z + 10, d_throat/4, f'd_th={d_throat:.1f}', color='gray', fontsize=9, weight='bold')
            
            ax.set_xlabel('Axial z [mm]')
            ax.set_ylabel('Radial r [mm]')
            ax.set_title('Meridional View')
            ax.set_aspect('equal')
            
            if self.axis_limits['meridional'] is None:
                self.axis_limits['meridional'] = ax.axis()
            else:
                ax.axis(self.axis_limits['meridional'])
            
            ax.xaxis.set_major_locator(MultipleLocator(1))
            ax.yaxis.set_major_locator(MultipleLocator(1))
            ax.grid(True, which='both', linestyle='-', linewidth=0.5, alpha=0.3)
            ax.legend()
            self.canvas_meridional.draw()

        def update_velocity_plot(self):
            self.canvas_velocity.axes.cla()
            ax = self.canvas_velocity.axes
            vt = self.impeller.velocity_triangle
            if not vt: return
            u1, cm1, u2, cm2, cu2 = vt['u1'], vt['cm1'], vt['u2'], vt['cm2'], vt['cu2']
            ax.quiver(0, 0, u1, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u1', width=0.005)
            ax.quiver(0, 0, 0, cm1, angles='xy', scale_units='xy', scale=1, color='r', label='c1', width=0.005)
            ax.quiver(u1, 0, -u1, cm1, angles='xy', scale_units='xy', scale=1, color='g', label='w1', width=0.005)
            offset_x = u1 * 1.5
            ax.quiver(offset_x, 0, u2, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u2', width=0.005)
            ax.quiver(offset_x, 0, cu2, cm2, angles='xy', scale_units='xy', scale=1, color='r', label='c2', width=0.005)
            ax.quiver(offset_x+u2, 0, cu2-u2, cm2, angles='xy', scale_units='xy', scale=1, color='g', label='w2', width=0.005)
            
            # Velocity magnitude annotations
            c1 = math.sqrt(cm1**2)
            w1 = math.sqrt((u1-0)**2 + cm1**2)
            c2 = math.sqrt(cu2**2 + cm2**2)
            w2 = math.sqrt((cu2-u2)**2 + cm2**2)
            
            ax.text(u1/2, -1, f'{u1:.1f}', ha='center', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightblue', alpha=0.7))
            ax.text(-0.5, cm1/2, f'{c1:.1f}', ha='right', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightcoral', alpha=0.7))
            ax.text(u1/2, cm1/2, f'{w1:.1f}', ha='center', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightgreen', alpha=0.7))
            
            ax.text(offset_x+u2/2, -1, f'{u2:.1f}', ha='center', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightblue', alpha=0.7))
            ax.text(offset_x+cu2/2, cm2+0.5, f'{c2:.1f}', ha='center', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightcoral', alpha=0.7))
            ax.text(offset_x+u2+(cu2-u2)/2, cm2/2, f'{w2:.1f}', ha='center', fontsize=8, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightgreen', alpha=0.7))
            
            # Blade angle annotations
            beta1 = vt['beta1']
            beta2 = vt['beta2']
            ax.text(u1*0.7, cm1*0.3, f'β1={beta1:.1f}°', fontsize=9, weight='bold', color='darkgreen')
            ax.text(offset_x+u2*0.8, cm2*0.3, f'β2={beta2:.1f}°', fontsize=9, weight='bold', color='darkgreen')
            
            ax.set_title('Velocity Triangles')
            ax.set_xlabel('Velocity [m/s]')
            ax.grid(True, alpha=0.3)
            
            if self.axis_limits['velocity'] is None:
                ax.axis('equal')
                self.axis_limits['velocity'] = ax.axis()
            else:
                ax.axis(self.axis_limits['velocity'])
            
            self.canvas_velocity.draw()

        def update_blade_plot(self):
            self.canvas_blade.axes.cla()
            ax = self.canvas_blade.axes
            r = self.blade_design.blade_data['camber_r'] * 1000
            theta = self.blade_design.blade_data['camber_theta']
            ax.plot(theta, r, 'b-', linewidth=2, label='Blade Camber Line')
            ax.set_xlabel('Theta [rad]')
            ax.set_ylabel('Radius [mm]')
            ax.set_title('Blade Profile (Unwrapped)')
            ax.grid(True, alpha=0.3)
            ax.legend()
            
            if self.axis_limits['blade'] is None:
                self.axis_limits['blade'] = ax.axis()
            else:
                ax.axis(self.axis_limits['blade'])
            
            self.canvas_blade.draw()

        def update_3d_plot(self):
            if not PYVISTA_AVAILABLE:
                if isinstance(self.canvas_3d, QWidget): # Check if it's the fallback widget
                    # Message is already displayed in the fallback widget
                    pass
                else: # If it's the old MplCanvas
                    self.canvas_3d.axes.cla()
                    self.canvas_3d.axes.text(0.5, 0.5, 'PyVista not available for interactive 3D',
                                            horizontalalignment='center', verticalalignment='center',
                                            transform=self.canvas_3d.axes.transAxes)
                    self.canvas_3d.draw()
                return

            if not self.impeller or not self.blade_design or 'all_blades' not in self.blade_design.blade_data:
                self.canvas_3d.plotter.clear()
                self.canvas_3d.add_text("Run calculation and generate blade geometry first!", font_size=10, position='upper_left')
                self.canvas_3d.plotter.reset_camera()
                return
            
            self.canvas_3d.plotter.clear()
            
            # Scale factor for visualization (PyVista defaults to meters, but we input/output mm)
            scale_factor = 1000.0
            
            # Plot Hub
            hub_curve = np.array(self.impeller.hub_curve) * scale_factor
            if hub_curve.shape[0] > 1:
                hub_spline = pv.Spline(hub_curve[:, [0,1,0]]) # pv.Spline expects 3D points
                hub_mesh = hub_spline.tube(radius=self.pump.hub_dia_m * scale_factor * 0.1) # Represent as a tube
                self.canvas_3d.plotter.add_mesh(hub_mesh, color='blue', smooth_shading=True, opacity=0.8, name="hub")
            
            # Plot Shroud
            shroud_curve = np.array(self.impeller.shroud_curve) * scale_factor
            if shroud_curve.shape[0] > 1:
                shroud_spline = pv.Spline(shroud_curve[:, [0,1,0]]) # pv.Spline expects 3D points
                shroud_mesh = shroud_spline.tube(radius=self.impeller.dimensions['d2'] * scale_factor * 0.01) # Thin tube for shroud line
                self.canvas_3d.plotter.add_mesh(shroud_mesh, color='green', smooth_shading=True, opacity=0.8, name="shroud")
            
            # Plot Blades
            blades = self.blade_design.blade_data['all_blades']
            for i, blade in enumerate(blades):
                blade_points_3d = np.vstack([blade['x'], blade['y'], blade['z']]).T * scale_factor
                if blade_points_3d.shape[0] > 1:
                    blade_spline = pv.Spline(blade_points_3d)
                    # Create a simple tube for visualization, as full surface generation is complex
                    blade_tube = blade_spline.tube(radius=0.5) # Arbitrary radius, can be linked to thickness
                    self.canvas_3d.plotter.add_mesh(blade_tube, color='red', smooth_shading=True, opacity=0.9, name=f"blade_{i}")

            self.canvas_3d.plotter.reset_camera()
            self.canvas_3d.plotter.add_bounding_box()
            self.canvas_3d.plotter.set_background('white')
            self.canvas_3d.plotter.render()


        def on_press(self, event):
            if event.inaxes != self.canvas_meridional.axes or not self.impeller:
                return
            for i, point in enumerate(self.control_points):
                contains, _ = point.contains(event)
                if contains:
                    self.dragging_point = i
                    break

        def on_release(self, event):
            self.dragging_point = None

        def on_motion(self, event):
            if self.dragging_point is None or event.inaxes != self.canvas_meridional.axes:
                return
            
            p_hub = self.impeller.P_hub * 1000
            p_shroud = self.impeller.P_shroud * 1000
            d2 = self.impeller.dimensions['d2'] * 1000
            
            axial_mm = self.input_axial_mm.text().strip()
            z_ratio = self.input_z_ratio.text().strip()
            if axial_mm:
                z_len = float(axial_mm)
            elif z_ratio:
                z_len = float(z_ratio) * d2
            else:
                z_len = 0.4 * d2
            
            r_h1 = p_hub[0,1]
            r_s1 = p_shroud[0,1]
            r_2 = d2 / 2
            b2 = self.impeller.dimensions['b2'] * 1000
            
            if self.dragging_point == 0:  # Hub P1
                p1_z = event.xdata / z_len
                p1_r = (event.ydata - r_h1) / (r_2 - r_h1)
                self.input_hub_p1_z.setText(f"{p1_z:.3f}")
                self.input_hub_p1_r.setText(f"{p1_r:.3f}")
            elif self.dragging_point == 1:  # Hub P2
                p2_z = event.xdata / z_len
                p2_r = event.ydata / r_2
                self.input_hub_p2_z.setText(f"{p2_z:.3f}")
                self.input_hub_p2_r.setText(f"{p2_r:.3f}")
            elif self.dragging_point == 2:  # Shroud P1
                p1_z = event.xdata / z_len
                p1_r = (event.ydata - r_s1) / (r_2 - r_s1)
                self.input_shroud_p1_z.setText(f"{p1_z:.3f}")
                self.input_shroud_p1_r.setText(f"{p1_r:.3f}")
            elif self.dragging_point == 3:  # Shroud P2
                p2_z = event.xdata / (z_len - b2)
                p2_r = event.ydata / r_2
                self.input_shroud_p2_z.setText(f"{p2_z:.3f}")
                self.input_shroud_p2_r.setText(f"{p2_r:.3f}")
            
            self.run_calculation()

        def update_calculations(self):
            calc_text = f"""{'='*80}
    CENTRIFUGAL PUMP DESIGN CALCULATION SHEET
    Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    {'='*80}

    1. DESIGN INPUTS
    {'-'*80}
    Flow Rate (Q):          {self.pump.Q_m3h:.3f} m³/h = {self.pump.Q_m3s:.6f} m³/s
    Total Head (H_total):   {self.pump.H_total:.3f} m
    Speed (n):              {self.pump.n_rpm:.1f} rpm
    Stages:                 {self.pump.stages}
    Head per Stage (H):     {self.pump.H:.3f} m
    Hub Diameter (dh):      {self.pump.hub_dia_m*1000:.3f} mm
    Fluid Density (ρ):      {self.pump.rho:.1f} kg/m³
    Gravity (g):            {self.pump.g:.2f} m/s²

    2. SPECIFIC SPEED CALCULATION
    {'-'*80}
    Formula: nq = n × √Q / H^0.75
    where: n in rpm, Q in m³/s, H in m

    nq = {self.pump.n_rpm:.1f} × √{self.pump.Q_m3s:.6f} / {self.pump.H:.3f}^0.75
    nq = {self.impeller.dimensions['nq']:.2f}

    Pump Type: {'Radial' if self.impeller.dimensions['nq'] < 40 else 'Mixed Flow' if self.impeller.dimensions['nq'] < 80 else 'Axial'}

    3. IMPELLER INLET DESIGN
    {'-'*80}
    Assumption: Inlet velocity cm1 = {self.impeller.c0:.2f} m/s (NPSH consideration)

    Suction Diameter (ds):
    Formula: ds = √(4Q/(π×cm1) + dh²)
    ds = √(4×{self.pump.Q_m3s:.6f}/(π×{self.impeller.cm1:.2f}) + {self.pump.hub_dia_m:.4f}²)
    ds = {self.impeller.ds*1000:.3f} mm

    Impeller Inlet Diameter (d1):
    Formula: d1 = ds × 1.05 (blockage factor)
    d1 = {self.impeller.ds*1000:.3f} × 1.05
    d1 = {self.impeller.dimensions['d1']*1000:.3f} mm

    4. IMPELLER OUTLET DESIGN
    {'-'*80}
    Head Coefficient (ψ):
    Formula: ψ = 1.2 - 0.006×nq (for 10 < nq < 120)
    ψ = 1.2 - 0.006×{self.impeller.dimensions['nq']:.2f}
    ψ = {self.impeller.psi:.4f}

    Tip Speed (u2):
    Formula: u2 = √(2gH/ψ)
    u2 = √(2×{self.pump.g:.2f}×{self.pump.H:.3f}/{self.impeller.psi:.4f})
    u2 = {self.impeller.u2:.3f} m/s

    Outlet Diameter (d2):
    Formula: d2 = u2×60/(π×n)
    d2 = {self.impeller.u2:.3f}×60/(π×{self.pump.n_rpm:.1f})
    d2 = {self.impeller.dimensions['d2']*1000:.3f} mm

    Outlet Width (b2):
    Assumption: cm2 = {self.impeller.cm2:.2f} m/s (deceleration for pressure recovery)
    Blockage factor = 0.85
    Formula: b2 = Q/(π×d2×cm2×blockage)
    b2 = {self.pump.Q_m3s:.6f}/(π×{self.impeller.dimensions['d2']:.4f}×{self.impeller.cm2:.2f}×0.85)
    b2 = {self.impeller.dimensions['b2']*1000:.3f} mm

    Inlet Width (b1):
    Formula: b1 = 2×b2 (geometric relationship)
    b1 = {self.impeller.dimensions['b2']*1000:.3f} × 2
    b1 = {self.impeller.dimensions['b1']*1000:.3f} mm

    5. BLADE ANGLE CALCULATIONS
    {'-'*80}
    Inlet Blade Angle (β1):
    Formula: u1 = π×d1×n/60
    u1 = π×{self.impeller.dimensions['d1']:.4f}×{self.pump.n_rpm:.1f}/60
    u1 = {self.impeller.u1:.3f} m/s

    Formula: β1_flow = arctan(cm1/u1)
    β1_flow = arctan({self.impeller.cm1:.3f}/{self.impeller.u1:.3f})
    β1_flow = {math.degrees(math.atan(self.impeller.cm1/self.impeller.u1)):.2f}°

    With incidence angle (+3°):
    β1 = {self.impeller.velocity_triangle['beta1']:.2f}°

    Outlet Blade Angle (β2):
    Efficiency assumption: η_h = 0.70 (conservative)
    Theoretical Head: H_th = H/η_h = {self.pump.H:.3f}/0.70 = {self.pump.H/0.70:.3f} m

    Required Swirl: cu2 = g×H_th/u2
    cu2 = {self.pump.g:.2f}×{self.pump.H/0.70:.3f}/{self.impeller.u2:.3f}
    cu2 = {self.impeller.velocity_triangle['cu2']:.3f} m/s

    Slip Factor (Stanitz): σ = 1 - 0.63π/Z
    σ = 1 - 0.63π/{self.impeller.velocity_triangle['Z']}
    σ = {1.0 - 0.63 * math.pi / self.impeller.velocity_triangle['Z']:.4f}

    Formula: tan(β2) = cm2/(u2 - cu2/σ)
    β2 = {self.impeller.velocity_triangle['beta2']:.2f}°

    Number of Blades (Z): {self.impeller.velocity_triangle['Z']}

    6. DIFFUSER DIMENSIONS
    {'-'*80}
    Inlet Diameter (d3):
    Formula: d3 = d2 × 1.08 (gap ratio)
    d3 = {self.impeller.dimensions['d2']*1000:.3f} × 1.08
    d3 = {self.diffuser.dimensions['d3']*1000:.3f} mm

    Outlet Diameter (d4):
    Formula: d4 = d2 × 1.20
    d4 = {self.impeller.dimensions['d2']*1000:.3f} × 1.20
    d4 = {self.diffuser.dimensions['d4']*1000:.3f} mm

    7. VOLUTE DIMENSIONS
    {'-'*80}
    Velocity Coefficient: k = 0.35
    Throat Velocity: c_v = k×√(2gH)
    c_v = 0.35×√(2×{self.pump.g:.2f}×{self.pump.H:.3f})
    c_v = {0.35 * math.sqrt(2*self.pump.g*self.pump.H):.3f} m/s

    Throat Area: A_throat = Q/c_v
    A_throat = {self.pump.Q_m3s:.6f}/{0.35 * math.sqrt(2*self.pump.g*self.pump.H):.3f}
    A_throat = {self.volute.dimensions['A_throat']:.6f} m²

    Throat Diameter: d_throat = √(4A/π)
    d_throat = {self.volute.dimensions['d_throat']*1000:.3f} mm

    Base Circle: d_base = d4 = {self.volute.dimensions['d_base']*1000:.3f} mm

    {'='*80}
    END OF CALCULATIONS
    {'='*80}
    """
            self.calc_text.setText(calc_text)

        def export_calculations(self):
            if not self.impeller:
                return
            
            if not DOCX_AVAILABLE:
                self.results_label.setText(self.results_label.text() + 
                    "<br><font color='red'>Error: python-docx not installed. Run: pip install python-docx</font>")
                return
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            doc_filename = f"pump_calculations_{timestamp}.docx"
            coord_filename = f"pump_coordinates_{timestamp}.csv"
            
            # Create Word document
            doc = Document()
            
            # Title
            title = doc.add_heading('CENTRIFUGAL PUMP DESIGN CALCULATION SHEET', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}").alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # 1. Design Inputs
            doc.add_heading('1. DESIGN INPUTS', 1)
            table = doc.add_table(rows=8, cols=2)
            table.style = 'Light Grid Accent 1'
            data = [
                ('Flow Rate (Q)', f"{self.pump.Q_m3h:.3f} m³/h = {self.pump.Q_m3s:.6f} m³/s"),
                ('Total Head (H_total)', f"{self.pump.H_total:.3f} m"),
                ('Speed (n)', f"{self.pump.n_rpm:.1f} rpm"),
                ('Stages', f"{self.pump.stages}"),
                ('Head per Stage (H)', f"{self.pump.H:.3f} m"),
                ('Hub Diameter (dh)', f"{self.pump.hub_dia_m*1000:.3f} mm"),
                ('Fluid Density (ρ)', f"{self.pump.rho:.1f} kg/m³"),
                ('Gravity (g)', f"{self.pump.g:.2f} m/s²")
            ]
            for i, (param, value) in enumerate(data):
                table.rows[i].cells[0].text = param
                table.rows[i].cells[1].text = value
            
            # 2. Specific Speed
            doc.add_heading('2. SPECIFIC SPEED CALCULATION', 1)
            doc.add_paragraph(f"Formula: nq = n × √Q / H^0.75")
            doc.add_paragraph(f"nq = {self.pump.n_rpm:.1f} × √{self.pump.Q_m3s:.6f} / {self.pump.H:.3f}^0.75")
            doc.add_paragraph(f"nq = {self.impeller.dimensions['nq']:.2f}").bold = True
            pump_type = 'Radial' if self.impeller.dimensions['nq'] < 40 else 'Mixed Flow' if self.impeller.dimensions['nq'] < 80 else 'Axial'
            doc.add_paragraph(f"Pump Type: {pump_type}")
            
            # 3. Impeller Inlet
            doc.add_heading('3. IMPELLER INLET DESIGN', 1)
            doc.add_paragraph(f"Assumption: Inlet velocity cm1 = {self.impeller.c0:.2f} m/s")
            doc.add_paragraph(f"Suction Diameter: ds = {self.impeller.ds*1000:.3f} mm")
            doc.add_paragraph(f"Impeller Inlet Diameter: d1 = {self.impeller.dimensions['d1']*1000:.3f} mm")
            
            # 4. Impeller Outlet
            doc.add_heading('4. IMPELLER OUTLET DESIGN', 1)
            doc.add_paragraph(f"Head Coefficient: ψ = {self.impeller.psi:.4f}")
            doc.add_paragraph(f"Tip Speed: u2 = {self.impeller.u2:.3f} m/s")
            doc.add_paragraph(f"Outlet Diameter: d2 = {self.impeller.dimensions['d2']*1000:.3f} mm")
            doc.add_paragraph(f"Outlet Width: b2 = {self.impeller.dimensions['b2']*1000:.3f} mm")
            doc.add_paragraph(f"Inlet Width: b1 = {self.impeller.dimensions['b1']*1000:.3f} mm")
            
            # 5. Blade Angles
            doc.add_heading('5. BLADE ANGLE CALCULATIONS', 1)
            doc.add_paragraph(f"Inlet Blade Angle: β1 = {self.impeller.velocity_triangle['beta1']:.2f}°")
            doc.add_paragraph(f"Outlet Blade Angle: β2 = {self.impeller.velocity_triangle['beta2']:.2f}°")
            doc.add_paragraph(f"Number of Blades: Z = {self.impeller.velocity_triangle['Z']}")
            
            # 6. Diffuser
            doc.add_heading('6. DIFFUSER DIMENSIONS', 1)
            doc.add_paragraph(f"Inlet Diameter: d3 = {self.diffuser.dimensions['d3']*1000:.3f} mm")
            doc.add_paragraph(f"Outlet Diameter: d4 = {self.diffuser.dimensions['d4']*1000:.3f} mm")
            
            # 7. Volute
            doc.add_heading('7. VOLUTE DIMENSIONS', 1)
            doc.add_paragraph(f"Throat Diameter: d_throat = {self.volute.dimensions['d_throat']*1000:.3f} mm")
            doc.add_paragraph(f"Base Circle: d_base = {self.volute.dimensions['d_base']*1000:.3f} mm")
            
            # Save Word document
            doc.save(doc_filename)
            
            # Export coordinates CSV
            with open(coord_filename, 'w') as f:
                f.write("CENTRIFUGAL PUMP COORDINATES FOR CAD MODELING\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("HUB CURVE COORDINATES (mm)\n")
                f.write("Point,Z,R\n")
                for i, pt in enumerate(self.impeller.hub_curve * 1000):
                    f.write(f"{i},{pt[0]:.4f},{pt[1]:.4f}\n")
                
                f.write("\nSHROUD CURVE COORDINATES (mm)\n")
                f.write("Point,Z,R\n")
                for i, pt in enumerate(self.impeller.shroud_curve * 1000):
                    f.write(f"{i},{pt[0]:.4f},{pt[1]:.4f}\n")
                
                if self.blade_design:
                    f.write("\nBLADE CAMBER LINE (mm, rad)\n")
                    f.write("Point,Theta,Radius\n")
                    theta = self.blade_design.blade_data['camber_theta']
                    r = self.blade_design.blade_data['camber_r'] * 1000
                    for i in range(len(theta)):
                        f.write(f"{i},{theta[i]:.6f},{r[i]:.4f}\n")
            
            self.results_label.setText(self.results_label.text() + 
                f"<br><font color='green'>Exported: {doc_filename}, {coord_filename}</font>")

        def update_performance_analysis(self, P_atm=101325.0, T_fluid_celsius=20.0, h_s=0.0,
                                        pipe_d=0.1, pipe_L=5.0, pipe_K=2.0, roughness_m=0.000045):
            if not self.impeller:
                return
            
            self.performance = PerformanceAnalysis(self.impeller)
            
            # Calculate performance curves
            Q_range, H_curve = self.performance.calculate_hq_curve()
            eta_curve = self.performance.calculate_efficiency_curve()
            power_curve = self.performance.calculate_power_curve()
            npsh_required_curve = self.performance.calculate_npsh_required()
            npsha_curve = self.performance.calculate_npsha_curve(
                P_atm, h_s, pipe_d, pipe_L, pipe_K, T_fluid_celsius, roughness_m
            )
            
            # Clear and setup subplots
            self.canvas_performance.fig.clear()
            
            # H-Q Curve
            ax1 = self.canvas_performance.fig.add_subplot(2, 2, 1)
            ax1.plot(Q_range, H_curve, 'b-', linewidth=2, label='Head Curve')
            ax1.axvline(self.pump.Q_m3h, color='r', linestyle='--', alpha=0.7, label='Design Point')
            ax1.axhline(self.pump.H, color='r', linestyle='--', alpha=0.7)
            ax1.set_xlabel('Flow Rate [m³/h]')
            ax1.set_ylabel('Head [m]')
            ax1.set_title('H-Q Curve')
            ax1.grid(True, alpha=0.3)
            ax1.legend()
            
            # Efficiency Curve
            ax2 = self.canvas_performance.fig.add_subplot(2, 2, 2)
            ax2.plot(Q_range, np.array(eta_curve)*100, 'g-', linewidth=2, label='Efficiency')
            ax2.axvline(self.pump.Q_m3h, color='r', linestyle='--', alpha=0.7, label='Design Point')
            ax2.set_xlabel('Flow Rate [m³/h]')
            ax2.set_ylabel('Efficiency [%]')
            ax2.set_title('Efficiency Curve')
            ax2.grid(True, alpha=0.3)
            ax2.legend()
            
            # Power Curve
            ax3 = self.canvas_performance.fig.add_subplot(2, 2, 3)
            ax3.plot(Q_range, power_curve, 'm-', linewidth=2, label='Power')
            ax3.axvline(self.pump.Q_m3h, color='r', linestyle='--', alpha=0.7, label='Design Point')
            ax3.set_xlabel('Flow Rate [m³/h]')
            ax3.set_ylabel('Power [kW]')
            ax3.set_title('Power Curve')
            ax3.grid(True, alpha=0.3)
            ax3.legend()
            
            # NPSH Required and Available
            ax4 = self.canvas_performance.fig.add_subplot(2, 2, 4)
            ax4.plot(Q_range, npsh_required_curve, 'orange', linewidth=2, label='NPSH Required')
            ax4.plot(Q_range, npsha_curve, 'purple', linewidth=2, label='NPSH Available')
            ax4.axvline(self.pump.Q_m3h, color='r', linestyle='--', alpha=0.7, label='Design Point')
            
            # Highlight cavitation risk (NPSHa < NPSHr)
            Q_m3h_s = self.performance.performance_data['Q_m3h'] # Q_range in m3/h
            idx_cavitation = np.where(npsha_curve < npsh_required_curve)
            if len(idx_cavitation[0]) > 0:
                ax4.fill_between(Q_m3h_s, npsha_curve, npsh_required_curve,
                                where=npsha_curve < npsh_required_curve,
                                color='red', alpha=0.3, label='Cavitation Risk')
                ax4.text(0.05, 0.95, 'CAVITATION RISK!', color='red',
                        transform=ax4.transAxes, fontsize=12, fontweight='bold',
                        verticalalignment='top', bbox=dict(boxstyle='round,pad=0.3', fc='yellow', alpha=0.5))

            ax4.set_xlabel('Flow Rate [m³/h]')
            ax4.set_ylabel('NPSH [m]')
            ax4.set_title('NPSH Curves')
            ax4.grid(True, alpha=0.3)
            ax4.legend()
            
            self.canvas_performance.fig.tight_layout()
            self.canvas_performance.draw()

        def run_optimization(self):
            if not self.impeller:
                self.opt_results.setText("Run calculation first!")
                return
            
            self.opt_results.setText("Running optimization... Please wait.")
            QApplication.processEvents()  # Update UI
            
            try:
                current_hub_dia = float(self.input_dh.text()) if self.input_dh.text() else 0.0
                self.optimizer = PumpOptimizer(self.pump.Q_m3h, self.pump.H, self.pump.n_rpm, self.pump.stages)
                result = self.optimizer.optimize_design(fixed_hub_dia=current_hub_dia)
                
                summary = self.optimizer.get_optimization_summary()
                self.opt_results.setText(summary)
                
                self.plot_optimization_history()
                
            except Exception as e:
                self.opt_results.setText(f"Optimization failed: {str(e)}")
        
        def run_multi_optimization(self):
            if not self.impeller:
                self.opt_results.setText("Run calculation first!")
                return
            
            self.opt_results.setText("Running multi-objective optimization... Please wait.")
            QApplication.processEvents()
            
            try:
                current_hub_dia = float(self.input_dh.text()) if self.input_dh.text() else 0.0
                self.optimizer = PumpOptimizer(self.pump.Q_m3h, self.pump.H, self.pump.n_rpm, self.pump.stages)
                result = self.optimizer.multi_objective_optimize(fixed_hub_dia=current_hub_dia)
                
                if result.success:
                    self.optimizer.best_design = {
                        'params': result.x,
                        'fixed_hub_dia': current_hub_dia,
                        'efficiency': -result.fun if result.fun < 0 else 0,
                        'success': True,
                        'message': 'Multi-objective optimization completed'
                    }
                
                summary = self.optimizer.get_optimization_summary()
                self.opt_results.setText(summary + "\n\nNote: Multi-objective considers efficiency, NPSH, and size")
                
            except Exception as e:
                self.opt_results.setText(f"Multi-objective optimization failed: {str(e)}")
        
        def apply_optimal_design(self):
            if not self.optimizer or not self.optimizer.best_design:
                self.opt_results.setText("Run optimization first!")
                return
            
            try:
                params = self.optimizer.best_design['params']
                
                # Apply optimal parameters to GUI (hub diameter stays fixed)
                self.input_hub_p1_z.setText(f"{params[0]:.3f}")
                self.input_hub_p1_r.setText(f"{params[1]:.3f}")
                self.input_hub_p2_z.setText(f"{params[2]:.3f}")
                self.input_hub_p2_r.setText(f"{params[3]:.3f}")
                self.input_shroud_p1_z.setText(f"{params[4]:.3f}")
                self.input_shroud_p1_r.setText(f"{params[5]:.3f}")
                self.input_shroud_p2_z.setText(f"{params[6]:.3f}")
                self.input_shroud_p2_r.setText(f"{params[7]:.3f}")
                self.input_n_blades.setText(f"{int(params[8])}")
                
                # Recalculate with optimal parameters
                self.run_calculation()
                
                self.opt_results.setText(self.opt_results.toPlainText() + "\n\nOptimal design applied successfully!\nNote: Hub diameter kept fixed as specified.")
                
            except Exception as e:
                self.opt_results.setText(f"Failed to apply optimal design: {str(e)}")
        
        def plot_optimization_history(self):
            if not self.optimizer or not self.optimizer.optimization_history:
                return
            
            history = self.optimizer.optimization_history
            iterations = range(len(history))
            efficiencies = [h['efficiency'] for h in history]
            objectives = [h['objective'] for h in history]
            
            self.canvas_optimization.fig.clear()
            
            # Efficiency convergence
            ax1 = self.canvas_optimization.fig.add_subplot(1, 2, 1)
            ax1.plot(iterations, efficiencies, 'b-', linewidth=2, marker='o', markersize=3)
            ax1.set_xlabel('Iteration')
            ax1.set_ylabel('Efficiency')
            ax1.set_title('Efficiency Convergence')
            ax1.grid(True, alpha=0.3)
            
            # Objective function
            ax2 = self.canvas_optimization.fig.add_subplot(1, 2, 2)
            ax2.plot(iterations, objectives, 'r-', linewidth=2, marker='s', markersize=3)
            ax2.set_xlabel('Iteration')
            ax2.set_ylabel('Objective Function')
            ax2.set_title('Objective Function Convergence')
            ax2.grid(True, alpha=0.3)
            
            self.canvas_optimization.fig.tight_layout()
            self.canvas_optimization.draw()
        
        def export_coordinates_csv(self):
            if not self.impeller:
                self.coord_results.setText("Run calculation first!")
                return
            
            try:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"impeller_coordinates_{timestamp}.csv"
                
                with open(filename, 'w') as f:
                    f.write("CENTRIFUGAL PUMP IMPELLER COORDINATES\n")
                    f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"Flow Rate: {self.pump.Q_m3h:.2f} m³/h, Head: {self.pump.H:.2f} m, Speed: {self.pump.n_rpm:.0f} rpm\n\n")
                    
                    # Hub curve
                    f.write("HUB CURVE (mm)\n")
                    f.write("Point,Z_axial,R_radial\n")
                    for i, pt in enumerate(self.impeller.hub_curve * 1000):
                        f.write(f"{i},{pt[0]:.4f},{pt[1]:.4f}\n")
                    
                    # Shroud curve
                    f.write("\nSHROUD CURVE (mm)\n")
                    f.write("Point,Z_axial,R_radial\n")
                    for i, pt in enumerate(self.impeller.shroud_curve * 1000):
                        f.write(f"{i},{pt[0]:.4f},{pt[1]:.4f}\n")
                    
                    # Blade data if available
                    if self.blade_design:
                        f.write("\nBLADE CAMBER LINE\n")
                        f.write("Point,Theta_rad,Radius_mm\n")
                        theta = self.blade_design.blade_data['camber_theta']
                        r = self.blade_design.blade_data['camber_r'] * 1000
                        for i in range(len(theta)):
                            f.write(f"{i},{theta[i]:.6f},{r[i]:.4f}\n")
                        
                        # 3D blade coordinates
                        f.write("\nBLADE 3D COORDINATES (mm)\n")
                        f.write("Blade,Point,X,Y,Z\n")
                        for blade_idx, blade in enumerate(self.blade_design.blade_data['all_blades']):
                            for pt_idx in range(len(blade['x'])):
                                f.write(f"{blade_idx},{pt_idx},{blade['x'][pt_idx]*1000:.4f},{blade['y'][pt_idx]*1000:.4f},{blade['z'][pt_idx]*1000:.4f}\n")
                    
                    # Key dimensions
                    f.write("\nKEY DIMENSIONS (mm)\n")
                    f.write("Parameter,Value\n")
                    f.write(f"d1_inlet,{self.impeller.dimensions['d1']*1000:.3f}\n")
                    f.write(f"d2_outlet,{self.impeller.dimensions['d2']*1000:.3f}\n")
                    f.write(f"b2_width,{self.impeller.dimensions['b2']*1000:.3f}\n")
                    f.write(f"hub_diameter,{self.pump.hub_dia_m*1000:.3f}\n")
                    f.write(f"beta1_angle,{self.impeller.velocity_triangle['beta1']:.2f}\n")
                    f.write(f"beta2_angle,{self.impeller.velocity_triangle['beta2']:.2f}\n")
                    f.write(f"n_blades,{self.impeller.velocity_triangle['Z']}\n")
                
                abs_path = os.path.abspath(filename)
                self.coord_results.setText(f"CSV coordinates exported successfully!\n\nFile: {abs_path}\n\nContents:\n• Hub curve points\n• Shroud curve points\n• Blade camber line\n• 3D blade coordinates\n• Key dimensions\n\nImport into CAD software for 3D modeling.")
                
            except Exception as e:
                self.coord_results.setText(f"Export failed: {str(e)}")
        
        def export_technical_drawing(self):
            if not self.impeller:
                self.drawing_results.setText("Run calculation first!")
                return
            
            try:
                self.mfg_drawing = ManufacturingDrawing(self.impeller, self.blade_design)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"technical_drawing_{timestamp}.pdf"
                self.mfg_drawing.create_technical_drawing(filename)
                
                abs_path = os.path.abspath(filename)
                self.drawing_results.setText(f"Technical drawing generated successfully!\n\nFile: {abs_path}\n\nIncludes:\n• Meridional view with dimensions\n• Top view (blade arrangement)\n• Blade angle distribution\n• Dimension table with tolerances\n\nOpen PDF to view complete drawing.")
                
            except Exception as e:
                self.drawing_results.setText(f"Export failed: {str(e)}")
        
        def export_dxf(self):
            if not self.impeller:
                self.cad_results.setText("Run calculation first!")
                return
            
            try:
                self.mfg_drawing = ManufacturingDrawing(self.impeller, self.blade_design)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"impeller_{timestamp}.dxf"
                self.mfg_drawing.export_dxf(filename)
                
                abs_path = os.path.abspath(filename)
                self.cad_results.setText(f"DXF file exported successfully!\n\nFile: {abs_path}\n\nContents:\n• Hub meridional curve (2D)\n• Shroud meridional curve (2D)\n\nImport into:\n• AutoCAD\n• SolidWorks\n• Fusion 360\n• Any CAD software\n\nUse as reference for 3D modeling.")
                
            except Exception as e:
                self.cad_results.setText(f"Export failed: {str(e)}")
        
        def export_step(self):
            """Export the full 3D impeller geometry as a STEP file."""
            if not self.impeller or not self.blade_design:
                self.cad_results.setText("Run 'Calculate Design' and 'Generate Blade Geometry' first!")
                return
            
            try:
                exporter = CFDExporter(self.impeller, self.blade_design)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"impeller_{timestamp}.step"
                abs_path = exporter.export_step(filename)
                
                self.cad_results.setText(f"STEP file exported successfully!\n\nFile: {abs_path}\n\nContains the full 3D solid model of the impeller, including hub and blades.\n\nImport into any standard 3D CAD software.")

            except Exception as e:
                self.cad_results.setText(f"STEP Export failed: {str(e)}")
        
        def validate_design(self):
            if not self.impeller:
                self.validation_results.setText("Run calculation first!")
                return
            
            try:
                # Get the selected material from the dropdown
                material_name = self.input_material.currentText()
                selected_material = MATERIALS[material_name]
                
                # Pass the material to the validator
                self.validator = DesignValidator(self.impeller, self.pump, selected_material)
                summary = self.validator.get_summary()
                self.validation_results.setText(summary)
                
            except Exception as e:
                self.validation_results.setText(f"Validation failed: {str(e)}")
        
        def save_design(self):
            if not self.impeller:
                self.library_results.setText("Run calculation first!")
                return
            
            try:
                from PySide6.QtWidgets import QInputDialog
                name, ok = QInputDialog.getText(self, "Save Design", "Enter design name:")
                
                if ok and name:
                    filename = self.design_library.save_design(self.pump, self.impeller, self.blade_design, name)
                    self.library_results.setText(f"Design saved successfully!\n\nName: {name}\nFile: {filename}\n\nUse 'Load Design' to restore this design later.")
                
            except Exception as e:
                self.library_results.setText(f"Save failed: {str(e)}")
        
        def load_design(self):
            try:
                from PySide6.QtWidgets import QFileDialog
                filename, _ = QFileDialog.getOpenFileName(self, "Load Design", self.design_library.library_dir, "JSON Files (*.json)")
                
                if filename:
                    design_data = self.design_library.load_design(filename)
                    
                    # Load parameters into GUI
                    self.input_Q.setText(str(design_data['pump']['Q_m3h']))
                    self.input_H.setText(str(design_data['pump']['H_total']))
                    self.input_n.setText(str(design_data['pump']['n_rpm']))
                    self.input_stages.setText(str(design_data['pump']['stages']))
                    self.input_dh.setText(str(design_data['pump']['hub_dia_mm']))
                    self.input_n_blades.setText(str(design_data['impeller']['Z']))
                    
                    # Load Bezier parameters
                    bp = design_data['bezier_params']
                    self.input_hub_p1_z.setText(f"{bp['hub_p1_z']:.3f}")
                    self.input_hub_p1_r.setText(f"{bp['hub_p1_r']:.3f}")
                    self.input_hub_p2_z.setText(f"{bp['hub_p2_z']:.3f}")
                    self.input_hub_p2_r.setText(f"{bp['hub_p2_r']:.3f}")
                    self.input_shroud_p1_z.setText(f"{bp['shroud_p1_z']:.3f}")
                    self.input_shroud_p1_r.setText(f"{bp['shroud_p1_r']:.3f}")
                    self.input_shroud_p2_z.setText(f"{bp['shroud_p2_z']:.3f}")
                    self.input_shroud_p2_r.setText(f"{bp['shroud_p2_r']:.3f}")
                    
                    if 'blade' in design_data:
                        self.input_t_inlet.setText(str(design_data['blade']['t_inlet']))
                        self.input_t_outlet.setText(str(design_data['blade']['t_outlet']))
                    
                    # Recalculate
                    self.run_calculation()
                    
                    self.library_results.setText(f"Design loaded successfully!\n\nName: {design_data['name']}\nTimestamp: {design_data['timestamp']}\n\nParameters applied to GUI.")
                
            except Exception as e:
                self.library_results.setText(f"Load failed: {str(e)}")
        
        def list_designs(self):
            try:
                designs = self.design_library.list_designs()
                
                if not designs:
                    self.library_results.setText("No saved designs found.\n\nUse 'Save Design' to save your current design.")
                    return
                
                text = f"SAVED DESIGNS ({len(designs)}):\n"
                text += "="*60 + "\n\n"
                
                for i, design in enumerate(designs, 1):
                    text += f"{i}. {design['name']}\n"
                    text += f"   File: {design['filename']}\n"
                    text += f"   Date: {design['timestamp'][:19]}\n"
                    text += f"   Q={design['Q']:.1f} m³/h, H={design['H']:.1f} m, n={design['n']:.0f} rpm\n"
                    text += f"   nq={design['nq']:.1f}\n\n"
                
                text += "="*60 + "\n"
                text += "Use 'Load Design' to open a saved design."
                
                self.library_results.setText(text)
                
            except Exception as e:
                self.library_results.setText(f"List failed: {str(e)}")

    if __name__ == "__main__":
        app = QApplication(sys.argv)
        
        # Apply dark theme if available
        if QDARKTHEME_AVAILABLE:
            try:
                qdarktheme.setup_theme()
            except AttributeError:
                # Fallback for older versions or if setup_theme is missing
                try:
                    app.setStyleSheet(qdarktheme.load_stylesheet())
                except Exception as e:
                    print(f"Failed to apply dark theme: {e}")
        else:
            print("qdarktheme not found. For a modern dark theme, please install it: pip install pyqtdarktheme")
            
        window = PumpDesignApp()
        window.show()
        sys.exit(app.exec())
        