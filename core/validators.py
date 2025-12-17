from .exceptions import ValidationError

def validate_positive_float(value, name):
    """Validate that a value is a positive float."""
    try:
        val = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{name} must be a number.")
    
    if val <= 0:
        raise ValidationError(f"{name} must be greater than 0.")
    return val

def validate_range(value, min_val, max_val, name):
    """Validate that a value is within a specified range."""
    try:
        val = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{name} must be a number.")
        
    if not (min_val <= val <= max_val):
        raise ValidationError(f"{name} must be between {min_val} and {max_val}.")
    return val

def validate_blade_count(value):
    """Validate blade count (integer, reasonable range)."""
    try:
        val = int(value)
    except (ValueError, TypeError):
        raise ValidationError("Number of blades must be an integer.")
        
    if not (3 <= val <= 20):
        raise ValidationError("Number of blades must be between 3 and 20.")
    return val