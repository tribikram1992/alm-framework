"""
exceptions.py
Typed exception hierarchy — every layer raises a specific type
so callers can handle precisely without string-matching.
"""


class ALMError(Exception):
    """Root — catch this to handle any framework error."""


class ALMConfigError(ALMError):
    """Missing or invalid configuration."""


class ALMAuthError(ALMError):
    """Authentication failure (bad creds, expired session, 401)."""
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.status_code = status_code


class ALMConnectionError(ALMError):
    """Server unreachable — network, DNS, or timeout."""


class ALMRequestError(ALMError):
    """HTTP error from the ALM server (4xx / 5xx)."""
    def __init__(self, message: str, status_code: int, endpoint: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.endpoint = endpoint


class ALMNotFoundError(ALMRequestError):
    """Requested entity or folder does not exist (404)."""
    def __init__(self, resource: str):
        super().__init__(f"Not found: {resource}", status_code=404)
        self.resource = resource


class ALMRateLimitError(ALMRequestError):
    """Server returned 429 Too Many Requests."""
    def __init__(self, retry_after: int = 60):
        super().__init__(f"Rate limited — retry after {retry_after}s", status_code=429)
        self.retry_after = retry_after


class ALMParseError(ALMError):
    """Response could not be parsed into expected shape."""


class ALMFolderError(ALMError):
    """Folder path not found or folder traversal failed."""


class ALMPaginationError(ALMError):
    """Pagination hit an unexpected state or response shape."""
