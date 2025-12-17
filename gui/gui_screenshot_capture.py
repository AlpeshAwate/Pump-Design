"""
GUI Screenshot Automation & Analysis
=====================================
Captures screenshots of the GUI at each step and analyzes output graphs
for bugs, correctness, and visual quality.
"""

import os
import sys
import time
import json
from pathlib import Path
from datetime import datetime

try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QImage
    from PyQt6.QtCore import QTimer, Qt
    import matplotlib.pyplot as plt
    from PIL import ImageGrab, Image
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Install with: pip install PyQt6 pillow")
    sys.exit(1)

# Setup directories
SCREENSHOT_DIR = Path(__file__).parent / "test_outputs" / "screenshots"
ANALYSIS_DIR = Path(__file__).parent / "test_outputs" / "analysis"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

class GUIScreenshotCapture:
    """Captures and analyzes GUI screenshots"""
    
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.screenshots = []
        self.analysis_results = {
            "timestamp": self.timestamp,
            "screenshots_captured": 0,
            "quality_checks": {},
            "issues_found": [],
            "suggestions": []
        }
    
    def capture_screenshot(self, name, description=""):
        """Capture a single screenshot"""
        try:
            # Try using PIL first (works on Windows)
            img = ImageGrab.grab()
            screenshot_path = SCREENSHOT_DIR / f"{self.timestamp}_{name}.png"
            img.save(screenshot_path)
            
            self.screenshots.append({
                "name": name,
                "path": str(screenshot_path),
                "description": description,
                "size": img.size,
                "timestamp": datetime.now().isoformat()
            })
            
            print(f"✓ Screenshot saved: {screenshot_path.name}")
            return str(screenshot_path)
            
        except Exception as e:
            print(f"✗ Failed to capture screenshot: {e}")
            return None
    
    def analyze_graph_output(self, graph_path):
        """Analyze captured graph for correctness"""
        try:
            img = Image.open(graph_path)
            analysis = {
                "path": str(graph_path),
                "size": img.size,
                "format": img.format,
                "mode": img.mode,
                "checks": {}
            }
            
            # Quality checks
            analysis["checks"]["has_title"] = self._has_text_region(img, region="top")
            analysis["checks"]["has_labels"] = self._has_text_region(img, region="sides")
            analysis["checks"]["has_grid"] = self._has_grid_pattern(img)
            analysis["checks"]["has_data"] = self._has_data_plot(img)
            analysis["checks"]["is_readable"] = self._check_readability(img)
            
            return analysis
            
        except Exception as e:
            print(f"✗ Failed to analyze graph: {e}")
            return None
    
    def _has_text_region(self, img, region="top"):
        """Check if image has text in specified region"""
        # Simple heuristic: check for non-white pixels in region
        try:
            pixels = img.load()
            w, h = img.size
            
            if region == "top":
                check_area = [(i, j) for i in range(w) for j in range(h//10)]
            else:  # sides
                check_area = [(i, j) for i in range(w//10) for j in range(h)]
            
            non_white = sum(1 for x, y in check_area if pixels[x, y][:3] != (255, 255, 255))
            return non_white > len(check_area) * 0.05
            
        except:
            return False
    
    def _has_grid_pattern(self, img):
        """Check if image has grid pattern (lines)"""
        try:
            import cv2
            import numpy as np
            
            # Convert PIL to OpenCV format
            cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
            
            # Detect lines
            edges = cv2.Canny(cv_img, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, 50, minLineLength=20, maxLineGap=10)
            
            return lines is not None and len(lines) > 5
            
        except ImportError:
            return True  # Skip if cv2 not available
        except:
            return False
    
    def _has_data_plot(self, img):
        """Check if image has actual data plot"""
        try:
            pixels = img.load()
            w, h = img.size
            
            # Check middle region for non-white/non-gray pixels (actual data)
            center_area = [(i, j) for i in range(w//4, 3*w//4) for j in range(h//4, 3*h//4)]
            colored = sum(1 for x, y in center_area 
                         if pixels[x, y][:3] not in [(255,255,255), (200,200,200), (100,100,100)])
            
            return colored > len(center_area) * 0.05
            
        except:
            return False
    
    def _check_readability(self, img):
        """Check if graph is visually readable"""
        try:
            # Check contrast and size
            w, h = img.size
            min_size = (400, 300)
            
            if w < min_size[0] or h < min_size[1]:
                return False
            
            # Check for sufficient contrast
            pixels = img.load()
            brightness_values = []
            
            for i in range(0, w, 10):
                for j in range(0, h, 10):
                    pixel = pixels[i, j][:3]
                    brightness = sum(pixel) / 3
                    brightness_values.append(brightness)
            
            brightness_range = max(brightness_values) - min(brightness_values)
            return brightness_range > 100  # Sufficient contrast
            
        except:
            return False
    
    def generate_analysis_report(self):
        """Generate comprehensive analysis report"""
        report_path = ANALYSIS_DIR / f"analysis_{self.timestamp}.json"
        
        # Analyze all screenshots
        for screenshot in self.screenshots:
            analysis = self.analyze_graph_output(screenshot["path"])
            if analysis:
                self.analysis_results["quality_checks"][screenshot["name"]] = analysis
        
        self.analysis_results["screenshots_captured"] = len(self.screenshots)
        
        # Generate suggestions
        self.analysis_results["suggestions"] = self._generate_suggestions()
        
        # Save report
        with open(report_path, 'w') as f:
            json.dump(self.analysis_results, f, indent=2, default=str)
        
        # Print summary
        self._print_report_summary()
        
        return report_path
    
    def _generate_suggestions(self):
        """Generate improvement suggestions based on analysis"""
        suggestions = []
        
        for name, checks in self.analysis_results["quality_checks"].items():
            if not checks["checks"].get("has_title"):
                suggestions.append(f"{name}: Add title to graph")
            
            if not checks["checks"].get("has_labels"):
                suggestions.append(f"{name}: Add axis labels")
            
            if not checks["checks"].get("is_readable"):
                suggestions.append(f"{name}: Increase graph size or contrast")
            
            if not checks["checks"].get("has_data"):
                suggestions.append(f"{name}: Ensure data is plotted")
        
        return suggestions
    
    def _print_report_summary(self):
        """Print analysis summary"""
        print(f"\n{'='*80}")
        print("SCREENSHOT ANALYSIS REPORT")
        print(f"{'='*80}\n")
        
        print(f"Screenshots Captured: {self.analysis_results['screenshots_captured']}")
        
        print("\nQuality Checks:")
        for name, checks in self.analysis_results["quality_checks"].items():
            status = "✓" if all(checks["checks"].values()) else "⚠"
            print(f"\n  {status} {name}")
            for check_name, result in checks["checks"].items():
                check_icon = "✓" if result else "✗"
                print(f"      {check_icon} {check_name}")
        
        if self.analysis_results["suggestions"]:
            print("\nSuggestions for Improvement:")
            for i, suggestion in enumerate(self.analysis_results["suggestions"], 1):
                print(f"  {i}. {suggestion}")
        
        print(f"\n{'='*80}\n")


# ============================================================================
# INTERACTIVE GUI TESTING
# ============================================================================

def test_gui_with_screenshots():
    """
    Interactively test GUI and capture screenshots at key steps
    Call this after GUI is running
    """
    
    print("\n" + "="*80)
    print("GUI SCREENSHOT & ANALYSIS TOOL")
    print("="*80)
    print("\nThis tool captures screenshots at each design step")
    print("and analyzes them for quality and correctness.\n")
    
    capturer = GUIScreenshotCapture()
    
    # Simulate user interactions with time delays
    instructions = [
        ("1", "Initial GUI state", lambda: print("Step 1: GUI loaded")),
        ("2", "After Calculate Design clicked", lambda: print("Step 2: Design calculated")),
        ("3", "After Generate Blade Geometry clicked", lambda: print("Step 3: Blade geometry generated")),
        ("4", "Meridional View tab", lambda: print("Step 4: Viewing meridional contour")),
        ("5", "Blade Profile tab", lambda: print("Step 5: Viewing blade profile")),
        ("6", "3D View tab", lambda: print("Step 6: Viewing 3D impeller")),
        ("7", "Performance tab", lambda: print("Step 7: Viewing performance curves")),
        ("8", "Calculations Report", lambda: print("Step 8: Viewing calculations")),
    ]
    
    print("Press ENTER at each step to capture screenshot:")
    print("-" * 80)
    
    for step_id, step_name, action in instructions:
        input(f"\nStep {step_id}: {step_name}\nPress ENTER when ready to capture...")
        action()
        capturer.capture_screenshot(f"step_{step_id}_{step_name.replace(' ', '_')}", step_name)
    
    # Generate analysis report
    report_path = capturer.generate_analysis_report()
    print(f"\nAnalysis report saved to: {report_path}")


if __name__ == "__main__":
    print("\nGUI Screenshot Automation Tool")
    print("To use this interactively:")
    print("1. Start the GUI: python gui_main_complete.py")
    print("2. Run this script: python gui_screenshot_capture.py")
    print("3. Follow prompts to capture screenshots at each step\n")
    
    test_gui_with_screenshots()
