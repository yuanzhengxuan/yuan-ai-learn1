"""统一业务异常：错误码 + 提示 + 可重试标记 + HTTP 状态。"""


class AppError(Exception):
    def __init__(self, code: str, message: str, *, retryable: bool = False, http_status: int = 400):
        self.code = code
        self.message = message
        self.retryable = retryable
        self.http_status = http_status
        super().__init__(message)


# 规范错误码（方案 §4.7 错误处理与重试矩阵）
INVALID_INPUT = "INVALID_INPUT"
UNAUTHORIZED = "UNAUTHORIZED"
LOGIN_FAILED = "LOGIN_FAILED"
FORBIDDEN = "FORBIDDEN"
NOT_FOUND = "NOT_FOUND"
INCOMPLETE = "INCOMPLETE"
RATE_LIMITED = "RATE_LIMITED"
QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
INTERNAL = "INTERNAL"
LLM_BAD_OUTPUT = "LLM_BAD_OUTPUT"
GENERATION_EMPTY = "GENERATION_EMPTY"
LLM_TIMEOUT = "LLM_TIMEOUT"
