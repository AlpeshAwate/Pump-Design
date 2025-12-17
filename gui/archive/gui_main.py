import sys
import math
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QTabWidget, QFormLayout, QGroupBox, QScrollArea)
from PySide6.QtCore import Qt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# Import logic
from Pump import CentrifugalPump, Impeller, Diffuser, Volute

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)

class PumpDesignApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pump Design Tool")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main Layout
        main_layout = QHBoxLayout(central_widget)
        
        # --- Left Panel: Inputs & Controls ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_panel.setFixedWidth(300)
        
        # Input Group
        input_group = QGroupBox("Operating Conditions")
        input_form = QFormLayout()
        
        self.input_Q = QLineEdit("100")
        self.input_H = QLineEdit("50")
        self.input_n = QLineEdit("2900")
        self.input_stages = QLineEdit("1")
        self.input_dh = QLineEdit("0")
        self.input_axial_mm = QLineEdit("")
        self.input_z_ratio = QLineEdit("0.4")
        
        input_form.addRow("Flow Rate (m³/h):", self.input_Q)
        input_form.addRow("Head (m):", self.input_H)
        input_form.addRow("Speed (rpm):", self.input_n)
        input_form.addRow("Stages:", self.input_stages)
        input_form.addRow("Hub Dia (mm):", self.input_dh)
        input_form.addRow("Axial Length (mm):", self.input_axial_mm)
        input_form.addRow("Length Ratio (L/d2):", self.input_z_ratio)
        
        input_group.setLayout(input_form)
        left_layout.addWidget(input_group)
        
        # Bezier Control Group
        bezier_group = QGroupBox("Bezier Curve Controls")
        bezier_form = QFormLayout()
        
        self.input_p1_z = QLineEdit("0.3")
        self.input_p1_r = QLineEdit("0.0")
        self.input_p2_z = QLineEdit("1.0")
        self.input_p2_r = QLineEdit("0.6")
        
        bezier_form.addRow("P1 Z factor:", self.input_p1_z)
        bezier_form.addRow("P1 R factor:", self.input_p1_r)
        bezier_form.addRow("P2 Z factor:", self.input_p2_z)
        bezier_form.addRow("P2 R factor:", self.input_p2_r)
        
        bezier_group.setLayout(bezier_form)
        left_layout.addWidget(bezier_group)
        
        # Calculate Button
        self.btn_calc = QPushButton("Calculate Design")
        self.btn_calc.clicked.connect(self.run_calculation)
        self.btn_calc.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
        left_layout.addWidget(self.btn_calc)
        
        # Results Text Area (using Label for now inside Scroll)
        self.results_label = QLabel("Click Calculate to see results...")
        self.results_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.results_label.setWordWrap(True)
        
        scroll = QScrollArea()
        scroll.setWidget(self.results_label)
        scroll.setWidgetResizable(True)
        left_layout.addWidget(scroll)
        
        main_layout.addWidget(left_panel)
        
        # --- Right Panel: Visualization Tabs ---
        self.tabs = QTabWidget()
        
        # Tab 1: Meridional View
        self.tab_meridional = QWidget()
        self.layout_meridional = QVBoxLayout(self.tab_meridional)
        self.canvas_meridional = MplCanvas(self, width=5, height=4, dpi=100)
        self.layout_meridional.addWidget(self.canvas_meridional)
        self.tabs.addTab(self.tab_meridional, "Meridional Contour")
        
        # Tab 2: Velocity Triangles
        self.tab_velocity = QWidget()
        self.layout_velocity = QVBoxLayout(self.tab_velocity)
        self.canvas_velocity = MplCanvas(self, width=5, height=4, dpi=100)
        self.layout_velocity.addWidget(self.canvas_velocity)
        self.tabs.addTab(self.tab_velocity, "Velocity Triangles")
        
        main_layout.addWidget(self.tabs)
        
        # Initialize Logic Objects
        self.pump = None
        self.impeller = None
        self.diffuser = None
        self.volute = None
        
        # Fixed axis limits
        self.axis_limits = {
            'meridional': None,
            'velocity': None
        }

    def run_calculation(self):
        try:
            # 1. Get Inputs
            Q_val = float(self.input_Q.text())
            H_val = float(self.input_H.text())
            n_val = float(self.input_n.text())
            stages_val = int(self.input_stages.text())
            dh_val = float(self.input_dh.text())
            
            # 2. Run Logic
            self.pump = CentrifugalPump(Q_val, H_val, n_val, stages=stages_val, hub_dia_mm=dh_val)
            
            # Impeller
            self.impeller = Impeller(self.pump)
            self.impeller.calculate_main_dimensions()
            self.impeller.calculate_blade_angles()
            
            # Get axial length parameters
            axial_mm = self.input_axial_mm.text().strip()
            z_ratio = self.input_z_ratio.text().strip()
            
            # Get Bezier control parameters
            p1_z = float(self.input_p1_z.text())
            p1_r = float(self.input_p1_r.text())
            p2_z = float(self.input_p2_z.text())
            p2_r = float(self.input_p2_r.text())
            
            if axial_mm:
                axial_length_m = float(axial_mm) / 1000.0
                self.impeller.generate_meridional_contour(axial_length=axial_length_m, p1_factors=(p1_z, p1_r), p2_factors=(p2_z, p2_r))
            elif z_ratio:
                self.impeller.generate_meridional_contour(axial_length_ratio=float(z_ratio), p1_factors=(p1_z, p1_r), p2_factors=(p2_z, p2_r))
            else:
                self.impeller.generate_meridional_contour(p1_factors=(p1_z, p1_r), p2_factors=(p2_z, p2_r))
            
            # Diffuser
            self.diffuser = Diffuser(self.impeller)
            self.diffuser.calculate_dimensions()
            
            # Volute
            self.volute = Volute(self.diffuser)
            self.volute.calculate_dimensions()
            
            # 3. Update Results Text
            report_text = f"<b>Design Point:</b><br>Q={Q_val} m³/h, H={H_val} m (Total), n={n_val} rpm<br>"
            report_text += f"Stages: {stages_val}, Head/Stage: {self.pump.H_stage:.2f} m<br>"
            report_text += f"Specific Speed (nq): {self.impeller.dimensions['nq']:.2f}<br><br>"
            
            report_text += "<b>Impeller:</b><br>"
            report_text += f"Hub Dia (dh): {self.impeller.dimensions['dh']*1000:.1f} mm<br>"
            report_text += f"Inlet Dia (d1): {self.impeller.dimensions['d1']*1000:.1f} mm<br>"
            report_text += f"Outlet Dia (d2): {self.impeller.dimensions['d2']*1000:.1f} mm<br>"
            report_text += f"Inlet Width (b1): {self.impeller.dimensions['b1']*1000:.1f} mm<br>"
            report_text += f"Outlet Width (b2): {self.impeller.dimensions['b2']*1000:.1f} mm<br>"
            report_text += f"Inlet Vel (cm1): {self.impeller.dimensions['cm1']:.2f} m/s<br>"
            report_text += f"Outlet Vel (cm2): {self.impeller.dimensions['cm2']:.2f} m/s<br>"
            report_text += f"Inlet Angle: {self.impeller.velocity_triangle['beta1']:.1f}°<br>"
            report_text += f"Outlet Angle: {self.impeller.velocity_triangle['beta2']:.1f}°<br><br>"
            
            report_text += "<b>Diffuser (Vaneless):</b><br>"
            report_text += f"Inlet Dia (d3): {self.diffuser.dimensions['d3']*1000:.1f} mm<br>"
            report_text += f"Outlet Dia (d4): {self.diffuser.dimensions['d4']*1000:.1f} mm<br><br>"
            
            report_text += "<b>Volute:</b><br>"
            report_text += f"Base Circle: {self.volute.dimensions['d_base']*1000:.1f} mm<br>"
            report_text += f"Throat Dia: {self.volute.dimensions['d_throat']*1000:.1f} mm<br>"
            
            self.results_label.setText(report_text)
            
            # 4. Update Plots
            self.update_meridional_plot()
            self.update_velocity_plot()
            
        except Exception as e:
            self.results_label.setText(f"<font color='red'>Error: {str(e)}</font>")
            print(e)

    def update_meridional_plot(self):
        self.canvas_meridional.axes.cla()
        ax = self.canvas_meridional.axes
        
        # Plot Hub & Shroud
        ax.plot(self.impeller.hub_curve[:,0]*1000, self.impeller.hub_curve[:,1]*1000, 'b-', label='Hub', linewidth=2)
        ax.plot(self.impeller.shroud_curve[:,0]*1000, self.impeller.shroud_curve[:,1]*1000, 'g-', label='Shroud', linewidth=2)
        
        # Plot Inlet/Outlet Lines
        # P_hub is [z, r]
        p_hub = self.impeller.P_hub * 1000
        p_shroud = self.impeller.P_shroud * 1000
        
        ax.plot([p_hub[0,0], p_shroud[0,0]], [p_hub[0,1], p_shroud[0,1]], 'k--', label='Inlet')
        ax.plot([p_hub[-1,0], p_shroud[-1,0]], [p_hub[-1,1], p_shroud[-1,1]], 'r--', label='Outlet')
        
        ax.set_xlabel('Axial z [mm]')
        ax.set_ylabel('Radial r [mm]')
        ax.set_title('Meridional View')
        
        if self.axis_limits['meridional'] is None:
            ax.axis('equal')
            self.axis_limits['meridional'] = ax.axis()
        else:
            ax.axis(self.axis_limits['meridional'])
        
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        self.canvas_meridional.draw()

    def update_velocity_plot(self):
        self.canvas_velocity.axes.cla()
        ax = self.canvas_velocity.axes
        
        vt = self.impeller.velocity_triangle
        if not vt: return
        
        u1 = vt['u1']
        cm1 = vt['cm1']
        u2 = vt['u2']
        cm2 = vt['cm2']
        cu2 = vt['cu2']
        
        # Using quivers
        # Inlet
        ax.quiver(0, 0, u1, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u1', width=0.005)
        ax.quiver(0, 0, 0, cm1, angles='xy', scale_units='xy', scale=1, color='r', label='c1', width=0.005)
        ax.quiver(u1, 0, -u1, cm1, angles='xy', scale_units='xy', scale=1, color='g', label='w1', width=0.005)
        
        # Outlet (Shifted for visibility)
        offset_x = u1 * 1.5
        ax.quiver(offset_x, 0, u2, 0, angles='xy', scale_units='xy', scale=1, color='b', label='u2', width=0.005)
        ax.quiver(offset_x, 0, cu2, cm2, angles='xy', scale_units='xy', scale=1, color='r', label='c2', width=0.005)
        ax.quiver(offset_x+u2, 0, cu2-u2, cm2, angles='xy', scale_units='xy', scale=1, color='g', label='w2', width=0.005)
        
        ax.set_title('Velocity Triangles (Inlet Left, Outlet Right)')
        ax.set_xlabel('Velocity [m/s]')
        ax.grid(True, alpha=0.3)
        
        if self.axis_limits['velocity'] is None:
            ax.axis('equal')
            self.axis_limits['velocity'] = ax.axis()
        else:
            ax.axis(self.axis_limits['velocity'])
        
        self.canvas_velocity.draw()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PumpDesignApp()
    window.show()
    sys.exit(app.exec())