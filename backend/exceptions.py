class OpsInsightsError(Exception):
    """Base exception for the application."""
    pass


class SessionNotFoundError(OpsInsightsError):
    """Raised when a session ID does not exist in the store."""
    pass


class DataValidationError(OpsInsightsError):
    """Raised when uploaded CSV data fails validation."""
    pass


class AnalysisError(OpsInsightsError):
    """Raised when an agent fails to complete analysis."""
    pass


class LLMError(OpsInsightsError):
    """Raised when OpenAI API call fails."""
    pass
