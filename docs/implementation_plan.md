# Centrifugal Pump Design Software - Implementation Plan

This plan outlines the architecture for a Python-based desktop application for designing centrifugal pumps (Impeller, Diffuser, Volute).

## 1. Application Architecture (GUI)

We will use **PyQt6** for the Graphical User Interface to provide a professional, desktop-application experience similar to engineering software like CFturbo.

### **Main Window Layout**
*   **Menu Bar:** File (Save/Load), Units, Help.
*   **Workflow Ribbon/Sidebar:** Navigation steps (Project Info -> Impeller -> Stator -> Volute -> Output).
*   **Central Viewport:** Interactive 2D plots (Matplotlib canvas).
*   **Properties Panel:** Input fields for the currently selected component.

### **Tech Stack**
*   **Language:** Python 3.x
*   **GUI:** PyQt6 (Widgets, Layouts)
*   **Plotting:** `matplotlib.backends.backend_qtagg` for embedding plots.
*   **Data:** `numpy` for calculations.

## 2. Core Classes (Logic)

The existing `CentrifugalPump` and `Impeller` classes will be integrated into this new structure.

### `CentrifugalPump` (Project Container)
*   Holds the global operating point ($Q, H, n$).
*   Manages the list of components (Impeller, Diffuser, Volute).

### `Impeller` (Component)
*   *Status:* Partially Implemented.
*   **Updates Needed:**
    *   Refine Bezier control points calculation.
    *   Add 3D blade coordinate generation (Conformal mapping or simple ruled surface).

### `Diffuser` (New Component)
*   **Types:** Vaneless (common), Vaned (for high head).
*   **Key Calculations:**
    *   Inlet diameter $d_3$ (usually $d_3 > d_2$ with a gap).
    *   Width $b_3$ (often equal to $b_2$ or slightly larger).
    *   For Vaned: Number of vanes, inlet angle matching impeller outflow angle $\alpha_2$.

### `Volute` (New Component)
*   **Function:** Collect flow and convert velocity to pressure.
*   **Key Calculations (Stepanoff Method):**
    *   Throat Area calculation.
    *   Cross-sectional area distribution $A(\theta)$ proportional to angular position.
    *   Cutwater radius.

## 3. Step-by-Step Implementation

### Phase 1: GUI Skeleton & Integration
1.  Create `main.py` with the PyQt6 application structure.
2.  Create a `MainWindow` class.
3.  Embed the existing `Pump.py` logic into a "Calculation Engine".
4.  Create Input Widgets for $Q, H, n$.

### Phase 2: Impeller Visualization in GUI
1.  Add a Matplotlib Canvas widget.
2.  Connect the `Impeller.plot_meridional()` output to this canvas.
3.  Make inputs "live" (re-calculate on change or "Apply" button).

### Phase 3: Diffuser & Volute Logic
1.  Implement `Diffuser` class in `Pump.py`.
2.  Implement `Volute` class in `Pump.py`.
3.  Add tabs/steps in the GUI for these components.

### Phase 4: Export & Report
1.  Generate a PDF or Text report with all design data.
2.  Export geometry (points) to CSV.

## 4. Todo List
- [ ] Install `PyQt6` (User needs to have this, I will assume it's available or ask to install).
- [ ] Refactor `Pump.py` to be importable and state-free (done, mostly).
- [ ] Create `gui_app.py`.