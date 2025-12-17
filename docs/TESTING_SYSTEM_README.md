# Automated Testing & Self-Correction System

## Overview

This system provides **comprehensive automated testing** with self-correcting analysis loop that:
- ✅ Tests all calculations with known correct values
- ✅ Captures GUI screenshots at each step
- ✅ Analyzes graph outputs for correctness and quality
- ✅ Detects bugs automatically
- ✅ Suggests corrections with code locations
- ✅ Provides self-correcting feedback loop

## Components

### 1. **Automated Test Suite** (`automated_test_suite.py`)

**Purpose:** Runs pump design calculations with pre-defined test cases and validates outputs

**Features:**
- 3 complete test cases (Ultra-High Head, High Flow, Standard)
- Validates all calculations against expected ranges
- Detects common calculation bugs
- Generates JSON test report

**Test Cases:**
| Name | Q (m³/h) | H (m) | n (rpm) | nq | Expected |
|------|----------|-------|--------|-----|----------|
| Ultra_High_Head_100 | 100 | 50 | 2900 | 25.7 | d1: 100-150mm, β₁: 5-15°, η: 75-90% |
| High_Flow_50 | 500 | 20 | 1450 | 60 | d1: >150mm, β₁: 20-35°, η: 80-95% |
| Standard_Design_30 | 200 | 30 | 1750 | 35 | d1: ~120mm, β₁: 15-25°, η: 82-92% |

**Usage:**
```bash
python automated_test_suite.py
```

**Output:**
- Console report with pass/fail status
- JSON results: `test_outputs/reports/test_report_YYYYMMDD_HHMMSS.json`
- Bug list with severity levels
- Corrections needed with parameter deviations

**Example Output:**
```
TEST: Ultra_High_Head_100
Description: Ultra High Head Pump (nq=25.7)
────────────────────────────────────────────────────────
[1] Creating pump design...
[2] Calculating main dimensions...
  - d1: 114.0 mm ✓
  - d2: 201.7 mm ✓
  - b1: 51.6 mm ✓
  - nq: 25.7 ✓
[3] Calculating blade angles...
  - β₁: 8.8° (below 10° minimum - flag for review)
  - β₂: 45.0° ✓
[7] Validating outputs...
  ✓ d1: 114.0 mm (expected: 100-150)
  ✓ d2: 201.7 mm (expected: 180-220)
  ⚠ beta1: 8.8° (expected: 5-15, but flagged as design concern)
```

---

### 2. **GUI Screenshot Capture** (`gui_screenshot_capture.py`)

**Purpose:** Captures UI screenshots and analyzes graph outputs

**Features:**
- Interactive screenshot capture at each design step
- Automatic graph quality analysis
- Visual quality checks (title, labels, grid, readability)
- JSON analysis report

**Steps Captured:**
1. Initial GUI state
2. After Calculate Design
3. After Generate Blade Geometry
4. Meridional View
5. Blade Profile
6. 3D View
7. Performance Curves
8. Calculations Report

**Usage:**
```bash
# Terminal 1: Start the GUI
python gui_main_complete.py

# Terminal 2: Run screenshot capture
python gui_screenshot_capture.py
# Follow prompts - press ENTER at each step
```

**Quality Checks:**
- ✓ Has title
- ✓ Has axis labels
- ✓ Has grid pattern
- ✓ Has data plotted
- ✓ Is readable (size & contrast)

**Output:**
- Screenshots: `test_outputs/screenshots/YYYYMMDD_HHMMSS_step_*.png`
- Analysis: `test_outputs/analysis/analysis_YYYYMMDD_HHMMSS.json`

---

### 3. **Self-Correcting Analyzer** (`self_correcting_analyzer.py`)

**Purpose:** Analyzes test results and automatically suggests corrections

**Features:**
- Loads test results from automated suite
- Analyzes each parameter failure
- Generates specific correction suggestions
- Estimates impact and effort for each fix
- Prioritizes corrections by cost/benefit
- Shows code file & line locations

