"""
Self-Correcting Analysis Loop
=============================
Analyzes outputs, detects errors, and automatically suggests corrections
with explanations and validation status.
"""

import json
import numpy as np
from pathlib import Path
from datetime import datetime

class SelfCorrectingAnalyzer:
    """Analyzes test outputs and suggests self-corrections"""
    
    def __init__(self):
        self.test_dir = Path(__file__).parent / "test_outputs"
        self.analysis = {
            "timestamp": datetime.now().isoformat(),
            "issues": [],
            "corrections": [],
            "validation_status": {},
            "improvement_priority": []
        }
    
    def load_test_results(self, test_report_path):
        """Load test results from automated test suite"""
        with open(test_report_path, 'r') as f:
            return json.load(f)
    
    def analyze_all_outputs(self):
        """Run complete analysis on all test outputs"""
        print("\n" + "="*80)
        print("SELF-CORRECTING ANALYSIS LOOP")
        print("="*80 + "\n")
        
        # Find latest test report
        reports_dir = self.test_dir / "reports"
        if not reports_dir.exists():
            print("No test reports found. Run automated_test_suite.py first.")
            return
        
        latest_report = sorted(reports_dir.glob("*.json"))[-1]
        print(f"Loading: {latest_report.name}\n")
        
        test_results = self.load_test_results(latest_report)
        
        # Analyze each test
        for test_name, test_data in test_results.items():
            self._analyze_test(test_name, test_data)
        
        # Generate prioritized corrections
        self._prioritize_corrections()
        
        # Generate report
        self._generate_analysis_report()
    
    def _analyze_test(self, test_name, test_data):
        """Analyze single test for errors"""
        print(f"Analyzing: {test_name}")
        print(f"Status: {test_data.get('status', 'UNKNOWN')}")
        
        # Check for calculation errors
        if test_data["status"] == "FAILED":
            self.analysis["issues"].append({
                "test": test_name,
                "type": "CRITICAL",
                "issue": "Test execution failed",
                "error": test_data.get("errors", [])
            })
            print(f"  ✗ CRITICAL ERROR: {test_data.get('errors')}\n")
            return
        
        # Validate outputs
        validation = test_data.get("validation", {})
        calculated = test_data.get("calculated", {})
        expected = test_data.get("expected", {})
        
        for param, status in validation.items():
            if status == "FAIL":
                calc_val = calculated.get(param)
                exp_range = expected.get(param, (0, 0))
                
                issue = {
                    "test": test_name,
                    "parameter": param,
                    "type": "CALCULATION_ERROR",
                    "calculated": calc_val,
                    "expected_range": exp_range,
                    "deviation": abs(calc_val - np.mean(exp_range)) / np.mean(exp_range) * 100
                }
                
                self.analysis["issues"].append(issue)
                
                # Generate correction suggestion
                correction = self._suggest_correction(param, calc_val, exp_range)
                self.analysis["corrections"].append(correction)
                
                print(f"  ✗ {param}: {calc_val:.2f} (expected: {exp_range[0]:.2f}-{exp_range[1]:.2f})")
                print(f"    └─ Deviation: {issue['deviation']:.1f}%")
                print(f"    └─ Correction: {correction['suggestion']}\n")
            else:
                print(f"  ✓ {param}: PASS")
        
        print()
    
    def _suggest_correction(self, param, calc_val, exp_range):
        """Suggest correction for failed parameter"""
        mid_val = np.mean(exp_range)
        deviation_pct = (calc_val - mid_val) / mid_val * 100
        
        suggestions = {
            "nq": {
                "high": "Increase blade count (Z) or reduce blade loading",
                "low": "Reduce blade count or increase outlet blade angle"
            },
            "d1": {
                "high": "Reduce inlet diameter - increase meridional velocity (c0)",
                "low": "Increase inlet diameter - decrease flow velocity at inlet"
            },
            "d2": {
                "high": "Reduce outlet diameter - reduce blade tip speed (u2)",
                "low": "Increase outlet diameter - increase blade tip speed"
            },
            "b1": {
                "high": "Reduce inlet width ratio (b1/b2) from 2.0 to 1.5",
                "low": "Increase inlet width ratio - more inlet area needed"
            },
            "b2": {
                "high": "Reduce outlet width - increase pressure rise",
                "low": "Increase outlet width - reduce outlet velocity"
            },
            "beta1": {
                "high": "Reduce inlet blade angle - use incidence angle < 3°",
                "low": "Increase inlet blade angle - increase meridional velocity"
            },
            "beta2": {
                "high": "Reduce outlet blade angle - lower pressure recovery",
                "low": "Increase outlet blade angle - higher diffusion"
            },
            "efficiency_peak": {
                "high": "Efficiency already optimal",
                "low": "Reduce friction losses - smooth blade surfaces, increase blade count"
            },
            "power": {
                "high": "Check for over-design - reduce head or speed",
                "low": "Increase tip speed or head coefficient"
            }
        }
        
        direction = "high" if deviation_pct > 0 else "low"
        suggestion = suggestions.get(param, {}).get(direction, "Adjust design parameters")
        
        return {
            "parameter": param,
            "calculated": calc_val,
            "expected": exp_range,
            "deviation_percent": deviation_pct,
            "direction": direction,
            "suggestion": suggestion,
            "code_file": _get_code_file(param),
            "code_line": _get_code_line(param)
        }
    
    def _prioritize_corrections(self):
        """Prioritize corrections by impact"""
        # Sort by absolute deviation
        sorted_corrections = sorted(
            self.analysis["corrections"],
            key=lambda x: abs(x["deviation_percent"]),
            reverse=True
        )
        
        self.analysis["improvement_priority"] = [
            {
                "rank": i+1,
                "parameter": c["parameter"],
                "deviation": abs(c["deviation_percent"]),
                "impact": self._estimate_impact(c),
                "effort": self._estimate_effort(c),
                "priority_score": abs(c["deviation_percent"]) * self._estimate_effort(c)
            }
            for i, c in enumerate(sorted_corrections)
        ]
    
    def _estimate_impact(self, correction):
        """Estimate impact of correction on overall design (1-5)"""
        impacts = {
            "nq": 5,
            "d1": 4,
            "d2": 5,
            "b1": 3,
            "b2": 3,
            "beta1": 4,
            "beta2": 5,
            "efficiency_peak": 5,
            "power": 4
        }
        return impacts.get(correction["parameter"], 3)
    
    def _estimate_effort(self, correction):
        """Estimate effort to implement correction (1=easy, 5=hard)"""
        efforts = {
            "nq": 5,        # Requires complex redesign
            "d1": 3,        # Adjust velocity parameter
            "d2": 3,        # Adjust tip speed
            "b1": 2,        # Change ratio constant
            "b2": 2,        # Change ratio constant
            "beta1": 3,     # Adjust incidence angle
            "beta2": 3,     # Adjust outlet angle
            "efficiency_peak": 5,  # Requires optimization
            "power": 2      # Adjust coefficients
        }
        return efforts.get(correction["parameter"], 3)
    
    def _generate_analysis_report(self):
        """Generate detailed analysis report"""
        report_path = self.test_dir / "reports" / f"self_correction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_path, 'w') as f:
            json.dump(self.analysis, f, indent=2, default=str)
        
        # Print summary
        self._print_analysis_summary()
        
        return report_path
    
    def _print_analysis_summary(self):
        """Print analysis summary to console"""
        print("\n" + "="*80)
        print("ANALYSIS SUMMARY")
        print("="*80 + "\n")
        
        # Issues found
        print(f"Total Issues Found: {len(self.analysis['issues'])}\n")
        
        critical = [i for i in self.analysis["issues"] if i.get("type") == "CRITICAL"]
        if critical:
            print(f"CRITICAL ISSUES ({len(critical)}):")
            for issue in critical:
                print(f"  ✗ {issue['test']}: {issue['issue']}\n")
        
        # Corrections needed
        print(f"Corrections Needed: {len(self.analysis['corrections'])}\n")
        
        if self.analysis["improvement_priority"]:
            print("Improvement Priority (ordered by impact/effort ratio):\n")
            
            for item in sorted(self.analysis["improvement_priority"], 
                              key=lambda x: x["priority_score"], reverse=True)[:5]:
                print(f"  Rank #{item['rank']}: {item['parameter'].upper()}")
                print(f"    ├─ Deviation: {item['deviation']:.1f}%")
                print(f"    ├─ Impact: {'█' * item['impact']}{'░' * (5-item['impact'])} ({item['impact']}/5)")
                print(f"    ├─ Effort: {'█' * item['effort']}{'░' * (5-item['effort'])} ({item['effort']}/5)")
                print(f"    └─ Priority Score: {item['priority_score']:.2f}\n")
        
        # Specific corrections with code locations
        print("\nDetailed Corrections:\n")
        
        for correction in sorted(self.analysis["corrections"], 
                               key=lambda x: abs(x["deviation_percent"]), 
                               reverse=True)[:10]:
            
            print(f"{'─'*80}")
            print(f"PARAMETER: {correction['parameter'].upper()}")
            print(f"{'─'*80}")
            print(f"  Calculated: {correction['calculated']:.2f}")
            print(f"  Expected Range: {correction['expected'][0]:.2f} - {correction['expected'][1]:.2f}")
            print(f"  Deviation: {correction['deviation_percent']:+.1f}%")
            print(f"\n  CORRECTION:")
            print(f"  └─ {correction['suggestion']}")
            
            if correction.get("code_file"):
                print(f"\n  CODE LOCATION:")
                print(f"  └─ File: {correction['code_file']}")
                print(f"  └─ Line: {correction['code_line']}")
            
            print()
        
        print("="*80 + "\n")


def _get_code_file(param):
    """Get source code file for parameter"""
    param_locations = {
        "nq": "Pump.py",
        "d1": "Pump.py",
        "d2": "Pump.py",
        "b1": "Pump.py",
        "b2": "Pump.py",
        "beta1": "Pump.py",
        "beta2": "Pump.py",
        "efficiency_peak": "PerformanceAnalysis.py",
        "power": "PerformanceAnalysis.py"
    }
    return param_locations.get(param)


def _get_code_line(param):
    """Get approximate line number in source code"""
    param_lines = {
        "nq": "~90",
        "d1": "~150",
        "d2": "~155",
        "b1": "~170",
        "b2": "~175",
        "beta1": "~290",
        "beta2": "~310",
        "efficiency_peak": "~120",
        "power": "~140"
    }
    return param_lines.get(param)


if __name__ == "__main__":
    analyzer = SelfCorrectingAnalyzer()
    analyzer.analyze_all_outputs()
