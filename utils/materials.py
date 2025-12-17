# materials.py

"""
A simple database of common materials used for centrifugal pump impellers.
Each material includes properties relevant for design and validation.

Properties:
- density (kg/m^3): Used for stress and weight calculations.
- yield_strength (MPa): The stress at which the material begins to deform plastically. Used for stress analysis with a safety factor.
- tensile_strength (MPa): The maximum stress the material can withstand before fracture.
- manufacturability (list): Common methods for processing the material. Used for design rule checks.
"""

MATERIALS = {
    "Cast Iron (ASTM A48)": {
        "density": 7200,
        "yield_strength": 180,
        "tensile_strength": 250,
        "manufacturability": ["Casting", "Machining"]
    },
    "Bronze (C83600)": {
        "density": 8800,
        "yield_strength": 140,
        "tensile_strength": 255,
        "manufacturability": ["Casting", "Machining"]
    },
    "Stainless Steel 316 (Annealed)": {
        "density": 8000,
        "yield_strength": 290,
        "tensile_strength": 580,
        "manufacturability": ["Casting", "Machining", "3D Printing"]
    },
    "Stainless Steel 304 (Annealed)": {
        "density": 8000,
        "yield_strength": 215,
        "tensile_strength": 505,
        "manufacturability": ["Casting", "Machining", "3D Printing"]
    },
    "Duplex Stainless Steel (CD4MCu)": {
        "density": 7850,
        "yield_strength": 485,
        "tensile_strength": 690,
        "manufacturability": ["Casting"]
    },
    "Titanium (Grade 5)": {
        "density": 4430,
        "yield_strength": 830,
        "tensile_strength": 900,
        "manufacturability": ["Machining", "3D Printing"]
    }
}