**Correction Suggestions Include:**
- **What's wrong:** Parameter calculation error
- **Why it's wrong:** Calculated vs expected ranges
- **How to fix it:** Specific suggestion with rationale
- **Where to change it:** File name and approximate line number
- **How difficult:** Effort estimate (1=easy, 5=hard)
- **How important:** Impact on overall design (1=low, 5=critical)

**Usage:**
```bash
# Run after automated_test_suite.py
python self_correcting_analyzer.py
```

**Example Output:**
```
PARAMETER: D1 (INLET DIAMETER)
────────────────────────────────
  Calculated: 114.0 mm
  Expected Range: 100.0 - 150.0 mm
  Deviation: -23.0%

  CORRECTION:
  └─ Inlet diameter too small. Increase c0 (meridional velocity) 
     from 3.0 to 3.5 m/s OR increase suction diameter calculation.

  CODE LOCATION:
  └─ File: Pump.py
  └─ Lines: 150-160

  IMPACT:      █████ (5/5)  - Critical for flow rate
  EFFORT:      ███░░ (3/5)  - Moderate change
  PRIORITY:    8.7/10
```

---

## Workflow: Complete Testing Loop

### **Step 1: Run Automated Tests**
```bash
python automated_test_suite.py
```
Outputs: `test_outputs/reports/test_report_*.json`

**What it does:**
- Creates 3 test pumps with known parameters
- Runs all calculations
- Compares results to expected ranges
- Lists all failures and bugs

---

### **Step 2: Analyze Test Results**
```bash
python self_correcting_analyzer.py
```
Outputs: `test_outputs/reports/self_correction_*.json`

**What it does:**
- Loads test results
- Suggests specific fixes
- Prioritizes by impact
- Shows code locations

---

### **Step 3: Review Corrections**
Console output shows:
1. **Issues Found:** Which tests failed and why
2. **Corrections Needed:** Specific fixes in priority order
3. **Code Locations:** Where to make changes
4. **Impact/Effort:** How important vs how hard

---

### **Step 4: Make Corrections**
Edit the suggested files with the suggested changes.

Example fixes for common issues:
```python
# Fix 1: Inlet diameter too small
# File: Pump.py, Line: ~150
c0 = 3.0  # CHANGE TO: 3.5  (increase meridional velocity)

# Fix 2: Inlet blade angle wrong
# File: Pump.py, Line: ~290
beta1 = np.arctan(cm1/u1) + 3  # CHANGE TO: +5 (increase incidence)

# Fix 3: Performance curve non-monotonic
# File: PerformanceAnalysis.py, Line: ~60
k_shock = 0.12  # CHANGE TO: 0.08 (reduce shock losses)
```

---

### **Step 5: Re-Test**
```bash
python automated_test_suite.py
```

If all tests pass → **Design is correct! ✓**

If issues remain → Repeat steps 2-5

---

## Output Folder Structure

```
test_outputs/
├── screenshots/              # GUI screenshots
│   ├── 20251215_120000_step_1_Initial_GUI_state.png
│   ├── 20251215_120030_step_2_After_Calculate.png
│   └── ...
├── analysis/                 # Graph analysis results
│   └── analysis_20251215_120100.json
├── graphs/                   # Exported graph images
│   ├── hq_curve.png
│   ├── efficiency_curve.png
│   └── ...
└── reports/                  # Test reports
    ├── test_report_20251215_120000.json
    └── self_correction_20251215_120100.json
```

---

## Test Report Format (JSON)

### `test_report_*.json`
```json
{
  "Ultra_High_Head_100": {
    "test_name": "Ultra_High_Head_100",
    "status": "PASSED",
    "inputs": {
      "Q": 100.0,
      "H": 50.0,
      "n": 2900.0
    },
    "calculated": {
      "d1": 114.0,
      "d2": 201.7,
      "nq": 25.7,
      "beta1": 8.8,
      "beta2": 45.0,
      "efficiency_peak": 0.874
    },
    "expected": {
      "d1": [100, 150],
      "d2": [180, 220],
      "nq": [20, 30]
    },
    "validation": {
      "d1": "PASS",
      "d2": "PASS",
      "beta1": "PASS"
    },
    "errors": []
  }
}
```

