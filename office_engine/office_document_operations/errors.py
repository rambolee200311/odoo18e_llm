"""Stable, structured errors for the independent document operation package."""

from __future__ import annotations


class DocumentOperationError(Exception):
    """封装 `DocumentOperationError` 对应的功能、状态或数据结构。"""
    def __init__(self, code: str, stage: str, message: str, operation_id: str | None = None):
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.message = message
        self.operation_id = operation_id

    def as_dict(self) -> dict[str, str | None]:
        """处理 `as_dict` 所标识的输入、状态或结果。返回：返回类型按注解 `dict[str, str | None]` 声明。"""
        return {
            "error_code": self.code,
            "stage": self.stage,
            "message": self.message,
            "operation_id": self.operation_id,
        }
