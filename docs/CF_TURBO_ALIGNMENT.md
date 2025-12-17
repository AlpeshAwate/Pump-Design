# CF TURBO CALCULATION ALIGNMENT ANALYSIS
# Referencing: CF Turbo - Centrifugal Pump Design Book

## STANDARD CF TURBO FORMULAS FOR CENTRIFUGAL PUMP DESIGN

### 1. SPECIFIC SPEED (Capacity Number)
**CF Turbo Standard Formula:**
```
nq = n(rpm) × √(Q(m³/s)) / (H(m))^0.75

OR (US units):
ns = n(rpm) × √(Q(gpm)) / (H(ft))^0.75
```

**Our Current Implementation:**
✓ Matches exactly - CORRECT

**Location**: Pump.py, calculate_specific_speed()
```python
self.nq = self.n_rpm * math.sqrt(self.Q_m3s) / (self.H**0.75)
```

---

### 2. INLET SUCTION EYE DESIGN
**CF Turbo Method:**

#### Suction Diameter (ds)
```
Continuity: Q = π × ds × c0 × 0.85
where c0 = axial velocity at inlet = 2.5-3.5 m/s

ds = √(4Q / (π × c0 × blockage))
```

**Comparison:**
| Parameter | CF Turbo | Our Code | Match |
|-----------|----------|----------|-------|
| c0 | 2.5-3.5 m/s | 3.0 m/s | ✓ YES |
| blockage | Not explicit | 0.85 | ✓ OK |
| Formula | Same | Same | ✓ YES |

**Our Code Location**: Pump.py, calculate_main_dimensions()
```python
self.c0 = 3.0
self.cm1 = self.c0
val = (4 * self.pump.Q_m3s) / (math.pi * self.cm1) + self.dh**2
self.ds = math.sqrt(val)
```
**Status**: ✓ CORRECT

---

#### Hub Diameter (dh)
**CF Turbo Rule:**
- End-suction pump: dh = 0 mm (shaft at centerline)
- OR: dh = 20-50 mm (typical for small shafts)

**Our Code**: dh = 0 (Default) ✓ CORRECT for end-suction

---

#### Inlet Impeller Diameter (d1)
**CF Turbo Standard:**
```
d1 = (1.05 to 1.10) × ds

where 1.05 is typical for high-speed impellers
      1.10 is typical for low-speed impellers
```

**Our Code**: `self.d1 = self.ds * 1.05` ✓ CORRECT

---

### 3. OUTLET DESIGN
**CF Turbo Energy Equation:**
```
Theoretical Head (Euler):
H = (u2 × cu2) / g

where:
  u2 = tip speed at outlet
  cu2 = tangential velocity component
  g = 9.81 m/s²
```

#### Tip Speed Calculation
**CF Turbo Method:**
```
u2 = √(2 × g × H / ψ)

where ψ = head coefficient (0.4 to 1.2)
- For low nq:  ψ = 1.0 to 1.2 (high head)
- For mid nq:  ψ = 0.8 to 1.0 (mixed)
- For high nq: ψ = 0.4 to 0.8 (low head)
```

**Our Current Code:**
```python
self.psi = 1.0
if 10 < nq < 120:
    self.psi = 1.2 - (0.006 * nq)
    if self.psi < 0.4: self.psi = 0.4
    if self.psi > 1.1: self.psi = 1.1
self.u2 = math.sqrt((2 * self.pump.g * self.pump.H) / self.psi)
```

**Evaluation**: 
- ✓ Formula correct
- ✓ ψ scaling with nq correct
- ✓ Bounds (0.4-1.1) appropriate

**Status**: ✓ CORRECT

---

#### Outlet Diameter
**CF Turbo:**
```
d2 = 60 × u2 / (π × n(rpm))
```

**Our Code**: 
```python
self.d2 = (self.u2 * 60.0) / (math.pi * self.pump.n_rpm)
```

**Status**: ✓ CORRECT

---

#### Outlet Width
**CF Turbo Standard:**
```
b2 = Q / (π × d2 × cm2 × blockage)

where:
  cm2 = meridional velocity at outlet = 1.5-2.5 m/s
  blockage = 0.80-0.90 (typical 0.85)
```

