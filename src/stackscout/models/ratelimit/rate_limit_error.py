class RateLimitError(Exception):
    def __init__(self, provider: str, retry_after_seconds: float | None, message: str):
        super().__init__(message)
        self.provider = provider
        self.retry_after_seconds = retry_after_seconds
        self.message = message
