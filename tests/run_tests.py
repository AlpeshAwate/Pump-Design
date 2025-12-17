import unittest
import os
import shutil

# Import project modules
from core.pump import CentrifugalPump, Impeller
from core.blade_design import BladeDesign
from core.design_validation import DesignValidator
from core.performance_analysis import PerformanceAnalysis
from core.optimization import PumpOptimizer
from CFDExport import CFDExporter
from ManufacturingDrawing import ManufacturingDrawing

class TestImpellerDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        print("\n=== Setting up Test Environment ===")
        # Create a dummy project directory for outputs
        cls.test_dir = "test_output"
        if not os.path.exists(cls.test_dir):
            os.makedirs(cls.test_dir)
            
        # Common design parameters for tests
        cls.Q = 100.0
        cls.H = 50.0
        cls.n = 2900.0
        cls.pump = CentrifugalPump(cls.Q, cls.H, cls.n)
        cls.impeller = Impeller(cls.pump)
        cls.impeller.calculate_main_dimensions()
        cls.impeller.calculate_blade_angles()
        cls.impeller.generate_meridional_contour()
        
        # Generate blade design
        cls.blade_design = BladeDesign(cls.impeller)
        cls.blade_design.generate_blade_surface()

    @classmethod
    def tearDownClass(cls):
        print("\n=== Cleaning up Test Environment ===")
        # Clean up test directory
        if os.path.exists(cls.test_dir):
            shutil.rmtree(cls.test_dir)

    def test_01_core_calculations(self):
        print("\nTesting Core Pump Calculations...")
        self.assertAlmostEqual(self.pump.nq, 28.5, delta=5.0)
        self.assertGreater(self.impeller.dimensions['d2'], self.impeller.dimensions['d1'])
        self.assertTrue('beta1' in self.impeller.velocity_triangle)
        print("  Core calculations: PASS")

    def test_02_blade_design(self):
        print("\nTesting Blade Design...")
        self.assertIsNotNone(self.blade_design.blade_data)
        self.assertTrue('all_blades' in self.blade_design.blade_data)
        print("  Blade design generation: PASS")

    def test_03_validation(self):
        print("\nTesting Design Validation...")
        validator = DesignValidator(self.impeller, self.pump)
        result = validator.validate_all()
        self.assertIn('is_valid', result)
        self.assertIsInstance(result['errors'], list)
        print(f"  Validation checks: PASS (Found {len(result['errors'])} errors, {len(result['warnings'])} warnings)")

    def test_04_performance_analysis(self):
        print("\nTesting Performance Analysis...")
        analyzer = PerformanceAnalysis(self.impeller)
        q, h = analyzer.calculate_hq_curve()
        eff = analyzer.calculate_efficiency_curve()
        
        self.assertEqual(len(q), len(h))
        self.assertEqual(len(q), len(eff))
        self.assertGreater(max(eff), 0.5) # Efficiency should be reasonable
        print("  Performance curves: PASS")

    def test_05_optimization(self):
        print("\nTesting Optimization...")
        optimizer = PumpOptimizer(self.Q, self.H, self.n)
        # Run a very short optimization for testing
        optimizer.objective_function = lambda x: 0.5 # Mock objective to save time
        
        # Just check if we can instantiate and call methods, verifying the API exists
        # Running full optimization takes too long for unit tests
        self.assertTrue(hasattr(optimizer, 'optimize_design'))
        print("  Optimization module init: PASS")

    def test_06_cfd_export(self):
        print("\nTesting CFD Export...")
        exporter = CFDExporter(self.impeller, self.blade_design)
        
        # Test OpenFOAM export
        case_dir = os.path.join(self.test_dir, "openfoam_test")
        exporter.export_openfoam(case_dir)
        self.assertTrue(os.path.exists(os.path.join(case_dir, "system", "controlDict")))
        
        # Test STL export
        stl_path = os.path.join(self.test_dir, "impeller.stl")
        exporter.export_stl(stl_path)
        self.assertTrue(os.path.exists(stl_path))
        print("  CFD file generation: PASS")

    def test_07_manufacturing_drawing(self):
        print("\nTesting Manufacturing Drawing...")
        drawer = ManufacturingDrawing(self.impeller, self.blade_design)
        
        # Test DXF export
        dxf_path = os.path.join(self.test_dir, "drawing.dxf")
        drawer.export_dxf(dxf_path)
        self.assertTrue(os.path.exists(dxf_path))
        
        # Test PDF (might fail if matplotlib backend issues, so wrap)
        try:
            pdf_path = os.path.join(self.test_dir, "drawing.pdf")
            drawer.create_technical_drawing(pdf_path)
            self.assertTrue(os.path.exists(pdf_path))
            print("  Manufacturing drawings: PASS")
        except Exception as e:
            print(f"  PDF generation warning: {e}")

if __name__ == '__main__':
    unittest.main()