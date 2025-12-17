# Comprehensive Calculation Review Feature Design

## Overview
This feature will provide a dedicated tab that displays all calculations made during the pump design process, with the ability to export to a professionally formatted Word document.

## Requirements

### 1. Calculation Review Tab
- Display all calculations in a structured, organized format
- Show calculations for all curves (meridional, velocity triangles, blade profiles)
- Include all diameter calculations and key dimensions
- Provide clear unit definitions at the top
- Allow users to review calculations before export

### 2. Word Export Functionality
- Export to .docx format using python-docx
- Professional project report styling
- Proper headings, sections, and formatting
- Include tables for key parameters
- Add explanatory text for each calculation
- Include unit definitions and conversion factors
- Support for images/graphs (optional)

### 3. Data Organization
- Collect calculations from all modules (Pump, Impeller, BladeDesign, etc.)
- Organize by calculation type (inlet design, outlet design, performance, etc.)
- Include intermediate calculation steps
- Show final results with proper units

## Implementation Plan

### 1. Create Calculation Review Tab
```mermaid
graph TD
    A[Calculation Review Tab] --> B[Unit Definitions Section]
    A --> C[Design Inputs Section]
    A --> D[Specific Speed Calculations]
    A --> E[Impeller Inlet Design]
    A --> F[Impeller Outlet Design]
    A --> G[Blade Angle Calculations]
    A --> H[Diffuser Dimensions]
    A --> I[Volute Dimensions]
    A --> J[Performance Calculations]
    A --> K[Export Button]
```

### 2. Word Export Structure
```
CENTRIFUGAL PUMP DESIGN REPORT
================================

1. UNIT DEFINITIONS
   - Flow Rate: m³/h, m³/s
   - Head: meters
   - Speed: rpm
   - Diameter: mm
   - Pressure: Pa, bar
   - Temperature: °C

2. DESIGN INPUTS
   - Flow Rate: 100 m³/h
   - Head: 50 m
   - Speed: 2900 rpm
   - Stages: 1
   - Hub Diameter: 0 mm

3. SPECIFIC SPEED CALCULATION
   - Formula: nq = n × √Q / H^0.75
   - Calculation: 2900 × √(100/3600) / 50^0.75
   - Result: nq = 25.3
   - Pump Type: Radial

4. IMPELLER INLET DESIGN
   - Suction Diameter Calculation
   - Inlet Diameter Calculation
   - Inlet Width Calculation

5. IMPELLER OUTLET DESIGN
   - Head Coefficient Calculation
   - Tip Speed Calculation
   - Outlet Diameter Calculation
   - Outlet Width Calculation

6. BLADE ANGLE CALCULATIONS
   - Inlet Blade Angle (β1)
   - Outlet Blade Angle (β2)
   - Number of Blades

7. DIFFUSER DIMENSIONS
   - Inlet Diameter (d3)
   - Outlet Diameter (d4)

8. VOLUTE DIMENSIONS
   - Throat Diameter
   - Base Circle

9. PERFORMANCE CALCULATIONS
   - Efficiency Curve
   - Power Requirements
   - NPSH Calculations

10. SUMMARY TABLE
    | Parameter | Value | Unit |
    |-----------|-------|------|
    | Flow Rate | 100 | m³/h |
    | Head | 50 | m |
    | etc. | | |
```

### 3. Technical Implementation

#### Data Collection
- Create a `CalculationCollector` class to gather data from all modules
- Implement methods to extract calculations from Pump, Impeller, BladeDesign, etc.
- Store calculations in a structured format for display and export

#### Word Export
- Use python-docx for document generation
- Create styled headings and sections
- Implement table generation for parameter summaries
- Add proper formatting (bold, italics, bullet points)
- Include page breaks and section breaks as needed

#### UI Integration
- Add a new tab to the main application window
- Create a scrollable text display for calculations
- Add an export button with file dialog
- Include status messages for export progress

## Timeline

1. Day 1: Design UI layout and data collection framework
2. Day 2: Implement calculation display functionality
3. Day 3: Develop Word export functionality
4. Day 4: Add styling and formatting
5. Day 5: Testing and bug fixing

## Dependencies

- python-docx (for Word export)
- Existing calculation modules (Pump, Impeller, etc.)
- Matplotlib (for potential graph inclusion)

## Success Criteria

- All calculations are displayed clearly in the tab
- Word export produces a professional-looking report
- Report includes all required sections and calculations
- Export process is reliable and handles errors gracefully
- Users can easily review and understand all calculations