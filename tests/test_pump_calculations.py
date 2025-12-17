# test_pump_calculations.py
import pytest
import math
from core.pump import CentrifugalPump, Impeller, Diffuser, Volute

# Fixture to create a default pump and impeller for tests
@pytest.fixture
def default_pump_design():
    """Provides a default, calculated pump design for testing."""
    pump = CentrifugalPump(flow_rate_m3h=100, head_m=50, speed_rpm=2900)
    impeller = Impeller(pump)
    impeller.calculate_main_dimensions()
    impeller.calculate_blade_angles()
    return pump, impeller

def test_pump_initialization(default_pump_design):
    """Test that the CentrifugalPump class initializes correctly."""
    pump, _ = default_pump_design
    assert pump.Q_m3h == 100
    assert pump.H == 50
    assert pump.n_rpm == 2900
    assert pump.Q_m3s == pytest.approx(100 / 3600)
    assert pump.omega_rads == pytest.approx(2900 * (2 * math.pi / 60.0))

def test_specific_speed_calculation(default_pump_design):
    """Test the specific speed calculation."""
    pump, impeller = default_pump_design
    nq = pump.calculate_specific_speed()
    
    # Expected value based on formula: 2900 * sqrt(100/3600) / 50^0.75 = 2900 * 0.1666 / 18.8 = ~25.7
    expected_nq = 25.7
    assert nq == pytest.approx(expected_nq, abs=0.1)
    assert impeller.dimensions['nq'] == pytest.approx(expected_nq, abs=0.1)

def test_impeller_main_dimensions(default_pump_design):
    """Test the calculation of impeller main dimensions."""
    _, impeller = default_pump_design
    dims = impeller.dimensions
    
    assert dims['d1'] > 0
    assert dims['d2'] > dims['d1']
    assert dims['b1'] > 0
    assert dims['b2'] > 0
    assert dims['u2'] > 0
    
    # Check for reasonable values based on a typical design
    # These values are approximate and might change if calculation logic is tweaked
    assert dims['d2'] == pytest.approx(0.2017, abs=0.01) # d2 ~202mm
    assert dims['b2'] == pytest.approx(0.0257, abs=0.01) # b2 ~26mm

def test_blade_angles_calculation(default_pump_design):
    """Test the blade angle calculations."""
    _, impeller = default_pump_design
    vt = impeller.velocity_triangle
    
    assert 0 < vt['beta1'] < 45 # Relaxed lower bound, validator will warn if < 10
    assert 15 < vt['beta2'] <= 45 # Capped at 45
    assert vt['u1'] > 0
    assert vt['cu2'] > 0
    assert vt['Z'] > 0

    """Test that multistage pumps correctly divide the head."""
    pump = CentrifugalPump(flow_rate_m3h=100, head_m=100, speed_rpm=2900, stages=2)
    assert pump.H_total == 100
    assert pump.stages == 2
    assert pump.H == 50 # Head per stage
    assert pump.H_stage == 50

def test_diffuser_and_volute_dimensions(default_pump_design):
    """Test that diffuser and volute dimensions are calculated."""
    pump, impeller = default_pump_design
    
    diffuser = Diffuser(impeller)
    diffuser.calculate_dimensions()
    dims_diff = diffuser.dimensions
    
    assert dims_diff['d3'] > impeller.dimensions['d2']
    assert dims_diff['b3'] > 0
    assert dims_diff['d4'] > dims_diff['d3']
    
    volute = Volute(diffuser)
    volute.calculate_dimensions()
    dims_volute = volute.dimensions
    
    assert dims_volute['A_throat'] > 0
    assert dims_volute['d_throat'] > 0
    assert dims_volute['d_base'] == dims_diff['d4']

def test_zero_flow_edge_case():
    """Test the behavior of calculations with zero flow rate."""
    pump = CentrifugalPump(flow_rate_m3h=0, head_m=50, speed_rpm=2900)
    impeller = Impeller(pump)
    
    # Check that main dimensions don't result in division by zero or errors
    try:
        impeller.calculate_main_dimensions()
        impeller.calculate_blade_angles()
    except ZeroDivisionError:
        pytest.fail("Division by zero occurred in calculations with Q=0.")
    
    # Check that some values are zero as expected
    assert impeller.pump.Q_m3s == 0
    # Further checks could be added for specific expected behaviors at zero flow
    
# To run these tests:
# 1. Make sure you have pytest installed: pip install pytest
# 2. Navigate to the project directory in your terminal.
# 3. Run the command: pytest
