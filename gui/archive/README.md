# GUI Cleanup - Archive of Previous Iterations

This folder contains old/outdated GUI versions from previous development iterations.

## What's Here

### Archived Versions
- **gui_main.py** - Early version, outdated
- **gui_main_core.py** - Core attempt, superseded
- **gui_main_enhanced.py** - Enhancement attempt, incomplete
- **gui_main_final.py** - Old "final" version, updated since
- **gui_main_comprehensive.py** - Comprehensive attempt v1, incomplete
- **gui_main_comprehensive_fixed.py** - Comprehensive attempt v2, incomplete

## Current Standard

**Use this:** `../gui_main_complete.py`
- ✅ Latest and most complete version
- ✅ All features working
- ✅ 3D visualization with preset buttons
- ✅ Performance curves, blade design, manufacturing drawings
- ✅ 1472 lines, fully tested

## Why Archive?

1. **Reduce Confusion** - Only one active file to maintain
2. **Cleaner Folder** - Less clutter, easier to navigate
3. **Version Control** - Git tracks history anyway
4. **Maintenance** - No accidental use of old code

## If You Need Old Code

All versions still exist in git history:
```bash
git log --oneline gui_main_*.py
git show <commit>:gui/gui_main_comprehensive.py
```

## To Delete Completely

These can be safely deleted if you're confident:
```bash
rm gui/archive/*
```

---

**Current Active File:** `gui_main_complete.py`

Launch with: `python main.py` or `python gui/gui_main_complete.py`
