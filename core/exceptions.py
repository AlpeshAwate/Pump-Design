class ImpellerDesignError(Exception):
    """Base exception for all application errors."""
    pass

class ValidationError(ImpellerDesignError):
    """Raised when input parameters fail validation."""
    pass

class CalculationError(ImpellerDesignError):
    """Raised when a calculation fails (e.g., non-convergence)."""
    pass

class FileRestrictionError(ImpellerDesignError):
    """Raised when attempting to access restricted files."""
    pass

class OptimizationError(ImpellerDesignError):
    """Raised when optimization fails."""
    pass