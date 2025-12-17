import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLabel, QLineEdit, QPushButton
from pump_design.architecture.project import Project

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = Project()
        
        self.setWindowTitle("Pump Design Tool (MVP)")
        self.resize(400, 300)
        
        # UI Components
        layout = QVBoxLayout()
        
        self.input_q = QLineEdit("0.1")  # m3/s
        self.input_h = QLineEdit("50")   # m
        self.input_n = QLineEdit("1450") # rpm
        
        self.btn_calc = QPushButton("Calculate Design")
        self.lbl_result = QLabel("Result: Not Calculated")
        
        layout.addWidget(QLabel("Flow (m3/s):"))
        layout.addWidget(self.input_q)
        layout.addWidget(QLabel("Head (m):"))
        layout.addWidget(self.input_h)
        layout.addWidget(QLabel("Speed (rpm):"))
        layout.addWidget(self.input_n)
        layout.addWidget(self.btn_calc)
        layout.addWidget(self.lbl_result)
        
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        
        # Connect Signals
        self.btn_calc.clicked.connect(self.run_calculation)

    def run_calculation(self):
        # 1. Update Project State
        Q = float(self.input_q.text())
        H = float(self.input_h.text())
        n = float(self.input_n.text())
        
        self.project.update_inputs(Q, H, n)
        
        # 2. Get Results
        d2 = self.project.impeller.d2
        beta2 = self.project.impeller.beta2
        
        # 3. Update UI
        self.lbl_result.setText(f"Impeller D2: {d2*1000:.1f} mm\nOutlet Angle: {beta2:.1f} deg")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())