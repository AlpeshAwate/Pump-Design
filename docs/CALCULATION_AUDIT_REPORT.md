# CALCULATION AUDIT REPORT - ISSUES FOUND

## Critical Issues

### 1. **Inlet Blade Angle (β1) Too Low**
- **Current**: 8.84° (BELOW minimum 10°)
- **Expected Range**: 10-60°
- **Impact**: Flow will have too much incidence at inlet, causing separation and efficiency loss
- **Root Cause**: Formula `β1 = atan(cm1/u1) + incidence` uses only 3° incidence, but cm1 is too small relative to u1
- **Fix**: Increase incidence angle to 5-6° OR adjust cm1 calculation

### 2. **Blade Wrap Angle Too Small**
- **Current**: 18.89° (BELOW minimum 30°)
- **Expected Range**: 30-120°
- **Impact**: Blade too short, inadequate flow turning capability
- **Root Cause**: Formula `θ = (tan(β1) + tan(β2))/2 × ln(r2/r1)` depends on blade angles
- **Fix**: Depends on fixing β1 first; wrap angle will increase when β1 increases

### 3. **Inlet Width (b1) Slightly Oversized**
- **Current**: 51.57 mm (just over 50 mm limit)
- **Expected Range**: 5-50 mm
- **Root Cause**: `b1 = 2.0 × b2` is too aggressive; typical ratio is 1.2-1.6
- **Fix**: Change `b1 = self.b2 * 2.0` to `b1 = self.b2 * 1.4` in Pump.py line 269

### 4. **H-Q Curve Not Monotonic**
- **Current**: Curve increases then decreases (should be strictly decreasing)
- **Expected**: H decreases monotonically with increasing Q
- **Impact**: Invalid pump characteristic; indicates loss model is wrong
- **Root Cause**: Shock loss term `(Q_design - Q)^2` is too dominant at low Q
- **Fix**: Reduce `k_shock` coefficient or use different loss model

### 5. **Meridional Contour Must Be Generated First**
- **Current**: `generate_blade_camber_line()` called before `generate_meridional_contour()`
- **Expected**: Meridional contour must exist before blade geometry
- **Impact**: hub_curve and shroud_curve are None, causing crashes
- **Fix**: Already fixed in gui_main_complete.py sequence, but need to ensure all flows follow this order

### 6. **Performance Curve Keys Mismatch**
- **Current**: Code generates curves but doesn't store them with expected keys
- **Expected**: Keys should match what audit test expects
- **Fix**: Verify PerformanceAnalysis stores 'efficiency_curve', 'power_curve', 'npsh_curve'

---

## Design Parameter Analysis

### Specific Speed (nq = 25.7)
- **Classification**: Ultra-high head, low flow centrifugal pump
- **Implications**: 
  - Single-stage impeller appropriate
  - Low blade angle acceptable for this type
  - High impeller inlet velocity (17.3 m/s) is normal
  - Low outlet meridional velocity (2 m/s) is acceptable

### Velocity Triangle Issue
- **Inlet calculated meridional velocity**: tan(β1) × u1 = tan(8.84°) × 17.3 = 2.69 m/s
- **Actual programmed cm1**: 1.77 m/s
- **Discrepancy**: Velocity triangle geometry is INCONSISTENT
- **Analysis**: The impeller area calculation doesn't match the angle requirement
  - This means either:
    1. The geometric area is too large, OR
    2. The inlet angle should be different

---

## Recommended Fixes (Priority Order)

### PRIORITY 1: Fix Inlet Width Ratio
**File**: `Pump.py` Line ~269

```python
# BEFORE:
self.b1 = self.b2 * 2.0

# AFTER:
self.b1 = self.b2 * 1.4  # More realistic ratio for high-speed pumps
```

### PRIORITY 2: Fix Loss Model (H-Q Curve)
**File**: `PerformanceAnalysis.py` Line ~56-61

```python
def _get_hydraulic_losses(self, Q):
    """Calculate hydraulic losses (friction and shock)."""
    
    # Reduce shock loss coefficient
    k_friction = (0.08 * self.H_design) / (self.Q_design**2) if self.Q_design > 0 else 0
    h_friction = k_friction * Q**2

    k_shock = (0.1 * self.H_design) / (self.Q_design**2) if self.Q_design > 0 else 0  # Reduced from 0.2
    h_shock = k_shock * (self.Q_design - Q) ** 2
    
    return h_friction + h_shock
```

### PRIORITY 3: Verify Velocity Triangle Consistency
**File**: `Pump.py` Line ~285

Need to verify that the selected inlet diameter (d1) and width (b1) can accommodate cm1 at the calculated angle β1.

Check: `cm1_required = u1 × tan(β1)`
If `cm1_required ≠ cm1_actual`, then either:
- Adjust d1 (change ds multiplier from 1.05)
- Adjust b1 (just fixed above)
- Adjust incidence angle (currently 3°)

### PRIORITY 4: Review Blade Angle Formula
The iteration in `calculate_blade_angles()` should be reviewed for:
- Slip factor calculation (currently 1 - 0.63π/Z)
- Convergence criteria
- Bounds checking (β2 should not hit 45° limit every time)

---

## Testing Strategy

1. **Unit Test**: Validate each formula independently
2. **Integration Test**: Run full design cycle and check all interconnections
3. **Sanity Checks**: Compare against known pump designs (similar nq)
4. **Sensitivity Analysis**: Vary input parameters and observe outputs
5. **Benchmark**: Compare H-Q curves against published centrifugal pump data

---

## Summary Table

| Issue | Severity | Status | Fix |
|-------|----------|--------|-----|
| β1 < 10° | **CRITICAL** | Found | Review inlet angle calc |
| Wrap angle < 30° | **CRITICAL** | Found | Depends on β1 fix |
| H-Q not monotonic | **CRITICAL** | Found | Reduce shock loss coefficient |
| b1 out of range | **MEDIUM** | Found | Change ratio from 2.0 to 1.4 |
| Velocity triangle mismatch | **MEDIUM** | Found | Verify area/angle consistency |
| Meridional contour required first | **MEDIUM** | Found | Already fixed in GUI |
| Performance curve keys | **LOW** | Found | Verify data structure |
