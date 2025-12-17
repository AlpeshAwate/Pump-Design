# Project Structure

Clean, organized directory layout for the Impeller Design system.

## Directory Overview

```
Impeller Design/
├── main.py                    # Main entry point - run this to launch the app
├── Pump.py                    # Core pump calculation engine
├── 
├── core/                      # Core modules
│   ├── __init__.py
│   ├── blade_design.py        # Blade geometry and 3D modeling
│   ├── cfd_export.py          # CAD export functionality
│   ├── design_library.py      # Predefined pump designs
│   ├── design_validation.py   # Validation rules and checks
│   ├── logger.py              # Logging utilities
│   ├── manufacturing_drawing.py # Technical drawings
│   ├── optimization.py        # Design optimization algorithms
│   ├── performance_analysis.py # H-Q curves and efficiency
│   └── project.py             # Project management
│
├── gui/                       # GUI application
│   ├── gui_main_complete.py   # Main GUI (1460+ lines)
│   ├── gui_main*.py           # Alternative GUI versions
│   ├── gui_screenshot_capture.py # Screenshot automation
│   ├── dialogs/               # Dialog windows
│   └── __init__.py
│
├── tests/                     # Test suites
│   ├── simple_test_suite.py   # 4-pump validation (✓ 100% pass)
│   ├── automated_test_suite.py # Comprehensive testing
│   ├── self_correcting_analyzer.py # Auto-analysis tool
│   ├── comprehensive_status_check.py # Full system audit
│   ├── calculation_audit.py   # Calculation verification
│   ├── test_*.py              # Unit tests
│   └── __init__.py
│
├── docs/                      # Documentation
│   ├── README.md              # Project overview
│   ├── PHASE*.md              # Phase summaries
│   ├── IMPLEMENTATION_STATUS.md # Current status
│   ├── CF_TURBO_*.md          # CF TURBO standard references
│   └── Specification.txt      # Design specifications
│
├── config/                    # Configuration
│   ├── settings.json          # Application settings
│   └── __init__.py
│
├── utils/                     # Utility modules
│   ├── logger.py              # Logging
│   ├── unit_conversions.py    # Unit conversion utilities
│   ├── materials.py           # Material properties
│   └── __init__.py
│
├── exports/                   # Design outputs
│   ├── *.dxf                  # CAD drawings
│   ├── *.step                 # 3D models
│   ├── *.csv                  # Coordinates
│   ├── *.png                  # Screenshots and graphs
│   ├── *.txt                  # Calculation reports
│   └── *.docx                 # Word reports
│
├── test_outputs/              # Test reports and analysis
│   ├── reports/               # JSON test reports
│   └── logs/                  # Test execution logs
│
├── Images/                    # Generated visualizations
│   ├── 3d_view.png            # 3D impeller geometry
│   ├── blade_profile.png      # Blade profile plot
│   ├── meridional_view.png    # Meridional contour
│   ├── performance_plot.png   # H-Q and efficiency curves
│   └── velocity_triangles.png # Inlet/outlet triangles
│
├── assets/                    # Static assets
├── design_library/            # Saved designs (JSON)
├── logs/                      # Application logs
│
└── CF Turbo Book/             # Reference documentation
    └── [CF TURBO specifications]
```

## Getting Started

### Launch the Application
```bash
python main.py
```

### Run Tests
```bash
# Quick validation (4 pump types)
python tests/simple_test_suite.py

# Comprehensive testing
python tests/automated_test_suite.py

# Analyze test results
python tests/self_correcting_analyzer.py

# Full system audit
python tests/comprehensive_status_check.py
```

## Module Organization

### Core Modules (`core/`)
Central calculation and analysis engines:
- **blade_design.py** - 3D blade geometry generation
- **performance_analysis.py** - H-Q curves, efficiency calculations
- **optimization.py** - Design parameter optimization
- **design_validation.py** - Validation rules
- **manufacturing_drawing.py** - Technical drawings

### GUI (`gui/`)
User interface components:
- **gui_main_complete.py** - Primary GUI (fully featured)
- **gui_main*.py** - Alternative implementations
- **dialogs/** - Modal windows and input dialogs
- **gui_screenshot_capture.py** - Automated screenshot system

### Tests (`tests/`)
Validation and verification:
- **simple_test_suite.py** ✓ **100% PASS** - Quick validation
- **automated_test_suite.py** - Comprehensive CF TURBO validation
- **self_correcting_analyzer.py** - Auto-analysis and fix suggestions
- **comprehensive_status_check.py** - Full system audit

### Configuration (`config/`)
Application settings and preferences:
- **settings.json** - User preferences, defaults

### Documentation (`docs/`)
Project documentation:
- Implementation plans, status reports, specifications

### Exports (`exports/`)
Generated files:
- DXF/STEP CAD files
- PNG/CSV data exports
- Word reports
- Calculation logs

## System Status

✅ **Core System: PRODUCTION READY**
- All calculations verified against CF TURBO standards
- GUI fully functional with 3D visualization
- Test suite: 100% success rate (4/4 tests passing)
- Self-correction loop implemented

### Last Verification
- Date: 2025-12-15
- All 4 test cases: **PASSED** ✓
- Critical issues: **0**
- System status: **CLEARED** ✓

## Key Features

- ✅ Centrifugal pump design calculations
- ✅ 3D blade visualization with preset views
- ✅ Performance curve generation (H-Q, efficiency)
- ✅ CAD export (DXF, STEP)
- ✅ Design optimization
- ✅ Automated testing and validation
- ✅ Self-correcting feedback loop

## Development Notes

### Adding New Modules
1. Place in appropriate folder (`core/`, `gui/`, `utils/`)
2. Add `__init__.py` if creating new package
3. Update imports in dependent modules
4. Run `tests/simple_test_suite.py` to verify

### File Organization Rules
- **GUI files** → `gui/`
- **Core algorithms** → `core/`
- **Tests** → `tests/`
- **Documentation** → `docs/`
- **Configuration** → `config/`
- **Utilities** → `utils/`
- **Generated outputs** → `exports/`

### Import Pattern
```python
# From gui_main_complete.py (in gui/ folder):
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Pump import CentrifugalPump
from core.blade_design import BladeDesign
```

## Contact & Support

For issues or improvements, refer to:
- Implementation status: `docs/IMPLEMENTATION_STATUS.md`
- CF TURBO reference: `docs/CF_TURBO_QUICK_REFERENCE.md`
- Test results: `test_outputs/reports/`
