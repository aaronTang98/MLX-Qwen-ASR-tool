"""统一错误模型：错误码对用户稳定，内部细节不回传。"""


class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
