# Next Feature: Exception Classes & Error Handling

**Status:** Ready to start  
**Estimated Duration:** 2-3 days  
**Priority:** HIGH  
**Effort Level:** MEDIUM  

---

## Overview

Feature #1 (merge duplicate engines) is complete. Now we implement **Feature #2: Custom Exception Classes and Error Handling**.

This is the second high-priority item that prevents silent failures and improves code reliability.

---

## What Problem Does This Solve?

### Current Problem
When invalid inputs are given to pump calculations, one of several bad things happens:

1. **Silent Failures:**
   ```python
   pump = CentrifugalPump(Q=-100, H=50, n=2900)  # Negative flow!
   # No error, just proceeds with garbage calculation
   pump.calculate_efficiency()  # Returns NaN or nonsensical value
   ```

2. **Generic Python Errors:**
   ```python
   pump = CentrifugalPump(Q=0, H=50, n=2900)
   pump.calculate_efficiency()  # Returns ZeroDivisionError
   # User sees cryptic error with no context
   ```

3. **Cascading Failures:**
   ```python
   # Invalid input propagates through multiple calculations
   # before anyone notices something is wrong
   ```

### Why This Matters
- **User Experience:** Users don't know what went wrong or how to fix it
- **Debugging:** Stack traces don't indicate the actual problem
- **Data Integrity:** Invalid designs can be exported
- **GUI Crashes:** Unhandled exceptions crash the entire application

---

## Solution: Custom Exceptions

### New File: `core/exceptions.py`

```python
"""Custom exceptions for pump design domain."""

class PumpDesignError(Exception):
    """Base exception for all pump design errors."""
    pass

class ValidationError(PumpDesignError):
    """Raised when input parameters are invalid."""
    pass

class CalculationError(PumpDesignError):
    """Raised when calculation produces invalid results."""
    pass

class DesignError(PumpDesignError):
    """Raised when design violates engineering constraints."""
    pass

class ExportError(PumpDesignError):
    """Raised when export operation fails."""
    pass
```

### Updated: `core/pump.py` (with validation)

Example of how calculations change:

```python
# BEFORE: No validation
def __init__(self, flow_rate_m3h, head_m, speed_rpm, ...):
    self.Q_m3h = flow_rate_m3h  # Could be negative!
    self.H = head_m              # Could be zero!
    self.n_rpm = speed_rpm       # Could be zero!

# AFTER: With validation
from core.exceptions import ValidationError

def __init__(self, flow_rate_m3h, head_m, speed_rpm, ...):
    # Validate inputs before using them
    if flow_rate_m3h <= 0:
        raise ValidationError(
            f"Flow rate must be > 0 m3/h, got {flow_rate_m3h}. "
            f"Check your input - this is often a unit conversion issue."
        )
    if head_m <= 0:
        raise ValidationError(
            f"Head must be > 0 m, got {head_m}. "
            f"Design head should be positive value."
        )
    if speed_rpm <= 0:
        raise ValidationError(
            f"Speed must be > 0 rpm, got {speed_rpm}. "
            f"Typical pump speeds: 500-6000 rpm."
        )
    
    # Now safe to use
    self.Q_m3h = flow_rate_m3h
    self.H = head_m
    self.n_rpm = speed_rpm
```

### Updated: GUI (with error handling)

