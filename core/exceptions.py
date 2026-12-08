class CinePulseException(Exception):
    """Base exception for all CinePulse domain errors."""


class CorruptedPayloadException(CinePulseException):
    """Raised when an incoming social media payload fails validation."""

    def __init__(self, message: str = "Malformed or incomplete social post payload"):
        self.message = message
        super().__init__(self.message)


class BufferOverflowException(CinePulseException):
    """Raised when the bounded Producer-Consumer queue reaches capacity."""

    def __init__(self, max_size: int):
        self.max_size = max_size
        self.message = f"Ingestion queue overflow: buffer capacity ({max_size}) exceeded"
        super().__init__(self.message)