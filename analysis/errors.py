class PipelineError(Exception):
    """Base class for expected, user-readable pipeline failures."""


class DataFileError(PipelineError):
    pass


class MissingColumnError(PipelineError):
    pass


class EmptySubsetError(PipelineError):
    pass


class InsufficientDataError(PipelineError):
    pass