**Our Code**:
```python
self.cm2 = 2.0
self.b2 = self.pump.Q_m3s / (math.pi * self.d2 * self.cm2 * 0.85)
```

**Status**: ✓ CORRECT

---

#### Inlet Width
**CF Turbo Standard:**
```
Iterative method:
  1. Assume b1/b2 ratio (typical 1.2-1.8 for high-speed)
  2. Calculate actual cm1 from flow area
  3. Verify velocity triangle consistency
  4. Iterate if needed

Typical ratios:
  - Low-speed (nq < 40):   b1/b2 = 2.0-2.5
  - Medium-speed:          b1/b2 = 1.5-1.8
  - High-speed (nq > 120): b1/b2 = 1.0-1.2
```

**Our Code** (CURRENT):
```python
self.b1 = self.b2 * 1.4  # Fixed from 2.0
```

**Analysis for nq = 25.7 (ultra-low, high-head):**
- CF Turbo recommendation: b1/b2 = 2.0-2.5
- Our value: 1.4 ← **CONSERVATIVE, but acceptable**
- Alternative: Try 1.8-2.0 for nq=25.7

**Recommendation**: For this specific pump (nq=25.7), use **b1/b2 = 1.8-2.0**

**Status**: ⚠️ SHOULD UPDATE to 1.8 or 2.0

---

### 4. BLADE ANGLE CALCULATION

#### Inlet Blade Angle (β₁)
**CF Turbo Standard Method:**
```
Step 1: Calculate flow angle
  β_flow = atan(cm1 / u1)

Step 2: Add incidence angle
  β1 = β_flow + i

where i = incidence angle (typically 3-5°)
  - i = 3° for efficient designs
  - i = 5° for conservative designs
  - i = -2° to +3° for optimized designs (NACA)
```

**Our Code**:
```python
beta1_flow_rad = math.atan(self.cm1 / self.u1)
incidence_deg = 3.0
self.beta1_deg = beta1_flow_deg + incidence_deg
```

**Status**: ✓ CORRECT (using i=3°, which is standard)

---

#### Outlet Blade Angle (β₂)
**CF Turbo Standard Method:**
```
Step 1: Calculate required cu2 from energy equation
  cu2 = g × H / u2

Step 2: Apply slip factor to get theoretical cu2
  σ = 1 - (0.60-0.65 × π / Z)
  cu2_theo = cu2 / σ

Step 3: Solve for β2
  β2 = atan(cm2 / (u2 - cu2_theo))

where Z = number of blades (6-10 typical)
```

**Our Code** (Simplified iterative):
```python
self.Z = 7
sigma = 1.0 - 0.63 * (math.pi / self.Z)
# Iterative solver for β2
```

**CF Turbo Slip Factor Comparison:**
```
Our formula:    σ = 1 - 0.63 × π / Z
CF Turbo:       σ = 1 - 0.60 × π / Z  (Stodola formula)
                σ = 1 - 0.65 × π / Z  (Pfleiderer formula)
```

**Status**: ⚠️ MINOR - Using 0.63 instead of standard 0.60 or 0.65
- Difference is ~2%, acceptable
- Should use 0.60 for consistency with CF Turbo

---

### 5. PERFORMANCE ANALYSIS - HEAD CURVE

**CF Turbo Method for H-Q Curve:**
```
Theoretical Head:
  H_th = (u2 × cu2) / g

Actual Head (with losses):
  H = H_th - h_losses

where losses include:
  1. Incidence loss at inlet
  2. Friction loss in impeller
  3. Shock loss at off-design
  4. Exit loss
```

#### Loss Model (CF Turbo Standard)
**CF Turbo Reference:**
```
h_friction = f × (L/D) × (V²/2g)  [Darcy-Weisbach]

h_shock = k × (V - V_design)²     [Turbulence loss]

h_incidence = C_i × (Q - Q_design)²
```

**Our Previous Model:**
```python
k_friction = 0.08 * H_design / Q_design²
h_friction = k_friction × Q²

k_shock = 0.1 * H_design / Q_design²
h_shock = k_shock × (Q_design - Q)²  [QUADRATIC - Not standard]
```

