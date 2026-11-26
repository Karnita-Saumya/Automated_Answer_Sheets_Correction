"""Task error taxonomy.

Raise `RetryableJobError` for transient failures (timeouts, rate limits, 5xx) — the task is
retried with exponential backoff. Anything else fails the job immediately and visibly.
"""


class RetryableJobError(Exception):
    pass


class PermanentJobError(Exception):
    pass
