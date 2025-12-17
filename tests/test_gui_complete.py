import sys
import unittest
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt

# Import the NEW main application class
from gui_main_complete import PumpDesignApp

# Create a single QApplication instance
app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

class TestCompleteGUI(unittest.TestCase):
    def setUp(self):
        self.window = PumpDesignApp()
        
    def test_design_flow(self):
        # 1. Inputs
        self.window.input_Q.setText("150")
        self.window.input_H.setText("80")
        self.window.input_n.setText("3500")
        
        # 2. Calculate
        QTest.mouseClick(self.window.btn_calc, Qt.MouseButton.LeftButton)
        
        # 3. Check Results
        result_text = self.window.results_label.text()
        # print(f"  Result Text:\n{result_text}")
        self.assertIn("nq:", result_text)
        self.assertIn("d1:", result_text)
        
        # 4. Check Meridional Plot
        ax = self.window.canvas_meridional.axes
        self.assertTrue(len(ax.lines) >= 4, "Meridional plot should have lines")
        
        # Check Aspect Ratio setting
        aspect = ax.get_aspect()
        self.assertTrue(aspect == 'equal' or aspect == 1.0, f"Aspect ratio should be 'equal' or 1.0, got {aspect}")

    def tearDown(self):
        self.window.close()

if __name__ == "__main__":
    unittest.main()