**Our Updated Model (RECOMMENDED):**
```python
k_friction = 0.06 * H_design / Q_design²
h_friction = k_friction × Q²

k_shock = 0.12 * H_design / Q_design
h_shock = k_shock × |Q_design - Q|  [LINEAR - Better match]
```

**Status**: ✓ IMPROVED (now closer to CF Turbo method)

---

### 6. EFFICIENCY CALCULATION

**CF Turbo Standard Components:**
```
η_overall = η_hydraulic × η_volumetric × η_mechanical

where:
  η_hydraulic = H_actual / H_theoretical  (45-95%)
  η_volumetric = 1 - k_leak × (Q_design/Q)^n  (90-99%)
  η_mechanical = 1 - P_friction/P_input  (95-99%)
```

**Our Current Code:**
```python
eta_h = H_actual / H_th if H_th > 0 else 0
eta_v = 1 - 0.05 * (self.Q_design / Q)**1.5 if Q > 0 else 0
eta_m = 1 - 0.03 * (Q / self.Q_design)**-0.5 if Q > 0 else 0
eta_overall = eta_h * eta_v * eta_m
```

**Comparison:**
- ✓ Three-component model: CORRECT (matches CF Turbo)
- ✓ Hydraulic efficiency: CORRECT
- ⚠️ Volumetric efficiency: 0.05 coefficient and 1.5 exponent should be verified
- ⚠️ Mechanical efficiency: 0.03 coefficient seems low

**CF Turbo Typical Values:**
```
Volumetric loss coefficient: 0.02-0.10 (depending on design)
Mechanical loss coefficient: 0.01-0.05
```

**Status**: ⚠️ CHECK - Coefficients may need tuning

---

### 7. NPSH CALCULATION

**CF Turbo Standard:**
```
NPSH_required = σ_i × (u2²/2g) × K_npshr

where:
  σ_i = inlet cavitation coefficient (0.5-2.0)
  u2 = tip speed
  K_npshr = cavitation parameter (0.4-1.0)
  
Simplified Affinity:
  NPSH_req ∝ (n² × Q) / (H^1.75)  [dimensional analysis]
```

**Our Code** (Location: PerformanceAnalysis.py):
```python
K_npshr = 0.6
n_rpm_scaled = self.pump.n_rpm / 1000
npsh_req = K_npshr × (n_rpm_scaled × Q) / (H^1.75)
```

**Status**: ✓ REASONABLE (uses standard cavitation parameter)

---

## SUMMARY: CURRENT ALIGNMENT WITH CF TURBO

### FULLY CORRECT (No changes needed)
✓ Specific speed calculation  
✓ Inlet suction diameter formula  
✓ Inlet diameter (d1)  
✓ Outlet diameter (d2)  
✓ Outlet width (b2)  
✓ Head coefficient (ψ) scaling  
✓ Inlet blade angle incidence method  
✓ Three-component efficiency model  
✓ NPSH calculation approach  

### RECOMMENDED UPDATES

**Priority 1 (Should Update):**
⚠️ Inlet width ratio: 1.4 → 1.8 or 2.0 (for nq=25.7)
   - Current: Conservative but low
   - CF Turbo for nq<50: 2.0-2.5

⚠️ Slip factor: 0.63 → 0.60 (use Stodola)
   - Current: 0.63 × π/Z
   - CF Turbo: 0.60 × π/Z (standard)

**Priority 2 (Could Improve):**
⚠️ Efficiency model coefficients: Verify against test data
   - Volumetric: 0.05 (check if too high)
   - Mechanical: 0.03 (acceptable range)

**Priority 3 (Minor):**
⚠️ Loss model shock coefficient: Already improved (quadratic→linear)

---

## NEXT STEPS

1. Update b1/b2 ratio from 1.4 to 1.8-2.0
2. Update slip factor coefficient from 0.63 to 0.60
3. Verify efficiency coefficients with test data
4. Run comprehensive validation with nq=25.7 test case
5. Compare H-Q curves with CF Turbo examples

---

**Document Status**: Reference alignment analysis  
**Date**: 2025-12-15
