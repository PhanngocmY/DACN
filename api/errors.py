class EngineUnavailableError(RuntimeError):
    """Raised when a policy engine fails, times out, or returns 5xx."""

    def __init__(self, engine: str, detail: str) -> None:
        self.engine = engine
        self.detail = detail
        super().__init__(f"{engine}: {detail}")
