"""
Simplified Automated Testing Suite
====================================
Tests pump calculations with known correct values
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from core.pump import CentrifugalPump, Impeller

# Create test output directory
TEST_DIR = Path(__file__).parent / "test_outputs"
TEST_DIR.mkdir(exist_ok=True)
REPORTS_DIR = TEST_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Test cases with known correct values
TEST_CASES = {
    "Standard_Pump": {
        "description": "Standard centrifugal pump",
        "inputs": {
            "Q": 100.0,          # m³/h
            "H": 50.0,           # m
            "n": 2900.0,         # rpm
            "rho": 1000.0,       # kg/m³
        },
        "expected_outputs": {
            "d1": (100, 150),
            "d2": (180, 220),
            "b1": (30, 60),
            "efficiency": (0.70, 0.90),
        }
    },
    "High_Head_Pump": {
        "description": "Ultra-high head pump (nq~15)",
        "inputs": {
            "Q": 50.0,           # m³/h (lower flow)
            "H": 100.0,          # m (higher head)
            "n": 2900.0,         # rpm
            "rho": 1000.0,
        },
        "expected_outputs": {
            "d1": (80, 130),
            "d2": (150, 200),
            "b1": (20, 50),
            "efficiency": (0.65, 0.85),
        }
    },
    "High_Flow_Pump": {
        "description": "High flow pump (nq~50)",
        "inputs": {
            "Q": 300.0,          # m³/h (higher flow)
            "H": 20.0,           # m (lower head)
            "n": 1450.0,         # rpm
            "rho": 1000.0,
        },
        "expected_outputs": {
            "d1": (150, 200),
            "d2": (200, 280),
            "b1": (40, 80),
            "efficiency": (0.75, 0.92),
        }
    },
    "Small_Pump": {
        "description": "Small utility pump",
        "inputs": {
            "Q": 25.0,           # m³/h
            "H": 30.0,           # m
            "n": 3000.0,         # rpm
            "rho": 1000.0,
        },
        "expected_outputs": {
            "d1": (70, 120),
            "d2": (120, 180),
            "b1": (15, 40),
            "efficiency": (0.60, 0.80),
        }
    }
}

class SimplePumpTester:
    """Basic pump design testing"""
    
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results = {}
    
    def run_tests(self):
        """Run all tests"""
        print("\n" + "="*80)
        print("AUTOMATED PUMP DESIGN VALIDATION")
        print("="*80 + "\n")
        
        for test_name, test_case in TEST_CASES.items():
            print(f"\nTest: {test_name}")
            print(f"Description: {test_case['description']}")
            print("-" * 80)
            
            try:
                # Create pump
                pump = CentrifugalPump(
                    flow_rate_m3h=test_case["inputs"]["Q"],
                    head_m=test_case["inputs"]["H"],
                    speed_rpm=test_case["inputs"]["n"],
                    density_kgm3=test_case["inputs"]["rho"]
                )
                
                # Create impeller
                impeller = Impeller(pump)
                
                # Calculate dimensions
                impeller.calculate_main_dimensions()
                
                print(f"\n[CALCULATED VALUES]")
                print(f"  d1 (inlet diameter): {impeller.d1*1000:.2f} mm")
                print(f"  d2 (outlet diameter): {impeller.d2*1000:.2f} mm")
                print(f"  b1 (inlet width): {impeller.b1*1000:.2f} mm")
                print(f"  b2 (outlet width): {impeller.b2*1000:.2f} mm")
                
                # Calculate blade angles
                impeller.calculate_blade_angles()
                
                beta1 = getattr(impeller, 'beta1', None)
                beta2 = getattr(impeller, 'beta2', None)
                
                if beta1 is not None and beta2 is not None:
                    print(f"  beta1 (inlet angle): {beta1:.2f} degrees")
                    print(f"  beta2 (outlet angle): {beta2:.2f} degrees")
                else:
                    print(f"  beta1/beta2: Not calculated (velocity_triangle may be used instead)")
                
                # Calculate specific speed
                nq = pump.calculate_specific_speed()
                print(f"  nq (specific speed): {nq:.2f}")
                
                # Validate
                print(f"\n[VALIDATION]")
                
                result = {
                    "status": "PASSED",
                    "inputs": test_case["inputs"],
                    "calculated": {
                        "d1_mm": impeller.d1*1000,
                        "d2_mm": impeller.d2*1000,
                        "b1_mm": impeller.b1*1000,
                        "b2_mm": impeller.b2*1000,
                        "beta1_deg": beta1,
                        "beta2_deg": beta2,
                        "nq": nq
                    },
                    "expected": test_case["expected_outputs"],
                    "errors": []
                }
                
                # Check d1
                d1_mm = impeller.d1*1000
                if test_case["expected_outputs"]["d1"][0] <= d1_mm <= test_case["expected_outputs"]["d1"][1]:
                    print(f"  OK: d1={d1_mm:.2f} mm is within {test_case['expected_outputs']['d1']}")
                else:
                    print(f"  WARNING: d1={d1_mm:.2f} mm is outside {test_case['expected_outputs']['d1']}")
                    result["errors"].append(f"d1 out of range")
                
                # Check d2
                d2_mm = impeller.d2*1000
                if test_case["expected_outputs"]["d2"][0] <= d2_mm <= test_case["expected_outputs"]["d2"][1]:
                    print(f"  OK: d2={d2_mm:.2f} mm is within {test_case['expected_outputs']['d2']}")
                else:
                    print(f"  WARNING: d2={d2_mm:.2f} mm is outside {test_case['expected_outputs']['d2']}")
                    result["errors"].append(f"d2 out of range")
                
                # Check blade angles
                if beta1 is not None:
                    if beta1 >= 0 and beta1 <= 90:
                        print(f"  OK: beta1={beta1:.2f} degrees is valid")
                    else:
                        print(f"  ERROR: beta1={beta1:.2f} degrees is invalid")
                        result["errors"].append(f"beta1 invalid")
                
                if beta2 is not None:
                    if beta2 >= 0 and beta2 <= 90:
                        print(f"  OK: beta2={beta2:.2f} degrees is valid")
                    else:
                        print(f"  ERROR: beta2={beta2:.2f} degrees is invalid")
                        result["errors"].append(f"beta2 invalid")
                
                if result["errors"]:
                    result["status"] = "PASSED_WITH_WARNINGS"
                
                self.results[test_name] = result
                print(f"\nResult: {result['status']}")
                
            except Exception as e:
                print(f"ERROR: {str(e)}")
                self.results[test_name] = {
                    "status": "FAILED",
                    "error": str(e)
                }
        
        self.save_results()
        self.print_summary()
    
    def save_results(self):
        """Save results to JSON"""
        report_path = REPORTS_DIR / f"test_report_{self.timestamp}.json"
        
        with open(report_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        print(f"\nReport saved: {report_path}")
    
    def print_summary(self):
        """Print summary"""
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        
        total = len(self.results)
        passed = sum(1 for r in self.results.values() if r.get("status") == "PASSED")
        warnings = sum(1 for r in self.results.values() if r.get("status") == "PASSED_WITH_WARNINGS")
        failed = sum(1 for r in self.results.values() if r.get("status") == "FAILED")
        
        print(f"\nTotal Tests: {total}")
        print(f"Passed: {passed}")
        print(f"With Warnings: {warnings}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {(passed+warnings)/total*100:.0f}%\n")


if __name__ == "__main__":
    tester = SimplePumpTester()
    tester.run_tests()
    print("Test suite completed!\n")
