# unit_conversions.py

"""
Module for handling unit conversions between Metric (SI) and Imperial systems.
All internal calculations should ideally use SI units. Conversions happen at the GUI boundary.
"""

# --- Length Conversions ---
MM_TO_M = 1 / 1000
M_TO_MM = 1000
IN_TO_M = 0.0254
M_TO_IN = 1 / IN_TO_M
FT_TO_M = 0.3048
M_TO_FT = 1 / FT_TO_M

# --- Flow Rate Conversions ---
M3PERHR_TO_M3PERS = 1 / 3600
M3PERS_TO_M3PERHR = 3600
GPM_TO_M3PERS = 0.0000630902 # US GPM to m^3/s
M3PERS_TO_GPM = 1 / GPM_TO_M3PERS

# --- Pressure Conversions ---
PSI_TO_PA = 6894.76
PA_TO_PSI = 1 / PSI_TO_PA
BAR_TO_PA = 100000
PA_TO_BAR = 1 / BAR_TO_PA

# --- Temperature Conversions ---
C_TO_F_OFFSET = 32
C_TO_F_FACTOR = 9/5
F_TO_C_FACTOR = 5/9

def c_to_f(celsius):
    return (celsius * C_TO_F_FACTOR) + C_TO_F_OFFSET

def f_to_c(fahrenheit):
    return (fahrenheit - C_TO_F_OFFSET) * F_TO_C_FACTOR

# --- Density Conversions ---
LBPFT3_TO_KGM3 = 16.0185 # lbm/ft^3 to kg/m^3
KGM3_TO_LBPFT3 = 1 / LBPFT3_TO_KGM3

# --- Roughness Conversions ---
MM_TO_FT = MM_TO_M * M_TO_FT
FT_TO_MM = FT_TO_M * M_TO_MM

# --- Acceleration (Gravity) ---
G_METRIC = 9.81  # m/s^2
G_IMPERIAL = 32.174 # ft/s^2

# --- Unit Converters Class ---
class UnitConverter:
    def __init__(self, unit_system='Metric'):
        self.set_unit_system(unit_system)

    def set_unit_system(self, unit_system):
        self.unit_system = unit_system
        if unit_system == 'Metric':
            self.length_in = M_TO_MM # Display mm for inputs like pipe diameter
            self.length_out = M_TO_MM # Display mm for dimensions
            self.flow_in = M3PERS_TO_M3PERHR # Display m3/hr for flow
            self.flow_out = M3PERS_TO_M3PERHR # Display m3/hr for flow
            self.pressure_in = PA_TO_BAR # Display Bar for pressure
            self.pressure_out = PA_TO_BAR # Display Bar for pressure
            self.temp_out = lambda c: c # Display Celsius
            self.temp_in = lambda f: f # Expect Celsius
            self.roughness_in = M_TO_MM # Display mm for roughness
            self.roughness_out = M_TO_MM # Display mm for roughness
            self.static_head_out = lambda m: m # Display m for head
            self.head_out = lambda m: m # Display m for head
            self.g = G_METRIC
            self.pressure_unit = "Pa"
            self.length_unit = "m"
            self.flow_unit = "m³/h"
            self.temp_unit = "°C"
            self.head_unit = "m"
        elif unit_system == 'Imperial':
            self.length_in = M_TO_IN # Display inches for inputs like pipe diameter
            self.length_out = M_TO_FT # Display feet for dimensions
            self.flow_in = M3PERS_TO_GPM # Display GPM for flow
            self.flow_out = M3PERS_TO_GPM # Display GPM for flow
            self.pressure_in = PA_TO_PSI # Display psi for pressure
            self.pressure_out = PA_TO_PSI # Display psi for pressure
            self.temp_out = c_to_f # Display Fahrenheit
            self.temp_in = f_to_c # Expect Fahrenheit
            self.roughness_in = M_TO_IN # Display inches for roughness
            self.roughness_out = M_TO_FT # Display feet for roughness
            self.static_head_out = M_TO_FT # Display ft for head
            self.head_out = M_TO_FT # Display ft for head
            self.g = G_IMPERIAL
            self.pressure_unit = "psi"
            self.length_unit = "ft"
            self.flow_unit = "GPM"
            self.temp_unit = "°F"
            self.head_unit = "ft"
        else:
            raise ValueError("Invalid unit system. Choose 'Metric' or 'Imperial'.")

    # --- Input Converters (from GUI display unit to internal SI unit) ---
    def convert_length_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value * MM_TO_M
        return value * IN_TO_M # Assuming inch input

    def convert_flow_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value * M3PERHR_TO_M3PERS
        return value * GPM_TO_M3PERS

    def convert_pressure_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value * BAR_TO_PA # Assuming Bar input for Patm
        return value * PSI_TO_PA # Assuming psi input

    def convert_temp_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value
        return f_to_c(value)

    def convert_roughness_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value * MM_TO_M
        return value * IN_TO_M # Assuming inch input

    def convert_static_head_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value
        return value * FT_TO_M
        
    def convert_hub_dia_in_to_si(self, value):
        if self.unit_system == 'Metric':
            return value * MM_TO_M
        return value * IN_TO_M

    # --- Output Converters (from internal SI unit to GUI display unit) ---
    def convert_length_si_to_out(self, value_m):
        if self.unit_system == 'Metric':
            return value_m * M_TO_MM
        return value_m * M_TO_FT # Display in feet

    def convert_diameter_si_to_out(self, value_m):
        if self.unit_system == 'Metric':
            return value_m * M_TO_MM
        return value_m * M_TO_IN # Display in inches

    def convert_flow_si_to_out(self, value_m3s):
        if self.unit_system == 'Metric':
            return value_m3s * M3PERS_TO_M3PERHR
        return value_m3s * M3PERS_TO_GPM

    def convert_head_si_to_out(self, value_m):
        if self.unit_system == 'Metric':
            return value_m
        return value_m * M_TO_FT

    def convert_pressure_si_to_out(self, value_pa):
        if self.unit_system == 'Metric':
            return value_pa * PA_TO_BAR
        return value_pa * PA_TO_PSI

    def convert_temp_si_to_out(self, value_c):
        if self.unit_system == 'Metric':
            return value_c
        return c_to_f(value_c)

    def get_length_unit(self):
        return "mm" if self.unit_system == 'Metric' else "in"
        
    def get_diameter_unit(self):
        return "mm" if self.unit_system == 'Metric' else "in"

    def get_flow_unit(self):
        return "m³/h" if self.unit_system == 'Metric' else "GPM"

    def get_head_unit(self):
        return "m" if self.unit_system == 'Metric' else "ft"

    def get_pressure_unit(self):
        return "Pa" if self.unit_system == 'Metric' else "psi" # Raw Pa for consistency
    
    def get_temperature_unit(self):
        return "°C" if self.unit_system == 'Metric' else "°F"

    def get_roughness_unit(self):
        return "mm" if self.unit_system == 'Metric' else "in"

# Global converter instance
unit_converter = UnitConverter()
