# Phase 2: Blade Design & Geometry - Implementation Complete

## Overview
Phase 2 adds comprehensive blade design capabilities to the centrifugal pump design tool, including blade profile generation, 3D geometry, and export functionality.

## New Files Created

### 1. BladeDesign.py
Complete blade design module with the following capabilities:

#### Blade Angle Distribution
- `calculate_blade_angles_distribution()` - Calculates blade angles from hub to shroud
- Supports multiple streamline sections
- Handles varying blade angles across span

#### Blade Geometry
- `calculate_wrap_angle()` - Computes blade wrap angle (theta)
- `calculate_blade_thickness()` - Thickness distribution from inlet to outlet
- `generate_blade_camber_line()` - 3D blade camber line in cylindrical coordinates
- `generate_blade_surface()` - Full 3D blade surfaces for all blades

#### Leading/Trailing Edge
- `calculate_leading_edge()` - LE radius and angle
- `calculate_trailing_edge()` - TE thickness and angle

#### Advanced Features
- `design_splitter_blades()` - Splitter blade design (shorter blades between main blades)
- `calculate_blade_loading()` - Blade loading coefficient and diffusion factor
- `export_blade_coordinates()` - Export to text file for CAD/CAM

### 2. gui_main_enhanced.py
Enhanced GUI with 4 visualization tabs:

#### New Tabs
1. **Meridional View** - Hub and shroud contours
2. **Velocity Triangles** - Inlet and outlet velocity diagrams
3. **Blade Profile** - Unwrapped blade profile (theta vs radius)
4. **3D Blade View** - Interactive 3D visualization of all blades

#### New Controls
- **Blade Parameters Group**:
  - Number of Blades (Z)
  - Inlet Thickness (mm)
  - Outlet Thickness (mm)
  - Splitter Blades count

#### New Buttons
- **Generate Blade Geometry** - Creates 3D blade surfaces
- **Export Coordinates** - Exports blade coordinates to text file

## Usage

### Running the Enhanced Application
```bash
python gui_main_enhanced.py
```

### Workflow
1. **Enter Operating Conditions**
   - Flow rate, head, speed
   - Hub diameter
   - Axial length or ratio

2. **Set Blade Parameters**
   - Number of blades (typically 5-7)
   - Blade thickness at inlet/outlet
   - Splitter blades (optional)

3. **Click "Calculate Design"**
   - Generates impeller dimensions
   - Calculates blade angles
   - Creates meridional contour
   - Shows velocity triangles

4. **Click "Generate Blade Geometry"**
   - Creates 3D blade camber lines
   - Generates all blade surfaces
   - Calculates blade loading
   - Shows 3D visualization

5. **Click "Export Coordinates"**
   - Saves blade coordinates to `blade_coordinates.txt`
   - Format: X, Y, Z, R, Theta

## Key Features Implemented

### Blade Design Calculations
✅ Blade angle distribution (hub to shroud)
✅ Wrap angle calculation
✅ Blade thickness distribution
✅ Leading edge geometry
✅ Trailing edge geometry
✅ Blade loading coefficient
✅ Diffusion factor (performance indicator)

### 3D Geometry Generation
✅ Blade camber line in 3D space
✅ Multiple blade generation (rotation)
✅ Cylindrical to Cartesian conversion
✅ Splitter blade support

### Visualization
✅ 2D blade profile (unwrapped)
✅ 3D blade geometry (all blades)
✅ Interactive matplotlib plots
✅ Multiple view tabs

### Export Capabilities
✅ Blade coordinates export
✅ Text file format (CAD compatible)
✅ Includes cylindrical and Cartesian coordinates

## Technical Details

### Blade Camber Line Generation
The blade camber line is generated using:
- Meridional contour (hub and shroud curves)
- Blade angle distribution (beta1 to beta2)
- Theta angle integration: dθ = tan(β) * dr / r

### 3D Coordinate Systems
- **Cylindrical**: (r, θ, z) - Natural for blade design
- **Cartesian**: (x, y, z) - For 3D visualization and export

### Blade Loading
- **Loading Coefficient**: ψ = 2gH / u2²
- **Diffusion Factor**: DF = 1 - w2/w1
  - DF < 0.6 recommended for good performance

## Output Files

### blade_coordinates.txt
Format:
```
# Blade Camber Line Coordinates
# X(mm)  Y(mm)  Z(mm)  R(mm)  Theta(deg)
0.0000  0.0000  0.0000  0.0000  0.0000
...
```

## Next Steps (Phase 3)

### 3D Model Generation & Export
- [ ] STEP/IGES export
- [ ] STL export for 3D printing
- [ ] Blade surface generation (pressure/suction sides)
- [ ] Fillet design
- [ ] PyVista integration for advanced 3D visualization

### Performance Analysis (Phase 4)
- [ ] 1D performance prediction
- [ ] Head-flow curve generation
- [ ] Efficiency estimation
- [ ] NPSH calculation

## Dependencies
- PySide6 (GUI)
- matplotlib (2D/3D plotting)
- numpy (numerical calculations)
- math (trigonometric functions)

## Notes
- All dimensions in SI units internally (meters)
- Display in mm for user convenience
- Blade angles in degrees for display, radians for calculations
- Default values provided for quick testing

## Validation
The blade design follows standard centrifugal pump design practices:
- Blade angles based on velocity triangles
- Wrap angle from streamline integration
- Thickness distribution typical for cast/machined impellers
- Loading and diffusion factors within acceptable ranges
