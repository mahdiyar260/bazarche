
class AppException(Exception):
    def __init__(
            self,
            message: str,
            code: str,
            status_code: int = 400
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)

class NotFoundError(AppException):
    def __init__(
            self,
            message: str = "Resource not found",
            code: str = "NOT_FOUND",
    ):
        super().__init__(
            message=message,
            code=code,
            status_code=404
        )

class ConflictError(AppException):
    def __init__(
            self,
            message: str = "Resource already exists",
            code: str = "CONFLICT"
    ):
        super().__init__(
            message=message,
            code=code,
            status_code=409
        )

class PermissionDeniedError(AppException):
    def __init__(
            self,
            message: str = "Permission denied",
            code: str = "PERMISSION_DENIED"
    ):
        super().__init__(
            message=message,
            code=code,
            status_code=403
        )

class UnauthorizedError(AppException):
    def __init__(
            self,
            message: str = "Authentication required",
            code: str = "UNAUTHORIZED"
    ):
        super().__init__(
            message=message,
            code=code,
            status_code=401
        )
