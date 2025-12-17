import sys
import math
import os
import numpy as np
from datetime import datetime

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QLabel, QLineEdit, QPushButton,
                            QTabWidget, QFormLayout, QGroupBox, QScrollArea, QTextEdit, QComboBox, QInputDialog, QFileDialog, QCheckBox)
from PySide6.QtCore import Qt, QTimer

# Matplotlib integration
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib.ticker import MultipleLocator
import matplotlib.pyplot as plt

# Optional dependencies
try:
    from scipy.optimize import minimize
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

# PyVista is no longer used - we'll use Matplotlib 3D instead
PYVISTA_AVAILABLE = False

try:
    import qdarktheme
    QDARKTHEME_AVAILABLE = True
except ImportError:
    QDARKTHEME_AVAILABLE = False

# Application Modules
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.pump import CentrifugalPump, Impeller, Diffuser, Volute
from core.blade_design import BladeDesign
from core.performance_analysis import PerformanceAnalysis
from core.optimization import PumpOptimizer
from core.manufacturing_drawing import ManufacturingDrawing
from core.design_validation import DesignValidator
from core.design_library import DesignLibrary
from core.cfd_export import CFDExporter
from core.services.report_service import CalculationReport
from utils.materials import MATERIALS
from utils.unit_conversions import unit_converter

# --- Custom Widgets ---

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100, projection=None):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        if projection == '3d' and not PYVISTA_AVAILABLE:
            self.axes = self.fig.add_subplot(111, projection='3d')
        else:
            self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        
        # Enable interactive data cursor
        self.fig.canvas.mpl_connect('motion_notify_event', self.on_hover)
        self.fig.canvas.mpl_connect('button_press_event', self.on_click)
        
    def on_hover(self, event):
        """Show data values on hover"""
        if event.inaxes == self.axes:
            x, y = event.xdata, event.ydata
            if x is not None and y is not None:
                self.axes.set_title(f'x: {x:.2f}, y: {y:.2f}', fontsize=10, color='blue')
                self.draw_idle()
                
    def on_click(self, event):
        """Handle click events for curve editing"""
        if event.inaxes == self.axes and hasattr(self.axes, 'parent_widget'):
            self.axes.parent_widget.on_canvas_click(event)

# Use Matplotlib 3D instead of PyVista
class PyVistaWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.canvas_3d = MplCanvas(self, width=6, height=5, projection='3d')
        layout.addWidget(self.canvas_3d)
        
    def plotter(self):
        """Return the matplotlib axes for 3D plotting"""
        return self.canvas_3d.axes
        
    def clear(self):
        """Clear the 3D plot"""
        self.canvas_3d.axes.cla()
        
    def render(self):
        """Render the 3D plot"""
        self.canvas_3d.draw()
    
    def add_text(self, text, font_size=10, position='upper_left'):
        """Add text to the 3D plot"""
        ax = self.canvas_3d.axes
        if position == 'upper_left':
            ax.text(0.02, 0.95, text, transform=ax.transAxes,
                     fontsize=font_size, verticalalignment='top')
        ax.figure.canvas.draw()
    
    def reset_camera(self):
        """Reset the camera view"""
        ax = self.canvas_3d.axes
        ax.view_init(elev=30, azim=45)  # Set a standard 3D view
        ax.figure.canvas.draw()
    
    def add_bounding_box(self):
        """Add a bounding box to the 3D plot"""
        # This is a simplified version - Matplotlib doesn't have direct bounding box
        # but we can add grid lines for similar effect
        ax = self.canvas_3d.axes
        ax.grid(True, alpha=0.3)
        ax.figure.canvas.draw()
    
    def set_background(self, color):
        """Set the background color"""
        ax = self.canvas_3d.axes
        ax.figure.set_facecolor(color)
        ax.set_facecolor(color)
        ax.figure.canvas.draw()

# --- Main Application ---

class PumpDesignApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Centrifugal Pump Design Tool - Complete Edition")
        self.setGeometry(50, 50, 1600, 1000)
        
        # Initialize Backend Objects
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
        
        # State variables
        self.axis_limits = {'meridional': None, 'velocity': None, 'blade': None}
        self.dragging_point = None
        self.control_points = []
        
        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QHBoxLayout(central_widget)
        
        # Create Panels
        self.create_left_panel()
        self.create_right_panel()
        
        # Debounce Timer for Auto-Calculation
        self.recalculation_timer = QTimer(self)
        self.recalculation_timer.setSingleShot(True)
        self.recalculation_timer.setInterval(500)
        self.recalculation_timer.timeout.connect(self.run_calculation)
        
        self.connect_inputs_to_recalculation()

    def create_left_panel(self):
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        self.left_panel.setFixedWidth(350)
        
        # 1. Operating Conditions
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
        self.label_H = QLabel("Head (m):")
        self.label_n = QLabel("Speed (rpm):")
        self.label_dh = QLabel("Hub Dia (mm):")
        self.label_axial = QLabel("Axial Len (mm):")
        
        input_form.addRow(self.label_Q, self.input_Q)
        input_form.addRow(self.label_H, self.input_H)
        input_form.addRow(self.label_n, self.input_n)
        input_form.addRow("Stages:", self.input_stages)
        input_form.addRow(self.label_dh, self.input_dh)
        input_form.addRow(self.label_axial, self.input_axial_mm)
        input_form.addRow("Len Ratio (L/d2):", self.input_z_ratio)
        input_group.setLayout(input_form)
        left_layout.addWidget(input_group)
        
        # 2. Material & Blade Params
        mat_group = QGroupBox("Material & Blades")
        mat_form = QFormLayout()
        
        self.input_material = QComboBox()
        self.input_material.addItems(MATERIALS.keys())
        self.input_n_blades = QLineEdit("7")
        self.input_t_inlet = QLineEdit("3.0")
        self.input_t_outlet = QLineEdit("2.0")
        self.input_splitters = QLineEdit("0")
        
        # New Blade Design Inputs
        self.input_beta1_hub = QLineEdit("25")
        self.input_beta1_shroud = QLineEdit("35")
        self.input_beta2_hub = QLineEdit("55")
        self.input_beta2_shroud = QLineEdit("65")
        
        self.input_thickness_profile = QComboBox()
        self.input_thickness_profile.addItems(['linear', 'parabolic'])
        self.input_t_max = QLineEdit("4.0")
        self.input_t_max_pos = QLineEdit("0.5")
        
        self.input_le_shape = QComboBox()
        self.input_le_shape.addItems(['blunt', 'rounded'])
        self.input_te_shape = QComboBox()
        self.input_te_shape.addItems(['blunt', 'rounded'])

        mat_form.addRow("Material:", self.input_material)
        mat_form.addRow("Blades (Z):", self.input_n_blades)
        mat_form.addRow("Splitters:", self.input_splitters)
        
        mat_form.addRow(QLabel("--- Blade Angles (deg) ---"))
        
        # Inlet Angles
        inlet_angle_widget = QWidget()
        inlet_angle_layout = QHBoxLayout(inlet_angle_widget)
        inlet_angle_layout.addWidget(self.input_beta1_hub)
        inlet_angle_layout.addWidget(self.input_beta1_shroud)
        inlet_angle_layout.setContentsMargins(0,0,0,0)
        mat_form.addRow("Inlet (Hub/Shroud):", inlet_angle_widget)

        # Outlet Angles
        outlet_angle_widget = QWidget()
        outlet_angle_layout = QHBoxLayout(outlet_angle_widget)
        outlet_angle_layout.addWidget(self.input_beta2_hub)
        outlet_angle_layout.addWidget(self.input_beta2_shroud)
        outlet_angle_layout.setContentsMargins(0,0,0,0)
        mat_form.addRow("Outlet (Hub/Shroud):", outlet_angle_widget)

        mat_form.addRow(QLabel("--- Blade Thickness (mm) ---"))
        
        # Thickness Inlet/Outlet
        thickness_inout_widget = QWidget()
        thickness_inout_layout = QHBoxLayout(thickness_inout_widget)
        thickness_inout_layout.addWidget(self.input_t_inlet)
        thickness_inout_layout.addWidget(self.input_t_outlet)
        thickness_inout_layout.setContentsMargins(0,0,0,0)
        mat_form.addRow("T_inlet / T_outlet:", thickness_inout_widget)

        mat_form.addRow("Profile:", self.input_thickness_profile)

        # Thickness Max
        thickness_max_widget = QWidget()
        thickness_max_layout = QHBoxLayout(thickness_max_widget)
        thickness_max_layout.addWidget(self.input_t_max)
        thickness_max_layout.addWidget(self.input_t_max_pos)
        thickness_max_layout.setContentsMargins(0,0,0,0)
        mat_form.addRow("T_max / Pos (0-1):", thickness_max_widget)

        mat_form.addRow(QLabel("--- Blade Edges ---"))
        mat_form.addRow("Leading Edge Shape:", self.input_le_shape)
        mat_form.addRow("Trailing Edge Shape:", self.input_te_shape)

        mat_group.setLayout(mat_form)
        left_layout.addWidget(mat_group)
        
        # 3. Bezier Controls - Enhanced for Optimization
        bezier_group = QGroupBox("Meridional Spline Control (Optimization)")
        bezier_form = QFormLayout()
        
        self.input_hub_p1_z = QLineEdit("0.3")
        self.input_hub_p1_r = QLineEdit("0.0")
        self.input_hub_p2_z = QLineEdit("1.0")
        self.input_hub_p2_r = QLineEdit("0.6")
        self.input_shroud_p1_z = QLineEdit("0.36")
        self.input_shroud_p1_r = QLineEdit("0.0")
        self.input_shroud_p2_z = QLineEdit("0.95")
        self.input_shroud_p2_r = QLineEdit("0.6")
        
        # Hub Row
        h_layout = QHBoxLayout()
        h_layout.addWidget(QLabel("Hub P1 (z,r):"))
        h_layout.addWidget(self.input_hub_p1_z)
        h_layout.addWidget(self.input_hub_p1_r)
        bezier_form.addRow(h_layout)
        
        h_layout2 = QHBoxLayout()
        h_layout2.addWidget(QLabel("Hub P2 (z,r):"))
        h_layout2.addWidget(self.input_hub_p2_z)
        h_layout2.addWidget(self.input_hub_p2_r)
        bezier_form.addRow(h_layout2)
        
        # Shroud Row
        s_layout = QHBoxLayout()
        s_layout.addWidget(QLabel("Shr P1 (z,r):"))
        s_layout.addWidget(self.input_shroud_p1_z)
        s_layout.addWidget(self.input_shroud_p1_r)
        bezier_form.addRow(s_layout)
        
        s_layout2 = QHBoxLayout()
        s_layout2.addWidget(QLabel("Shr P2 (z,r):"))
        s_layout2.addWidget(self.input_shroud_p2_z)
        s_layout2.addWidget(self.input_shroud_p2_r)
        bezier_form.addRow(s_layout2)
        
        # Optimization Presets
        preset_layout = QHBoxLayout()
        self.btn_preset_standard = QPushButton("Standard")
        self.btn_preset_high_flow = QPushButton("High Flow")
        self.btn_preset_low_nps = QPushButton("Low NPSH")
        self.btn_preset_optimized = QPushButton("Optimized")
        
        self.btn_preset_standard.clicked.connect(self.set_preset_standard)
        self.btn_preset_high_flow.clicked.connect(self.set_preset_high_flow)
        self.btn_preset_low_nps.clicked.connect(self.set_preset_low_nps)
        self.btn_preset_optimized.clicked.connect(self.set_preset_optimized)
        
        preset_layout.addWidget(self.btn_preset_standard)
        preset_layout.addWidget(self.btn_preset_high_flow)
        preset_layout.addWidget(self.btn_preset_low_nps)
        preset_layout.addWidget(self.btn_preset_optimized)
        
        bezier_form.addRow("Presets:", preset_layout)
        
        bezier_group.setLayout(bezier_form)
        left_layout.addWidget(bezier_group)
        
        # 4. Action Buttons
        self.btn_calc = QPushButton("Calculate Design")
        self.btn_calc.clicked.connect(self.run_calculation)
        self.btn_calc.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        left_layout.addWidget(self.btn_calc)
        
        self.btn_blade = QPushButton("Generate Blade Geometry")
        self.btn_blade.clicked.connect(self.generate_blade_geometry)
        self.btn_blade.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 8px;")
        left_layout.addWidget(self.btn_blade)
        
        # 5. Quick Results Area
        self.results_label = QLabel("Ready.")
        self.results_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.results_label.setWordWrap(True)
        scroll = QScrollArea()
        scroll.setWidget(self.results_label)
        scroll.setWidgetResizable(True)
        left_layout.addWidget(scroll)
        
        self.main_layout.addWidget(self.left_panel)

    def create_right_panel(self):
        self.tabs = QTabWidget()
        
        # Tab 1: Meridional View
        self.tab_meridional = QWidget()
        l_merid = QVBoxLayout(self.tab_meridional)
        self.canvas_meridional = MplCanvas(self, width=6, height=6)
        self.toolbar_meridional = NavigationToolbar(self.canvas_meridional, self)
        l_merid.addWidget(self.toolbar_meridional)
        l_merid.addWidget(self.canvas_meridional)
        self.tabs.addTab(self.tab_meridional, "Meridional View")
        
        # Tab 2: Velocity Triangles
        self.tab_velocity = QWidget()
        l_vel = QVBoxLayout(self.tab_velocity)
        self.canvas_velocity = MplCanvas(self, width=6, height=5)
        l_vel.addWidget(self.canvas_velocity)
        self.tabs.addTab(self.tab_velocity, "Velocity Triangles")
        
        # Tab 3: Blade Profile
        self.tab_blade = QWidget()
        l_blade = QVBoxLayout(self.tab_blade)
        self.canvas_blade = MplCanvas(self, width=6, height=5)
        l_blade.addWidget(self.canvas_blade)
        self.tabs.addTab(self.tab_blade, "Blade Profile")
        
        # Tab 4: 3D View
        self.tab_3d = QWidget()
        l_3d = QVBoxLayout(self.tab_3d)
        
        # 3D View Controls - Enhanced
        ctrl_3d = QVBoxLayout()
        
        # Row 1: Main controls
        row1 = QHBoxLayout()
        self.btn_3d_view = QPushButton("Refresh 3D View")
        self.btn_3d_view.clicked.connect(self.plot_3d)
        self.btn_3d_view.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 5px;")
        self.btn_meridional_section = QPushButton("Meridional Section")
        self.btn_meridional_section.clicked.connect(self.plot_meridional_section)
        self.chk_all_blades = QCheckBox("Show All Blades")
        self.chk_all_blades.setChecked(True)
        self.chk_all_blades.stateChanged.connect(self.plot_3d)
        
        row1.addWidget(self.btn_3d_view)
        row1.addWidget(self.btn_meridional_section)
        row1.addWidget(self.chk_all_blades)
        row1.addStretch()
        ctrl_3d.addLayout(row1)
        
        # Row 2: Preset view angles
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Preset Views:"))
        
        self.btn_view_iso = QPushButton("Isometric")
        self.btn_view_iso.clicked.connect(lambda: self.set_3d_view(30, 45))
        self.btn_view_iso.setMaximumWidth(80)
        
        self.btn_view_top = QPushButton("Top")
        self.btn_view_top.clicked.connect(lambda: self.set_3d_view(90, 0))
        self.btn_view_top.setMaximumWidth(80)
        
        self.btn_view_side = QPushButton("Side")
        self.btn_view_side.clicked.connect(lambda: self.set_3d_view(0, 0))
        self.btn_view_side.setMaximumWidth(80)
        
        self.btn_view_front = QPushButton("Front")
        self.btn_view_front.clicked.connect(lambda: self.set_3d_view(0, 90))
        self.btn_view_front.setMaximumWidth(80)
        
        row2.addWidget(self.btn_view_iso)
        row2.addWidget(self.btn_view_top)
        row2.addWidget(self.btn_view_side)
        row2.addWidget(self.btn_view_front)
        row2.addStretch()
        ctrl_3d.addLayout(row2)
        
        l_3d.addLayout(ctrl_3d)
        
        self.canvas_3d = PyVistaWidget(self)
        l_3d.addWidget(self.canvas_3d)
        self.tabs.addTab(self.tab_3d, "3D View")
        
        # Tab 5: Calculations Report
        self.tab_calc = QWidget()
        l_calc = QVBoxLayout(self.tab_calc)
        self.calc_text = QTextEdit()
        self.calc_text.setReadOnly(True)
        self.calc_text.setFontFamily("Courier New")
        self.btn_export_doc = QPushButton("Export Calculation Sheet (Word)")
        self.btn_export_doc.clicked.connect(self.export_calculations_doc)
        l_calc.addWidget(self.calc_text)
        l_calc.addWidget(self.btn_export_doc)
        self.tabs.addTab(self.tab_calc, "Calculations")
        
        # Tab 6: Performance
        self.tab_perf = QWidget()
        l_perf = QVBoxLayout(self.tab_perf)
        self.canvas_perf = MplCanvas(self, width=8, height=6)
        l_perf.addWidget(self.canvas_perf)
        self.tabs.addTab(self.tab_perf, "Performance")
        
        # Tab 7: Optimization
        self.create_optimization_tab()
        
        # Tab 8: Validation
        self.create_validation_tab()
        
        # Tab 9: Library
        self.create_library_tab()
        
        # Tab 10: Export
        self.create_export_tab()
        
        self.main_layout.addWidget(self.tabs)

        # Connect Matplotlib Events for Meridional Dragging
        self.canvas_meridional.mpl_connect('button_press_event', self.on_meridional_press)
        self.canvas_meridional.mpl_connect('button_release_event', self.on_meridional_release)
        self.canvas_meridional.mpl_connect('motion_notify_event', self.on_meridional_motion)

    def create_optimization_tab(self):
        self.tab_opt = QWidget()
        l_opt = QVBoxLayout(self.tab_opt)
        
        ctrl_layout = QHBoxLayout()
        self.btn_run_opt = QPushButton("Run Efficiency Optimization")
        self.btn_run_opt.clicked.connect(self.run_optimization)
        self.btn_run_multi = QPushButton("Multi-Objective Optimization")
        self.btn_run_multi.clicked.connect(self.run_multi_optimization)
        self.btn_apply_opt = QPushButton("Apply Optimal Design")
        self.btn_apply_opt.clicked.connect(self.apply_optimal_design)
        
        ctrl_layout.addWidget(self.btn_run_opt)
        ctrl_layout.addWidget(self.btn_run_multi)
        ctrl_layout.addWidget(self.btn_apply_opt)
        l_opt.addLayout(ctrl_layout)
        
        self.opt_results = QTextEdit()
        self.opt_results.setReadOnly(True)
        self.opt_results.setFontFamily("Courier New")
        self.opt_results.setMaximumHeight(150)
        l_opt.addWidget(self.opt_results)
        
        self.canvas_opt = MplCanvas(self, width=6, height=4)
        l_opt.addWidget(self.canvas_opt)
        
        self.tabs.addTab(self.tab_opt, "Optimization")

    def create_validation_tab(self):
        self.tab_val = QWidget()
        l_val = QVBoxLayout(self.tab_val)
        
        self.btn_validate = QPushButton("Run Design Validation")
        self.btn_validate.clicked.connect(self.run_validation)
        l_val.addWidget(self.btn_validate)
        
        self.val_results = QTextEdit()
        self.val_results.setReadOnly(True)
        self.val_results.setFontFamily("Courier New")
        l_val.addWidget(self.val_results)
        
        self.tabs.addTab(self.tab_val, "Validation")

    def create_library_tab(self):
        self.tab_lib = QWidget()
        l_lib = QVBoxLayout(self.tab_lib)
        
        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save Design")
        self.btn_save.clicked.connect(self.save_design)
        self.btn_load = QPushButton("Load Design")
        self.btn_load.clicked.connect(self.load_design)
        self.btn_list = QPushButton("List All Designs")
        self.btn_list.clicked.connect(self.list_designs)
        
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_load)
        btn_layout.addWidget(self.btn_list)
        l_lib.addLayout(btn_layout)
        
        self.lib_results = QTextEdit()
        self.lib_results.setReadOnly(True)
        self.lib_results.setFontFamily("Courier New")
        l_lib.addWidget(self.lib_results)
        
        self.tabs.addTab(self.tab_lib, "Library")

    def create_export_tab(self):
        self.tab_exp = QWidget()
        l_exp = QVBoxLayout(self.tab_exp)
        
        # 1. Coordinate Export
        grp_coord = QGroupBox("Coordinates & CAD")
        l_coord = QHBoxLayout()
        self.btn_exp_csv = QPushButton("Export CSV (Coords)")
        self.btn_exp_csv.clicked.connect(self.export_csv)
        self.btn_exp_dxf = QPushButton("Export DXF (2D)")
        self.btn_exp_dxf.clicked.connect(self.export_dxf)
        self.btn_exp_step = QPushButton("Export STEP (3D)")
        self.btn_exp_step.clicked.connect(self.export_step)
        self.btn_exp_stl = QPushButton("Export STL (Mesh)")
        self.btn_exp_stl.clicked.connect(self.export_stl)
        
        l_coord.addWidget(self.btn_exp_csv)
        l_coord.addWidget(self.btn_exp_dxf)
        l_coord.addWidget(self.btn_exp_step)
        l_coord.addWidget(self.btn_exp_stl)
        grp_coord.setLayout(l_coord)
        l_exp.addWidget(grp_coord)
        
        # 2. CFD Export
        grp_cfd = QGroupBox("CFD Export")
        l_cfd = QHBoxLayout()
        self.btn_exp_fluent = QPushButton("ANSYS Fluent (.msh)")
        self.btn_exp_fluent.clicked.connect(self.export_fluent)
        self.btn_exp_openfoam = QPushButton("OpenFOAM Case")
        self.btn_exp_openfoam.clicked.connect(self.export_openfoam)
        
        l_cfd.addWidget(self.btn_exp_fluent)
        l_cfd.addWidget(self.btn_exp_openfoam)
        grp_cfd.setLayout(l_cfd)
        l_exp.addWidget(grp_cfd)
        
        # 3. Documentation
        grp_doc = QGroupBox("Documentation")
        l_doc = QHBoxLayout()
        self.btn_exp_pdf = QPushButton("Technical Drawing (PDF)")
        self.btn_exp_pdf.clicked.connect(self.export_pdf)
        l_doc.addWidget(self.btn_exp_pdf)
        grp_doc.setLayout(l_doc)
        l_exp.addWidget(grp_doc)
        
        self.exp_console = QTextEdit()
        self.exp_console.setReadOnly(True)
        self.exp_console.setMaximumHeight(200)
        l_exp.addWidget(self.exp_console)
        l_exp.addStretch()
        
        self.tabs.addTab(self.tab_exp, "Export")

    # --- Logic Methods ---

    def schedule_recalculation(self):
        if self.impeller:
            self.recalculation_timer.start()

    def connect_inputs_to_recalculation(self):
        inputs = [
            self.input_Q, self.input_H, self.input_n, self.input_stages, self.input_dh,
            self.input_axial_mm, self.input_z_ratio, self.input_n_blades,
            self.input_t_inlet, self.input_t_outlet, self.input_splitters,
            self.input_hub_p1_z, self.input_hub_p1_r, self.input_hub_p2_z, self.input_hub_p2_r,
            self.input_shroud_p1_z, self.input_shroud_p1_r, self.input_shroud_p2_z, self.input_shroud_p2_r,
            self.input_beta1_hub, self.input_beta1_shroud, self.input_beta2_hub, self.input_beta2_shroud,
            self.input_t_max, self.input_t_max_pos
        ]
        for inp in inputs:
            inp.textChanged.connect(self.schedule_recalculation)
        
        combos = [
            self.input_material, self.input_thickness_profile, self.input_le_shape, self.input_te_shape
        ]
        for combo in combos:
            combo.currentTextChanged.connect(self.schedule_recalculation)

    def on_unit_system_changed(self, system):
        unit_converter.set_unit_system(system)
        if system == "Imperial":
            self.label_Q.setText("Flow Rate (GPM):")
            self.label_H.setText("Head (ft):")
            self.label_dh.setText("Hub Dia (in):")
            self.label_axial.setText("Axial Len (in):")
        else:
            self.label_Q.setText("Flow Rate (m³/h):")
            self.label_H.setText("Head (m):")
            self.label_dh.setText("Hub Dia (mm):")
            self.label_axial.setText("Axial Len (mm):")

    def run_calculation(self):
        try:
            # Inputs
            Q_in = float(self.input_Q.text())
            H_in = float(self.input_H.text())
            n_in = float(self.input_n.text())
            stages = int(self.input_stages.text())
            dh_in = float(self.input_dh.text())
            
            # Conversion to SI
            Q_si = unit_converter.convert_flow_in_to_si(Q_in)
            H_si = unit_converter.convert_static_head_in_to_si(H_in)
            dh_si = unit_converter.convert_hub_dia_in_to_si(dh_in)
            
            # Revert flow to m3/h for Pump class constructor (it expects m3/h)
            # Pump class converts internally to m3/s, so we pass m3/h
            Q_m3h = Q_si * 3600 
            
            self.pump = CentrifugalPump(Q_m3h, H_si, n_in, stages, hub_dia_mm=dh_si*1000)
            self.impeller = Impeller(self.pump)
            self.impeller.calculate_main_dimensions()
            self.impeller.calculate_blade_angles()
            
            # Bezier Points
            axial_mm = self.input_axial_mm.text().strip()
            z_ratio = self.input_z_ratio.text().strip()
            
            hub_p1 = (float(self.input_hub_p1_z.text()), float(self.input_hub_p1_r.text()))
            hub_p2 = (float(self.input_hub_p2_z.text()), float(self.input_hub_p2_r.text()))
            shroud_p1 = (float(self.input_shroud_p1_z.text()), float(self.input_shroud_p1_r.text()))
            shroud_p2 = (float(self.input_shroud_p2_z.text()), float(self.input_shroud_p2_r.text()))
            
            if axial_mm:
                l_m = unit_converter.convert_length_in_to_si(float(axial_mm))
                self.impeller.generate_meridional_contour_independent(axial_length=l_m, hub_p1=hub_p1, hub_p2=hub_p2, shroud_p1=shroud_p1, shroud_p2=shroud_p2)
            else:
                ratio = float(z_ratio) if z_ratio else 0.4
                self.impeller.generate_meridional_contour_independent(axial_length_ratio=ratio, hub_p1=hub_p1, hub_p2=hub_p2, shroud_p1=shroud_p1, shroud_p2=shroud_p2)

            self.impeller.velocity_triangle['Z'] = int(self.input_n_blades.text())

            # Diffuser & Volute (Auto)
            self.diffuser = Diffuser(self.impeller)
            self.diffuser.generate_contour()
            self.volute = Volute(self.diffuser)
            self.volute.generate_contour()
            
            # Update UI
            self.update_results_summary()
            self.plot_meridional()
            self.plot_velocity()
            self.update_calculation_report()
            self.update_performance_plot()
            
        except Exception as e:
            self.results_label.setText(f"Error: {str(e)}")
            print(e)

    def generate_blade_geometry(self):
        if not self.impeller: return
        try:
            self.blade_design = BladeDesign(self.impeller)
            
            # Read new UI values
            b1h = float(self.input_beta1_hub.text())
            b1s = float(self.input_beta1_shroud.text())
            b2h = float(self.input_beta2_hub.text())
            b2s = float(self.input_beta2_shroud.text())
            self.blade_design.calculate_blade_angles_distribution(
                beta1_hub_deg=b1h, beta1_shroud_deg=b1s,
                beta2_hub_deg=b2h, beta2_shroud_deg=b2s
            )

            t_in = float(self.input_t_inlet.text())
            t_out = float(self.input_t_outlet.text())
            profile = self.input_thickness_profile.currentText()
            t_max = float(self.input_t_max.text()) if self.input_t_max.text() else None
            t_max_pos = float(self.input_t_max_pos.text()) if self.input_t_max_pos.text() else 0.5
            self.blade_design.calculate_blade_thickness(
                t_inlet_mm=t_in, t_outlet_mm=t_out,
                profile=profile, t_max_mm=t_max, t_max_pos=t_max_pos
            )
            
            self.blade_design.calculate_wrap_angle()
            self.blade_design.generate_blade_camber_line()

            le_shape = self.input_le_shape.currentText()
            te_shape = self.input_te_shape.currentText()
            self.blade_design.generate_lofted_blade_surface(le_shape=le_shape, te_shape=te_shape)
            
            self.blade_design.generate_blade_surface(n_blades=int(self.input_n_blades.text()))
            self.blade_design.calculate_blade_loading()
            
            self.plot_blade_profile()
            self.plot_3d()
            self.results_label.setText(self.results_label.text() + "\nBlades Generated with custom parameters!")
        except Exception as e:
            self.results_label.setText(f"Blade Error: {str(e)}")

    def update_results_summary(self):
        d1 = self.impeller.dimensions['d1'] * 1000
        d2 = self.impeller.dimensions['d2'] * 1000
        b2 = self.impeller.dimensions['b2'] * 1000
        nq = self.impeller.dimensions['nq']
        beta1 = self.impeller.velocity_triangle['beta1']
        beta2 = self.impeller.velocity_triangle['beta2']
        
        txt = f"nq: {nq:.1f}\n"
        txt += f"d1: {d1:.1f} mm\n"
        txt += f"d2: {d2:.1f} mm\n"
        txt += f"b2: {b2:.1f} mm\n"
        txt += f"β1: {beta1:.1f}°\n"
        txt += f"β2: {beta2:.1f}°"
        self.results_label.setText(txt)

    # --- Plotting ---

    def plot_meridional(self):
        ax = self.canvas_meridional.axes
        ax.cla()
        
        # Curves
        hub = self.impeller.hub_curve * 1000
        shroud = self.impeller.shroud_curve * 1000
        ax.plot(hub[:,0], hub[:,1], 'b-', label='Hub', linewidth=2)
        ax.plot(shroud[:,0], shroud[:,1], 'g-', label='Shroud', linewidth=2)
        
        # Inlet/Outlet
        p_hub = self.impeller.P_hub * 1000
        p_shroud = self.impeller.P_shroud * 1000
        ax.plot([p_hub[0,0], p_shroud[0,0]], [p_hub[0,1], p_shroud[0,1]], 'k--')
        ax.plot([p_hub[-1,0], p_shroud[-1,0]], [p_hub[-1,1], p_shroud[-1,1]], 'r--')
        
        # Add data labels at key points
        # Inlet
        ax.annotate(f'Inlet\nAxial: {p_hub[0,0]:.1f}mm\nRadial: {p_hub[0,1]:.1f}mm',
                   xy=(p_hub[0,0], p_hub[0,1]), xytext=(10, 10),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightblue', alpha=0.7))
        
        # Outlet
        ax.annotate(f'Outlet\nAxial: {p_hub[-1,0]:.1f}mm\nRadial: {p_hub[-1,1]:.1f}mm',
                   xy=(p_hub[-1,0], p_hub[-1,1]), xytext=(-50, 20),
                   textcoords='offset points', ha='right', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightgreen', alpha=0.7))
        
        # Control Points (Interactive)
        self.control_points = []
        # Connect control points with dashed lines for visibility
        ax.plot([p_hub[0,0], p_hub[1,0], p_hub[2,0], p_hub[3,0]],
                [p_hub[0,1], p_hub[1,1], p_hub[2,1], p_hub[3,1]], 'r--', alpha=0.3, label='Hub Ctrl')
        ax.plot([p_shroud[0,0], p_shroud[1,0], p_shroud[2,0], p_shroud[3,0]],
                [p_shroud[0,1], p_shroud[1,1], p_shroud[2,1], p_shroud[3,1]], 'g--', alpha=0.3, label='Shroud Ctrl')

        for pt in [p_hub[1], p_hub[2]]:
            p, = ax.plot(pt[0], pt[1], 'ro', markersize=10, picker=10, markeredgecolor='black')
            self.control_points.append(p)
        for pt in [p_shroud[1], p_shroud[2]]:
            p, = ax.plot(pt[0], pt[1], 'gs', markersize=10, picker=10, markeredgecolor='black')
            self.control_points.append(p)
            
        ax.text(0.05, 0.95, "Drag red/green points to adjust shape", transform=ax.transAxes,
                fontsize=10, bbox=dict(boxstyle="round", fc="white", alpha=0.8))

        # Diffuser/Volute (Hidden as per user request)
        # if self.diffuser.contour:
        #     ax.plot(self.diffuser.contour['hub'][:,0]*1000, self.diffuser.contour['hub'][:,1]*1000, 'c-')
        #     ax.plot(self.diffuser.contour['shroud'][:,0]*1000, self.diffuser.contour['shroud'][:,1]*1000, 'm-')
        
        # if self.volute.contour is not None:
        #      ax.plot(self.volute.contour[:,0]*1000, self.volute.contour[:,1]*1000, 'k-', linewidth=1)

        ax.axis('equal')
        ax.grid(True)
        ax.set_xlabel('Axial (mm)')
        ax.set_ylabel('Radial (mm)')
        self.canvas_meridional.draw()
        os.makedirs('Images', exist_ok=True)
        self.canvas_meridional.figure.savefig("Images/meridional_view.png")

    def on_meridional_press(self, event):
        if event.inaxes != self.canvas_meridional.axes: return
        for i, p in enumerate(self.control_points):
            contains, _ = p.contains(event)
            if contains:
                self.dragging_point = i
                break

    def on_meridional_release(self, event):
        self.dragging_point = None

    def on_meridional_motion(self, event):
        if self.dragging_point is None or event.inaxes != self.canvas_meridional.axes: return
        
        # Logic to map mouse position back to normalized Bezier parameters
        d2 = self.impeller.dimensions['d2'] * 1000
        z_len = self.impeller.P_hub[-1,0] * 1000
        
        x, y = event.xdata, event.ydata
        
        # Mapping specific points (Indices 0,1 are Hub P1, P2; 2,3 are Shroud P1, P2)
        if self.dragging_point == 0: # Hub P1
            z_norm = x / z_len
            # R normalization: map from actual radius to normalized factor
            r_in = self.impeller.dh/2 * 1000
            r_out = d2/2
            r_norm = (y - r_in) / (r_out - r_in)
            self.input_hub_p1_z.setText(f"{max(0.1, min(0.9, z_norm)):.3f}")
            self.input_hub_p1_r.setText(f"{max(0.0, min(1.0, r_norm)):.3f}")
            
        elif self.dragging_point == 1: # Hub P2
            z_norm = x / z_len
            r_in = self.impeller.dh/2 * 1000
            r_out = d2/2
            r_norm = (y - r_in) / (r_out - r_in)
            self.input_hub_p2_z.setText(f"{max(0.5, min(1.0, z_norm)):.3f}")
            self.input_hub_p2_r.setText(f"{max(0.3, min(0.8, r_norm)):.3f}")
            
        elif self.dragging_point == 2: # Shroud P1
            z_norm = x / z_len
            r_in = self.impeller.ds/2 * 1000  # Shroud starts from suction diameter
            r_out = d2/2
            r_norm = (y - r_in) / (r_out - r_in)
            self.input_shroud_p1_z.setText(f"{max(0.1, min(0.95, z_norm)):.3f}")
            self.input_shroud_p1_r.setText(f"{max(0.0, min(1.0, r_norm)):.3f}")
            
        elif self.dragging_point == 3: # Shroud P2
            z_norm = x / z_len
            r_in = self.impeller.ds/2 * 1000
            r_out = d2/2
            r_norm = (y - r_in) / (r_out - r_in)
            self.input_shroud_p2_z.setText(f"{max(0.5, min(0.98, z_norm)):.3f}")
            self.input_shroud_p2_r.setText(f"{max(0.3, min(0.9, r_norm)):.3f}")
        
        # Trigger recalc
        self.run_calculation()

    # --- Optimization Presets ---
    
    def set_preset_standard(self):
        """Standard meridional contour for general applications"""
        self.input_hub_p1_z.setText("0.30")
        self.input_hub_p1_r.setText("0.00")
        self.input_hub_p2_z.setText("1.00")
        self.input_hub_p2_r.setText("0.60")
        self.input_shroud_p1_z.setText("0.36")
        self.input_shroud_p1_r.setText("0.00")
        self.input_shroud_p2_z.setText("0.95")
        self.input_shroud_p2_r.setText("0.60")
        self.run_calculation()
        
    def set_preset_high_flow(self):
        """High flow meridional contour - more gradual curvature"""
        self.input_hub_p1_z.setText("0.35")
        self.input_hub_p1_r.setText("0.00")
        self.input_hub_p2_z.setText("1.00")
        self.input_hub_p2_r.setText("0.50")
        self.input_shroud_p1_z.setText("0.40")
        self.input_shroud_p1_r.setText("0.00")
        self.input_shroud_p2_z.setText("0.98")
        self.input_shroud_p2_r.setText("0.55")
        self.run_calculation()
        
    def set_preset_low_nps(self):
        """Low NPSH meridional contour - optimized for suction performance"""
        self.input_hub_p1_z.setText("0.25")
        self.input_hub_p1_r.setText("0.00")
        self.input_hub_p2_z.setText("0.95")
        self.input_hub_p2_r.setText("0.65")
        self.input_shroud_p1_z.setText("0.30")
        self.input_shroud_p1_r.setText("0.00")
        self.input_shroud_p2_z.setText("0.92")
        self.input_shroud_p2_r.setText("0.65")
        self.run_calculation()
        
    def set_preset_optimized(self):
        """Optimized meridional contour - balanced performance"""
        self.input_hub_p1_z.setText("0.32")
        self.input_hub_p1_r.setText("0.05")
        self.input_hub_p2_z.setText("0.98")
        self.input_hub_p2_r.setText("0.58")
        self.input_shroud_p1_z.setText("0.38")
        self.input_shroud_p1_r.setText("0.02")
        self.input_shroud_p2_z.setText("0.96")
        self.input_shroud_p2_r.setText("0.62")
        self.run_calculation()

    def plot_velocity(self):
        self.impeller.plot_velocity_triangles() # This saves a file, we want to plot on canvas
        # Custom implementation for canvas
        ax = self.canvas_velocity.axes
        ax.cla()
        vt = self.impeller.velocity_triangle
        if not vt: return
        
        u1, cm1, u2, cm2, cu2 = vt['u1'], vt['cm1'], vt['u2'], vt['cm2'], vt['cu2']
        
        # Inlet
        ax.quiver(0, 0, u1, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u1')
        ax.quiver(0, 0, 0, cm1, angles='xy', scale_units='xy', scale=1, color='r', label='c1')
        ax.quiver(u1, 0, -u1, cm1, angles='xy', scale_units='xy', scale=1, color='g', label='w1')
        
        # Add data labels for inlet triangle
        ax.annotate(f'u1 = {u1:.2f} m/s', xy=(u1/2, 0), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightblue', alpha=0.7))
        ax.annotate(f'cm1 = {cm1:.2f} m/s', xy=(0, cm1/2), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightcoral', alpha=0.7))
        ax.annotate(f'w1 = {math.sqrt(u1**2 + cm1**2):.2f} m/s', xy=(u1/2, cm1/2), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightgreen', alpha=0.7))
        
        # Outlet (offset)
        off = u1 * 1.5
        ax.quiver(off, 0, u2, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u2')
        ax.quiver(off, 0, cu2, cm2, angles='xy', scale_units='xy', scale=1, color='r', label='c2')
        ax.quiver(off+u2, 0, cu2-u2, cm2, angles='xy', scale_units='xy', scale=1, color='g', label='w2')
        
        # Add data labels for outlet triangle
        ax.annotate(f'u2 = {u2:.2f} m/s', xy=(off + u2/2, 0), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightblue', alpha=0.7))
        ax.annotate(f'cu2 = {cu2:.2f} m/s', xy=(off + cu2/2, cm2/2), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightcoral', alpha=0.7))
        ax.annotate(f'cm2 = {cm2:.2f} m/s', xy=(off + cu2, cm2/2), xytext=(5, 5),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightgreen', alpha=0.7))
        
        ax.set_aspect('equal', adjustable='box')
        ax.grid(True)
        ax.legend()
        self.canvas_velocity.draw()

    def plot_blade_profile(self):
        """Plot blade profile in cylindrical coordinates (Theta-R)"""
        ax = self.canvas_blade.axes
        ax.cla()
        if not self.blade_design: return
        
        # Check if blade data exists
        if 'camber_r' not in self.blade_design.blade_data or 'camber_theta' not in self.blade_design.blade_data:
            ax.text(0.5, 0.5, 'No blade data available.\nClick "Generate Blade Geometry" first.', 
                   ha='center', va='center', transform=ax.transAxes, fontsize=12, color='red')
            self.canvas_blade.draw()
            return
        
        r = self.blade_design.blade_data['camber_r'] * 1000
        theta = self.blade_design.blade_data['camber_theta']
        
        # Plot camber line in polar coordinates
        ax.plot(theta, r, 'b-', linewidth=2.5, label='Camber Line', marker='o', markersize=3, markevery=max(1, len(theta)//15))
        
        # Add pressure and suction surfaces if available
        if 'pressure_r' in self.blade_design.blade_data and 'pressure_theta' in self.blade_design.blade_data:
            p_r = self.blade_design.blade_data['pressure_r'] * 1000
            p_theta = self.blade_design.blade_data['pressure_theta']
            ax.plot(p_theta, p_r, 'r--', linewidth=1.5, label='Pressure Side', alpha=0.7)
        
        if 'suction_r' in self.blade_design.blade_data and 'suction_theta' in self.blade_design.blade_data:
            s_r = self.blade_design.blade_data['suction_r'] * 1000
            s_theta = self.blade_design.blade_data['suction_theta']
            ax.plot(s_theta, s_r, 'g:', linewidth=1.5, label='Suction Side', alpha=0.7)
        
        ax.set_xlabel('Blade Angle θ (rad)', fontsize=10, fontweight='bold')
        ax.set_ylabel('Radius (mm)', fontsize=10, fontweight='bold')
        ax.set_title('Blade Profile (Cylindrical Coordinates)', fontsize=11, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_aspect('auto')
        self.canvas_blade.draw()
        os.makedirs('Images', exist_ok=True)
        self.canvas_blade.figure.savefig("Images/blade_profile.png")

    def plot_meridional_section(self):
        """Plot meridional plane (R-Z) cross-section of impeller"""
        ax = self.canvas_blade.axes
        ax.cla()
        if not self.impeller: return
        
        # Plot hub and shroud curves in meridional plane
        hub = self.impeller.hub_curve * 1000
        shroud = self.impeller.shroud_curve * 1000
        
        ax.plot(hub[:, 0], hub[:, 1], 'b-', linewidth=2.5, label='Hub')
        ax.plot(shroud[:, 0], shroud[:, 1], 'g-', linewidth=2.5, label='Shroud')
        ax.fill_between(hub[:, 0], hub[:, 1], shroud[:, 1], alpha=0.1, color='gray')
        
        # Add inlet/outlet annotations
        inlet_z = hub[0, 0]
        outlet_z = hub[-1, 0]
        inlet_r_hub = hub[0, 1]
        inlet_r_shroud = shroud[0, 1]
        outlet_r_hub = hub[-1, 1]
        outlet_r_shroud = shroud[-1, 1]
        
        # Draw inlet/outlet boundaries
        ax.plot([inlet_z, inlet_z], [inlet_r_hub, inlet_r_shroud], 'r--', linewidth=1.5, label='Inlet')
        ax.plot([outlet_z, outlet_z], [outlet_r_hub, outlet_r_shroud], 'orange', linestyle='--', linewidth=1.5, label='Outlet')
        
        # Add dimension labels
        ax.text(inlet_z, (inlet_r_hub + inlet_r_shroud)/2, f'  β₁={self.impeller.velocity_triangle["beta1"]:.1f}°', fontsize=9)
        ax.text(outlet_z, (outlet_r_hub + outlet_r_shroud)/2, f'  β₂={self.impeller.velocity_triangle["beta2"]:.1f}°', fontsize=9)
        
        ax.set_xlabel('Axial Position Z (mm)', fontsize=10, fontweight='bold')
        ax.set_ylabel('Radius R (mm)', fontsize=10, fontweight='bold')
        ax.set_title('Meridional Section (R-Z Plane)', fontsize=11, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal', adjustable='box')
        self.canvas_blade.draw()

    def plot_3d(self):
        if not self.blade_design or 'all_blades_lofted' not in self.blade_design.blade_data:
            self.results_label.setText("Blade geometry not generated. Please click 'Generate Blade Geometry'.")
            return

        ax = self.canvas_3d.plotter()
        ax.cla()
        
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        
        # Plot Hub & Shroud surfaces of revolution
        hub_orig = self.impeller.hub_curve * 1000
        shroud_orig = self.impeller.shroud_curve * 1000
        n_theta = 40
        theta = np.linspace(0, 2 * np.pi, n_theta)
        
        hub_z, hub_r = hub_orig[:, 0], hub_orig[:, 1]
        Z_hub, THETA_hub = np.meshgrid(hub_z, theta)
        X_hub = np.cos(THETA_hub) * np.meshgrid(hub_r, theta)[0]
        Y_hub = np.sin(THETA_hub) * np.meshgrid(hub_r, theta)[0]
        ax.plot_surface(X_hub, Y_hub, Z_hub, color='gray', alpha=0.15)

        shroud_z, shroud_r = shroud_orig[:, 0], shroud_orig[:, 1]
        Z_shroud, THETA_shroud = np.meshgrid(shroud_z, theta)
        X_shroud = np.cos(THETA_shroud) * np.meshgrid(shroud_r, theta)[0]
        Y_shroud = np.sin(THETA_shroud) * np.meshgrid(shroud_r, theta)[0]
        ax.plot_surface(X_shroud, Y_shroud, Z_shroud, color='gray', alpha=0.15)

        # Get the lofted blade data
        all_blades_lofted = self.blade_design.blade_data['all_blades_lofted']
        
        show_all = self.chk_all_blades.isChecked()
        blades_to_plot = all_blades_lofted if show_all else all_blades_lofted[:1]
        
        cmap = plt.cm.viridis(np.linspace(0, 1, len(blades_to_plot)))

        for i, blade_sections in enumerate(blades_to_plot):
            color = cmap[i]
            
            # Loft between the sections
            for j in range(len(blade_sections) - 1):
                sec1 = blade_sections[j]
                sec2 = blade_sections[j+1]
                
                # Create polygons for pressure side surface
                verts_p = []
                for k in range(len(sec1['p_x']) - 1):
                    poly = [
                        (sec1['p_x'][k]*1000, sec1['p_y'][k]*1000, sec1['z'][k]*1000),
                        (sec2['p_x'][k]*1000, sec2['p_y'][k]*1000, sec2['z'][k]*1000),
                        (sec2['p_x'][k+1]*1000, sec2['p_y'][k+1]*1000, sec2['z'][k+1]*1000),
                        (sec1['p_x'][k+1]*1000, sec1['p_y'][k+1]*1000, sec1['z'][k+1]*1000)
                    ]
                    verts_p.append(poly)
                ax.add_collection3d(Poly3DCollection(verts_p, facecolors=color, linewidths=0.2, edgecolors='black', alpha=0.6))
                
                # Create polygons for suction side surface
                verts_s = []
                for k in range(len(sec1['s_x']) - 1):
                    poly = [
                        (sec1['s_x'][k]*1000, sec1['s_y'][k]*1000, sec1['z'][k]*1000),
                        (sec2['s_x'][k]*1000, sec2['s_y'][k]*1000, sec2['z'][k]*1000),
                        (sec2['s_x'][k+1]*1000, sec2['s_y'][k+1]*1000, sec2['z'][k+1]*1000),
                        (sec1['s_x'][k+1]*1000, sec1['s_y'][k+1]*1000, sec1['z'][k+1]*1000)
                    ]
                    verts_s.append(poly)
                ax.add_collection3d(Poly3DCollection(verts_s, facecolors=color, linewidths=0.2, edgecolors='black', alpha=0.6))

            # Add cap for the blade tip (shroud side)
            tip_section = blade_sections[-1]
            verts_tip = []
            for k in range(len(tip_section['p_x']) - 1):
                poly = [
                    (tip_section['p_x'][k]*1000, tip_section['p_y'][k]*1000, tip_section['z'][k]*1000),
                    (tip_section['s_x'][k]*1000, tip_section['s_y'][k]*1000, tip_section['z'][k]*1000),
                    (tip_section['s_x'][k+1]*1000, tip_section['s_y'][k+1]*1000, tip_section['z'][k+1]*1000),
                    (tip_section['p_x'][k+1]*1000, tip_section['p_y'][k+1]*1000, tip_section['z'][k+1]*1000)
                ]
                verts_tip.append(poly)
            ax.add_collection3d(Poly3DCollection(verts_tip, facecolors=color*0.8, linewidths=0, alpha=0.7))


        ax.set_xlabel('X (mm)', fontsize=10, fontweight='bold')
        ax.set_ylabel('Y (mm)', fontsize=10, fontweight='bold')
        ax.set_zlabel('Z - Axial (mm)', fontsize=10, fontweight='bold')
        
        # Create informative title with design parameters
        title_str = f'3D Impeller View - {len(all_blades_lofted)} Blades | β₁={self.impeller.velocity_triangle["beta1"]:.1f}° | β₂={self.impeller.velocity_triangle["beta2"]:.1f}°'
        ax.set_title(title_str, fontsize=11, fontweight='bold', pad=20)
        
        # Fix axis scaling - convert to reasonable units
        xlim = ax.get_xlim()
        ylim = ax.get_ylim()
        zlim = ax.get_zlim()
        
        # Set equal aspect ratio for better visualization
        max_range = np.array([xlim[1]-xlim[0], ylim[1]-ylim[0], zlim[1]-zlim[0]]).max() / 2.0
        mid_x = (xlim[1]+xlim[0]) * 0.5
        mid_y = (ylim[1]+ylim[0]) * 0.5
        mid_z = (zlim[1]+zlim[0]) * 0.5
        
        ax.set_xlim(mid_x - max_range, mid_x + max_range)
        ax.set_ylim(mid_y - max_range, mid_y + max_range)
        ax.set_zlim(mid_z - max_range, mid_z + max_range)
        
        # Store current view for preset buttons
        self.current_view = (30, 45)
        ax.view_init(elev=self.current_view[0], azim=self.current_view[1])
        
        self.canvas_3d.render()
        os.makedirs('Images', exist_ok=True)
        self.canvas_3d.canvas_3d.figure.savefig("Images/3d_view.png")

    def set_3d_view(self, elev, azim):
        """Set 3D view to a preset angle"""
        if not hasattr(self, 'canvas_3d') or not self.canvas_3d:
            return
        
        ax = self.canvas_3d.plotter()
        ax.view_init(elev=elev, azim=azim)
        self.current_view = (elev, azim)
        self.canvas_3d.render()
        if not self.impeller: return
        ax = self.canvas_perf.axes
        ax.cla()
        
        perf = PerformanceAnalysis(self.impeller)
        Q, H = perf.calculate_hq_curve()
        eff = perf.calculate_efficiency_curve()
        
        # Store performance data for editing
        self.performance_data = {
            'Q': Q,
            'H': H,
            'eff': eff,
            'ax': ax
        }
        
        # Plot Head curve with data labels at key points
        head_line, = ax.plot(Q, H, 'b-', label='Head', linewidth=2, marker='o', markersize=4, markevery=max(1, len(Q)//10))
        
        # Plot Efficiency curve with data labels
        ax2 = ax.twinx()
        eff_line, = ax2.plot(Q, np.array(eff)*100, 'g-', label='Efficiency', linewidth=2, marker='s', markersize=4, markevery=max(1, len(Q)//10))
        
        # Add annotations for key points
        self.add_performance_annotations(ax, ax2, Q, H, eff)
        
        ax.set_xlabel('Flow (m³/h)')
        ax.set_ylabel('Head (m)', color='b')
        ax2.set_ylabel('Efficiency (%)', color='g')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper left')
        ax2.legend(loc='upper right')
        
        # Enable interactive editing
        ax.parent_widget = self
        ax.set_title('Click on curve points to edit (Interactive Mode)', fontsize=10, color='red')
        
        self.canvas_perf.draw()
        os.makedirs('Images', exist_ok=True)
        self.canvas_perf.figure.savefig("Images/performance_plot.png")

    def add_performance_annotations(self, ax, ax2, Q, H, eff):
        """Add annotations for key performance points"""
        # Best Efficiency Point
        bep_idx = np.argmax(eff)
        bep_Q = Q[bep_idx]
        bep_H = H[bep_idx]
        bep_eff = eff[bep_idx] * 100
        
        ax.annotate(f'BEP\nQ={bep_Q:.1f}\nH={bep_H:.1f}m',
                   xy=(bep_Q, bep_H), xytext=(10, 10),
                   textcoords='offset points', ha='left', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='yellow', alpha=0.7),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
        
        ax2.annotate(f'{bep_eff:.1f}%',
                   xy=(bep_Q, bep_eff), xytext=(10, -10),
                   textcoords='offset points', ha='left', va='top',
                   color='green', fontweight='bold')
        
        # Design Point
        design_Q = self.pump.Q_m3h
        design_H = np.interp(design_Q, Q, H)
        design_eff = np.interp(design_Q, Q, eff) * 100
        
        ax.annotate(f'Design\nQ={design_Q:.1f}\nH={design_H:.1f}m',
                   xy=(design_Q, design_H), xytext=(-50, 20),
                   textcoords='offset points', ha='right', va='bottom',
                   bbox=dict(boxstyle='round,pad=0.3', fc='lightblue', alpha=0.7),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
        
        ax2.annotate(f'{design_eff:.1f}%',
                   xy=(design_Q, design_eff), xytext=(-50, -20),
                   textcoords='offset points', ha='right', va='top',
                   color='green', fontweight='bold')
        
        # Shutoff Head
        shutoff_H = H[0]
        ax.annotate(f'Shutoff\nH={shutoff_H:.1f}m',
                   xy=(0, shutoff_H), xytext=(10, -10),
                   textcoords='offset points', ha='left', va='top',
                   bbox=dict(boxstyle='round,pad=0.3', fc='red', alpha=0.7),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))

    def on_canvas_click(self, event):
        """Handle click events for curve editing"""
        if not hasattr(self, 'performance_data') or not self.performance_data:
            return
            
        data = self.performance_data
        ax = data['ax']
        
        # Find nearest point on curves
        if event.inaxes == ax:
            x, y = event.xdata, event.ydata
            if x is None or y is None:
                return
                
            # Find nearest point on Head curve
            distances = np.sqrt((data['Q'] - x)**2 + (data['H'] - y)**2)
            head_idx = np.argmin(distances)
            min_dist = distances[head_idx]
            
            # Check if clicked near Head curve (threshold = 10 data units)
            if min_dist < 10:
                self.edit_performance_point('head', head_idx, x, y)
                return
                
        # Check Efficiency curve (on twin axis)
        if hasattr(ax, 'twinx_axes') and len(ax.twinx_axes) > 0:
            twin_ax = ax.twinx_axes[0]
            if event.inaxes == twin_ax:
                x, y = event.xdata, event.ydata
                if x is None or y is None:
                    return
                    
                # Find nearest point on Efficiency curve
                distances = np.sqrt((data['Q'] - x)**2 + (np.array(data['eff'])*100 - y)**2)
                eff_idx = np.argmin(distances)
                min_dist = distances[eff_idx]
                
                if min_dist < 10:
                    self.edit_performance_point('efficiency', eff_idx, x, y)

    def edit_performance_point(self, curve_type, idx, x, y):
        """Edit a performance curve point"""
        if not hasattr(self, 'performance_data'):
            return
            
        data = self.performance_data
        
        if curve_type == 'head':
            # Allow editing Head value
            new_H, ok = QInputDialog.getDouble(self, 'Edit Head',
                                             f'New Head at Q={x:.1f} m³/h:',
                                             data['H'][idx], 0, 1000, 2)
            if ok:
                data['H'][idx] = new_H
                self.update_performance_plot()
                
        elif curve_type == 'efficiency':
            # Allow editing Efficiency value
            new_eff, ok = QInputDialog.getDouble(self, 'Edit Efficiency',
                                               f'New Efficiency at Q={x:.1f} m³/h:',
                                               data['eff'][idx]*100, 0, 100, 1)
            if ok:
                data['eff'][idx] = new_eff / 100
                self.update_performance_plot()

    def update_calculation_report(self):
        """Update calculation report in the Calculations tab with detailed summary."""
        if not self.impeller:
            self.calc_text.setText("No impeller calculated yet. Design a pump first.")
            return
        
        try:
            # Create calculation report
            report = CalculationReport(
                pump=self.pump,
                impeller=self.impeller if hasattr(self, 'impeller') else None,
                blade_design=self.blade if hasattr(self, 'blade') else None,
                performance=self.performance if hasattr(self, 'performance') else None
            )
            
            # Get summary data
            summary = report.get_calculation_summary()
            
            # Format as readable text
            txt = ""
            txt += "="*70 + "\n"
            txt += "CENTRIFUGAL PUMP DESIGN - CALCULATION SUMMARY\n"
            txt += "="*70 + "\n\n"
            
            # Project info & units
            txt += "UNITS REFERENCE:\n"
            txt += "  Length: mm, m | Flow: m³/h, m³/s | Head: m | Speed: rpm\n"
            txt += "  Pressure: bar, Pa | Efficiency: % | Power: kW | Density: kg/m³\n"
            txt += "\n"
            
            # Design Parameters
            txt += "DESIGN POINT PARAMETERS:\n"
            txt += "-"*70 + "\n"
            design_params = summary['design_parameters']['parameters']
            for param_name, param_data in design_params.items():
                unit = param_data['unit']
                val = param_data['value']
                desc = param_data['description']
                txt += f"  {param_name:<35} {val:>12.3f} {unit:<15} # {desc}\n"
            txt += "\n"
            
            # Derived Parameters
            txt += "DERIVED PARAMETERS:\n"
            txt += "-"*70 + "\n"
            derived_params = summary['derived_parameters']['parameters']
            for param_name, param_data in derived_params.items():
                unit = param_data['unit']
                val = param_data['value']
                desc = param_data['description']
                txt += f"  {param_name:<35} {val:>12.3f} {unit:<15} # {desc}\n"
                if 'interpretation' in param_data:
                    txt += f"    → {param_data['interpretation']}\n"
            txt += "\n"
            
            # Pump Classification
            if 'pump_classification' in summary:
                txt += "PUMP CLASSIFICATION:\n"
                txt += "-"*70 + "\n"
                classif = summary['pump_classification']['parameters']
                for param_name, param_data in classif.items():
                    unit = param_data['unit']
                    val = param_data['value']
                    desc = param_data['description']
                    if unit == '-':
                        txt += f"  {param_name:<35} {str(val):<30}\n"
                        txt += f"    {desc}\n"
                    else:
                        txt += f"  {param_name:<35} {val:>12.3f} {unit:<15} # {desc}\n"
                txt += "\n"
            
            # Impeller Dimensions
            if 'status' not in summary['impeller_dimensions']:
                txt += "IMPELLER DIMENSIONS:\n"
                txt += "-"*70 + "\n"
                dims = summary['impeller_dimensions']['parameters']
                for param_name, param_data in dims.items():
                    unit = param_data['unit']
                    val = param_data['value']
                    desc = param_data['description']
                    txt += f"  {param_name:<35} {val:>12.2f} {unit:<15} # {desc}\n"
                txt += "\n"
            
            # Blade Geometry
            if 'status' not in summary['blade_geometry']:
                txt += "BLADE GEOMETRY:\n"
                txt += "-"*70 + "\n"
                blade = summary['blade_geometry']['parameters']
                for param_name, param_data in blade.items():
                    unit = param_data['unit']
                    val = param_data['value']
                    desc = param_data['description']
                    txt += f"  {param_name:<35} {val:>12} {unit:<15} # {desc}\n"
                txt += "\n"
            
            # Performance Metrics
            if 'status' not in summary['performance_metrics']:
                txt += "PERFORMANCE METRICS (at Design Point):\n"
                txt += "-"*70 + "\n"
                perf = summary['performance_metrics']['parameters']
                for param_name, param_data in perf.items():
                    unit = param_data['unit']
                    val = param_data['value']
                    desc = param_data['description']
                    txt += f"  {param_name:<35} {val:>12.2f} {unit:<15} # {desc}\n"
                txt += "\n"
            
            # Design Warnings & Recommendations
            if 'design_warnings' in summary:
                txt += "DESIGN WARNINGS & RECOMMENDATIONS:\n"
                txt += "-"*70 + "\n"
                warnings = summary['design_warnings']['warnings']
                for warning_text in warnings:
                    txt += f"  {warning_text}\n"
                txt += "\n"
            
            # Characteristic curves
            txt += "CHARACTERISTIC CURVES:\n"
            txt += "-"*70 + "\n"
            curves = summary['characteristic_curves']['curves']
            for curve_name, curve_data in curves.items():
                txt += f"  {curve_name}\n"
                txt += f"    {curve_data['description']}\n"
                if 'data_points' in curve_data:
                    txt += f"    {'Flow (m³/h)':<15} {'Head (m)':<15} {'Eff (%)':<15}\n"
                    for point in curve_data['data_points']:
                        q = point.get('flow_m3h', '—')
                        h = point.get('head_m', '—')
                        e = point.get('efficiency', '—')
                        txt += f"    {q:<15.0f} {h:<15.2f} {e:<15.0f}\n"
                if 'note' in curve_data:
                    txt += f"    Note: {curve_data['note']}\n"
                txt += "\n"
            
            txt += "="*70 + "\n"
            txt += f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            txt += "Click 'Export Calculation Sheet (Word)' to save as professional report.\n"
            txt += "="*70 + "\n"
            
            self.calc_text.setText(txt)
            
        except Exception as e:
            self.calc_text.setText(f"Error generating calculation report:\n{str(e)}\n\nCheck the calculation inputs and try again.")

    # --- Feature Actions ---

    def run_optimization(self):
        if not self.impeller: return
        self.opt_results.setText("Running Optimization...")
        QApplication.processEvents()
        
        opt = PumpOptimizer(self.pump.Q_m3h, self.pump.H, self.pump.n_rpm, self.pump.stages)
        res = opt.optimize_design()
        self.opt_results.setText(opt.get_optimization_summary())
        self.optimizer = opt # Store for applying design

    def run_multi_optimization(self):
        if not self.impeller: return
        self.opt_results.setText("Running Multi-Objective Optimization...")
        QApplication.processEvents()
        
        opt = PumpOptimizer(self.pump.Q_m3h, self.pump.H, self.pump.n_rpm, self.pump.stages)
        res = opt.multi_objective_optimize()
        if res.success:
             self.opt_results.setText(f"Optimization Success!\nParams: {res.x}")
             opt.best_design = {'params': res.x}
        self.optimizer = opt

    def apply_optimal_design(self):
        if not self.optimizer or not self.optimizer.best_design: return
        p = self.optimizer.best_design['params']
        # Apply p back to UI fields...
        # (Simplified for brevity, would map p[0]..p[8] to line edits)
        self.input_n_blades.setText(str(int(p[8])))
        self.run_calculation()

    def run_validation(self):
        if not self.impeller: return
        mat_name = self.input_material.currentText()
        material = MATERIALS[mat_name]
        val = DesignValidator(self.impeller, self.pump, material)
        self.val_results.setText(val.get_summary())

    def save_design(self):
        if not self.impeller: return
        name, ok = QInputDialog.getText(self, "Save", "Design Name:")
        if ok and name:
            f = self.design_library.save_design(self.pump, self.impeller, self.blade_design, name)
            self.lib_results.setText(f"Saved to {f}")

    def load_design(self):
        f, _ = QFileDialog.getOpenFileName(self, "Load", self.design_library.library_dir, "*.json")
        if f:
            data = self.design_library.load_design(f)
            # Apply data to UI...
            self.input_Q.setText(str(data['pump']['Q_m3h']))
            # ... apply other fields ...
            self.run_calculation()
            self.lib_results.setText(f"Loaded {data['name']}")

    def list_designs(self):
        designs = self.design_library.list_designs()
        txt = "\n".join([f"{d['name']} ({d['timestamp']})" for d in designs])
        self.lib_results.setText(txt)

    def export_csv(self):
        if not self.blade_design: return
        f = self.blade_design.export_blade_coordinates()
        self.exp_console.setText(f"Exported CSV: {f}")

    def export_dxf(self):
        if not self.impeller: return
        mfg = ManufacturingDrawing(self.impeller, self.blade_design)
        f = mfg.export_dxf()
        self.exp_console.setText(f"Exported DXF: {f}")

    def export_step(self):
        if not self.blade_design: return
        cfd = CFDExporter(self.impeller, self.blade_design)
        try:
            f = cfd.export_step()
            self.exp_console.setText(f"Exported STEP: {f}")
        except Exception as e:
             self.exp_console.setText(f"STEP Error: {e}")

    def export_stl(self):
        if not self.blade_design: return
        cfd = CFDExporter(self.impeller, self.blade_design)
        f = cfd.export_stl()
        self.exp_console.setText(f"Exported STL: {f}")

    def export_fluent(self):
        if not self.blade_design: return
        cfd = CFDExporter(self.impeller, self.blade_design)
        f = cfd.export_ansys_fluent()
        self.exp_console.setText(f"Exported Fluent: {f}")

    def export_openfoam(self):
        if not self.blade_design: return
        cfd = CFDExporter(self.impeller, self.blade_design)
        f = cfd.export_openfoam()
        self.exp_console.setText(f"Exported OpenFOAM: {f}")

    def export_pdf(self):
        if not self.impeller: return
        mfg = ManufacturingDrawing(self.impeller, self.blade_design)
        f = mfg.create_technical_drawing()
        self.exp_console.setText(f"Exported PDF: {f}")

    def export_calculations_doc(self):
        """Export complete calculations report to Word document."""
        if not DOCX_AVAILABLE:
            self.calc_text.setText("ERROR: python-docx not installed.\nInstall with: pip install python-docx")
            return
        
        try:
            # Create calculation report with current pump and components
            report = CalculationReport(
                pump=self.pump,
                impeller=self.impeller if hasattr(self, 'impeller') else None,
                blade_design=self.blade if hasattr(self, 'blade') else None,
                performance=self.performance if hasattr(self, 'performance') else None
            )
            
            # Generate filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'pump_calculation_report_{timestamp}.docx'
            
            # Export to Word
            filepath = report.export_to_word(filename)
            
            if filepath:
                self.calc_text.append(f"\n{'='*60}")
                self.calc_text.append("CALCULATION REPORT EXPORTED")
                self.calc_text.append(f"{'='*60}")
                self.calc_text.append(f"\nFile: {filepath}")
                self.calc_text.append(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                self.calc_text.append(f"\nReport contains:")
                self.calc_text.append("  • Design parameters with units")
                self.calc_text.append("  • Derived calculations (nq, efficiency, etc.)")
                self.calc_text.append("  • Impeller dimensions (d1, d2, b2, etc.)")
                self.calc_text.append("  • Blade geometry (angles, profile)")
                self.calc_text.append("  • Performance metrics (head, losses, efficiency)")
                self.calc_text.append("  • Characteristic curves (H-Q, η-Q, P-Q, NPSH)")
                self.calc_text.append(f"\nTotal file size: {os.path.getsize(filepath) / 1024:.1f} KB")
            else:
                self.calc_text.append("\nERROR: Failed to export report")
        except Exception as e:
            self.calc_text.append(f"\nERROR: {str(e)}")
            import traceback
            self.calc_text.append(traceback.format_exc())

if __name__ == "__main__":
    app = QApplication(sys.argv)
    if QDARKTHEME_AVAILABLE:
        try:
            qdarktheme.setup_theme()
        except: pass
    window = PumpDesignApp()
    window.show()
    sys.exit(app.exec())