# Quick Reference - Clean Project Structure

## 🎯 Where Everything Is

### To Launch the App
```bash
python main.py
```

### To Edit the GUI
📂 Edit: `gui/gui_main_complete.py` (ONLY FILE - 1472 lines)

### To Run Tests
```bash
python tests/simple_test_suite.py      # ✓ 100% passing
python tests/automated_test_suite.py
python tests/self_correcting_analyzer.py
```

### To Read Documentation
📂 `docs/` folder:
- `PROJECT_STRUCTURE.md` - Directory overview
- `STRUCTURE_REORGANIZATION.md` - Before/after structure
- `GUI_CLEANUP.md` - GUI versions clarification
- `IMPLEMENTATION_STATUS.md` - Current status
- `CF_TURBO_QUICK_REFERENCE.md` - Design standards

### To Find Generated Outputs
📂 `exports/` folder:
- `.dxf` - CAD drawings
- `.png` - Visualizations
- `.csv` - Coordinate data
- `.txt` - Calculation reports

---

## 📊 File Organization Summary

```
✅ CLEAN & ORGANIZED
├─ main.py                      ← START HERE
├─ Pump.py                      ← Core calculations
├─ core/                        ← Algorithms (blade, performance, etc.)
├─ gui/
│  ├─ gui_main_complete.py      ← THE GUI FILE
│  ├─ archive/                  ← Old versions (historical)
│  └─ ...
├─ tests/                       ← Test suites
├─ docs/                        ← Documentation
├─ config/                      ← Settings
├─ utils/                       ← Utilities
└─ exports/                     ← Outputs

❌ REMOVED/ARCHIVED
├─ gui_main.py (old)            → gui/archive/
├─ gui_main_core.py             → gui/archive/
├─ gui_main_enhanced.py         → gui/archive/
├─ gui_main_final.py            → gui/archive/
├─ gui_main_comprehensive.py    → gui/archive/
├─ gui_main_comprehensive_fixed.py → gui/archive/
└─ Old root modules (PerformanceAnalysis.py, etc.) → Deleted
```

---

## ✅ What Was Cleaned Up

| Issue | Solution |
|-------|----------|
| 6 conflicting GUI files | Archived 5, kept 1 active |
| Unclear which file to edit | Clear: `gui/gui_main_complete.py` |
| Confusing folder structure | Organized by function |
| Old modules in root | Moved/removed |
| Multiple entry points | Single: `python main.py` |

---

## 🚀 Quick Commands

```bash
# Launch app
python main.py

# Run quick test (4 pump types)
python tests/simple_test_suite.py

# Check system status
python tests/comprehensive_status_check.py

# View GUI file
code gui/gui_main_complete.py

# See documentation
code docs/
```

---

## 📝 Guidelines for Future Work

### Adding New Features
1. Edit: `gui/gui_main_complete.py`
2. Test: `python tests/simple_test_suite.py`
3. Launch: `python main.py` to verify

### Creating New Modules
- **Algorithm** → `core/` folder
- **Utility** → `utils/` folder
- **Test** → `tests/` folder
- **Documentation** → `docs/` folder

### Do NOT
- ❌ Create new gui_main_*.py files
- ❌ Add modules to root directory
- ❌ Keep multiple active versions

---

## 📚 Key Files

| File | Purpose |
|------|---------|
| `main.py` | Application entry point |
| `Pump.py` | Core pump calculation engine |
| `gui/gui_main_complete.py` | GUI (1472 lines, all features) |
| `core/blade_design.py` | 3D blade geometry |
| `core/performance_analysis.py` | H-Q curves, efficiency |
| `tests/simple_test_suite.py` | Quick validation |
| `docs/PROJECT_STRUCTURE.md` | Full directory reference |

---

## Status
✅ **Clean, organized, and ready for development**

Last Updated: 2025-12-15