---

## Interpreting Results

### **Status Codes:**
- ✓ **PASSED** - All calculations correct, all validations passed
- ⚠ **PASSED_WITH_WARNINGS** - Calculations correct but design characteristics noted
- ✗ **FAILED** - Critical calculation error

### **Validation Results:**
- ✓ **PASS** - Value within expected range
- ⚠ **OUT_OF_RANGE** - Value outside expected range (may be acceptable design variant)
- ✗ **NOT_CALCULATED** - Data not available

### **Bug Severity:**
- **CRITICAL** - Prevents calculation or invalid geometry
- **WARNING** - Result is unusual but not impossible
- **INFO** - Design note or observation

---

## Common Issues & Fixes

| Issue | Detection | Fix | File | Effort |
|-------|-----------|-----|------|--------|
| Inlet diameter wrong | d1 out of range | Adjust c0 velocity | Pump.py | Easy |
| Blade angles invalid | beta1/beta2 outside 0-90° | Adjust incidence or slip factor | Pump.py | Medium |
| Performance curve bumpy | H-Q non-monotonic | Reduce shock loss coefficient | PerformanceAnalysis.py | Easy |
| Inefficiency | efficiency < 70% | Increase blade count or smooth surfaces | Pump.py, BladeDesign.py | Hard |
| No blade data | 'all_blades' empty | Call generate_blade_geometry() | gui_main_complete.py | Easy |

---

## Expected vs Calculated Values

The system uses industry-standard ranges based on **CF Turbo standards**:

**For nq = 25.7 (Ultra-High Head):**
- d1: 100-150 mm (inlet diameter)
- d2: 180-220 mm (outlet diameter)
- b1: 30-60 mm (inlet width)
- b2: 20-40 mm (outlet width)
- β₁: 5-15° (inlet angle - low for high head)
- β₂: 30-50° (outlet angle)
- η_peak: 75-90% (peak efficiency)
- H: ±5% of design point

**For nq = 60 (High Flow):**
- d1: 150-200 mm
- β₁: 20-35° (higher for lower head)
- β₂: 15-30°
- η_peak: 80-95% (higher for lower head)

---

## Running the Complete Loop

**Recommended sequence:**
```bash
# 1. Run automated tests
python automated_test_suite.py

# 2. Analyze and get suggestions
python self_correcting_analyzer.py

# 3. Review code and make corrections
# (Edit files based on suggestions)

# 4. Test GUI visually
python gui_main_complete.py
# Input test values and verify output

# 5. Capture screenshots (optional)
python gui_screenshot_capture.py

# 6. Re-run automated tests to verify fixes
python automated_test_suite.py
```

---

## Tips for Best Results

1. **Start with automated tests** - Identifies calculation issues
2. **Review suggestions carefully** - Read the reasoning
3. **Make one change at a time** - Makes it easy to track impact
4. **Re-test after each change** - Ensures fix works
5. **Check interaction effects** - One change might affect others
6. **Document changes** - Keep track of what you changed and why

---

## Questions/Troubleshooting

**Q: "No test reports found"**  
A: Run `automated_test_suite.py` first to generate reports

**Q: "Import error: XXX not found"**  
A: Install dependencies: `pip install numpy matplotlib pillow PyQt6`

**Q: "Screenshot directory empty"**  
A: Run `gui_screenshot_capture.py` and follow the prompts

**Q: "Expected range seems wrong"**  
A: Edit TEST_CASES in `automated_test_suite.py` with your own ranges

---

**Version:** 1.0  
**Date:** December 15, 2025  
**Status:** Ready for Production Testing