```python
# In gui_main_complete.py

def run_calculation(self):
    """Run pump design calculation with error handling."""
    try:
        # Get user inputs
        Q = float(self.input_flow_rate.text())
        H = float(self.input_head.text())
        n = float(self.input_speed.text())
        
        # Create pump (may raise ValidationError)
        pump = CentrifugalPump(Q, H, n)
        pump.calculate_specific_speed()
        
        # Generate blade (may raise DesignError)
        blade = BladeDesign(pump)
        blade.generate_blade_geometry()
        
        # Update UI with results
        self.display_results(pump, blade)
        self.status_bar.showMessage("Calculation successful", 3000)
        
    except ValidationError as e:
        # User input was invalid
        self.show_error_dialog(
            "Invalid Input",
            f"Please check your inputs:\n\n{e}"
        )
    except DesignError as e:
        # Design violates constraints
        self.show_error_dialog(
            "Design Constraint Violated",
            f"This design doesn't work:\n\n{e}\n\n"
            f"Try different parameters (lower speed, higher head, etc.)"
        )
    except CalculationError as e:
        # Calculation failed
        self.show_error_dialog(
            "Calculation Error",
            f"Mathematics failed:\n\n{e}\n\n"
            f"This is usually a sign of extreme input values."
        )
    except Exception as e:
        # Unexpected error
        logger.error(f"Unexpected error in calculation: {e}", exc_info=True)
        self.show_error_dialog(
            "Unexpected Error",
            f"Something went wrong:\n{e}\n\n"
            f"Check the log file for details."
        )
```

---

## Files to Create/Modify

### Create (New Files)
- `core/exceptions.py` - Custom exception classes (20-30 lines)

### Modify (Existing Files)
- `core/pump.py` - Add validation in `__init__` and key methods (50-100 lines added)
- `core/blade_design.py` - Add validation and error handling (30-50 lines added)
- `core/performance_analysis.py` - Add error handling (20-30 lines added)
- `core/optimization.py` - Add error handling (20-30 lines added)
- `gui/gui_main_complete.py` - Add try-catch blocks (100-150 lines added)

### Total Impact
- **New Code:** ~200-300 lines
- **Modified Code:** ~200-300 lines
- **Time Estimate:** 2-3 days
- **Testing:** Add error cases to test suite

---

## Implementation Checklist

When Feature #2 starts:

- [ ] Create `core/exceptions.py` with all exception classes
- [ ] Add input validation to `core/pump.py.__init__()`
- [ ] Add validation to `core/pump.py.calculate_*()` methods
- [ ] Add error handling to `gui_main_complete.py.run_calculation()`
- [ ] Add error handling to export functions
- [ ] Add try-catch to optimization thread
- [ ] Test each exception with invalid inputs
- [ ] Update user to show helpful error messages
- [ ] Create test cases for error conditions
- [ ] Document all exceptions in docstrings

---

## Example Usage After Feature #2

### Good: User gets helpful error
```python
>>> pump = CentrifugalPump(Q=-100, H=50, n=2900)
ValidationError: Flow rate must be > 0 m3/h, got -100.
Check your input - this is often a unit conversion issue.
```

### Good: User gets design guidance
```python
>>> pump = CentrifugalPump(Q=10, H=500, n=2900)
>>> blade = BladeDesign(pump)
>>> blade.generate_blade_geometry()
DesignError: Specific speed nq=2.1 is too low for radial impeller.
Try: Lower head (shorter impeller), or higher speed (more compact).
```

### Good: GUI shows friendly dialog
```
[!] Design Constraint Violated
This design doesn't work:

Specific speed out of range. Expected 10-120 for
radial impeller, got 2.1.

Try different parameters (lower speed, higher head, etc.)
```

---

## Success Criteria

After Feature #2 is complete:

- ✅ All invalid inputs caught before calculation
- ✅ Error messages are helpful to user (not cryptic)
- ✅ GUI never crashes with unhandled exceptions
- ✅ All exceptions are domain-specific (not generic Python)
- ✅ Test coverage includes error cases (30+ tests)
- ✅ Documentation explains each exception

---

## Ready to Start?

When you're ready to implement Feature #2, say:

> "Let's do Feature #2: Create exception classes and error handling"

And I'll:
1. Create `core/exceptions.py`
2. Add validation to all calculation modules
3. Update GUI with error handling
4. Create comprehensive test cases
5. Verify everything works safely

---

## Questions Before Starting?

- Want to customize exception messages?
- Prefer different exception hierarchy?
- Want additional exception types?
- Preference for error UI (dialogs, status messages, etc.)?

Let me know if you'd like to proceed or modify the plan!
