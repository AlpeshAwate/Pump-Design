
# Centrifugal Pump Design Calculation Sheet
**Generated:** 2025-12-12 23:32:32

---

## 1. Design Inputs & Operating Point
| Parameter              | Value                                            |
|------------------------|--------------------------------------------------|
| Flow Rate (Q)          | 100.000 m³/h (0.0278 m³/s) |
| Total Head (H_total)   | 50.00 m                         |
| Speed (n)              | 2900.0 rpm                         |
| Stages                 | 1                               |
| **Head per Stage (H)** | **50.00 m**                           |
| Hub Diameter (dh)      | 0.00 mm                 |
| Fluid Density (ρ)      | 998.0 kg/m³                         |
| Gravity (g)            | 9.81 m/s²                            |

---

## 2. Key Performance Indicators & Validation
This section validates the primary non-dimensional parameters against typical industry ranges for radial pumps.

| Parameter           | Value | Ideal Range | Status |
|---------------------|-------|-------------|--------|
| Specific Speed (nq) | 25.71  | 15-50  | Good |
| Head Coefficient (ψ) | 1.05  | 0.8-1.1  | Good |
| Inlet Velocity (cm1) | 1.77 m/s | 2.0-4.0 m/s | Needs Review |
| Outlet Velocity (cm2) | 2.00 m/s | 1.8-3.5 m/s | Good |

**Pump Type based on nq:** Radial

---

## 3. Calculation Details & Assumptions

### 3.1. Specific Speed (nq)
*Formula: `nq = n[rpm] * (Q[m³/s])**0.5 / (H[m])**0.75`*
- `nq = 2900.0 * (0.0278)**0.5 / (50.00)**0.75`
- **Result: nq = 25.71**

### 3.2. Impeller Outlet Design (d2, u2, b2)
- **Assumption:** Head coefficient (ψ) is estimated empirically from nq.
- *Formula: `ψ = 1.2 - 0.006 * nq`*
- `ψ = 1.2 - 0.006 * 25.71 = 1.046`
- **Assumption:** Tip speed (u2) is calculated from the actual head and ψ.
- *Formula: `u2 = (2 * g * H / ψ)**0.5`*
- `u2 = (2 * 9.81 * 50.00 / 1.046)**0.5 = 30.63 m/s`
- **Outlet Diameter (d2):**
- *Formula: `d2 = u2 * 60 / (π * n)`*
- `d2 = 30.63 * 60 / (π * 2900.0) = 201.71 mm`
- **Outlet Width (b2):**
- **Assumption:** Meridional velocity at outlet (cm2) is set to `2.00 m/s` for pressure recovery.
- **Assumption:** Outlet blockage factor is `0.85`.
- *Formula: `b2 = Q / (π * d2 * cm2 * blockage)`*
- `b2 = 0.0278 / (π * 0.202 * 2.00 * 0.85) = 25.79 mm`

### 3.3. Impeller Inlet Design (d1, b1)
- **Assumption:** Inlet absolute velocity (c0) is `3.00 m/s`. This is a crucial value for NPSH performance.
- **Suction Diameter (ds):**
- *Formula: `ds = (4*Q/(π*cm1) + dh²)**0.5`*
- `ds = (4*0.0278/(π*1.77) + 0.000²)**0.5 = 108.58 mm`
- **Inlet Diameter (d1):**
- **Assumption:** d1 is `5%` larger than ds to account for blade nose thickness.
- *Formula: `d1 = ds * 1.05`*
- `d1 = 108.58 * 1.05 = 114.01 mm`

### 3.4. Blade Angles (β1, β2)
- **Assumption:** No pre-swirl at inlet (`cu1 = 0`).
- **Inlet Blade Angle (β1):**
- *Formula: `β1 = arctan(cm1 / u1) + incidence`*
- `u1 = π * 0.114 * 2900.0 / 60 = 17.31 m/s`
- **Assumption:** A fixed incidence angle of `3.0°` is added for shockless entry.
- `β1 = arctan(1.77 / 17.31) + 3.0° = 8.84°`
- **Outlet Blade Angle (β2):**
- **Assumption:** A conservative hydraulic efficiency `η_h = 0.70` is used to find theoretical head.
- `H_th = 50.00 / 0.70 = 71.43 m`
- `cu2 = g * H_th / u2 = 9.81 * 71.43 / 30.63 = 22.88 m/s`
- **Assumption:** Stanitz slip factor `σ = 1 - 0.63*π / Z`.
- `σ = 1 - 0.63*π / 6 = 0.670`
- *Formula: `β2 = arctan(cm2 / (u2 - cu2/σ))`*
- `β2 = arctan(2.00 / (30.63 - 22.88/0.670)) = 45.00°`

---

## 4. Meridional Curve Calculations
The hub and shroud curves are generated using cubic Bézier curves:
`B(t) = (1-t)³*P0 + 3(1-t)²*t*P1 + 3(1-t)*t²*P2 + t³*P3`

| Curve  | P0 (z,r) | P1 (z,r) | P2 (z,r) | P3 (z,r) |
|--------|----------|----------|----------|----------|
| **Hub**    | (0.0, 0.0) | (24.2, 0.0) | (80.7, 60.5) | (80.7, 100.9) |
| **Shroud** | (0.0, 54.3) | (29.0, 54.3) | (52.2, 60.5) | (54.9, 100.9) |
*All coordinates are in mm.*

---

## 5. Scope for Improvement
- **Validation:** The values marked with Needs Review or Warning are outside typical ranges and should be investigated. Adjusting input parameters or Bezier curve controls may be necessary.
- **Efficiency `η_h`:** The current hydraulic efficiency is a fixed, conservative assumption. A more accurate estimate based on empirical charts (e.g., from Gülich or Lobanoff & Ross) would yield a more precise outlet blade angle `β2`.
- **Blade Angles:** The incidence angle and slip factor are based on simplified empirical formulas. For a final design, these should be refined based on the specific pump type and desired performance characteristics.
- **CFD Analysis:** The current design is based on 1D bulk flow calculations. A full 3D Computational Fluid Dynamics (CFD) analysis is recommended to validate the performance, identify flow separation, and optimize the blade and casing geometry for higher efficiency and better NPSH performance.
- **Optimization Tab:** Use the 'Optimization' tab to automatically find better Bezier curve parameters or blade counts to maximize the theoretical efficiency.

