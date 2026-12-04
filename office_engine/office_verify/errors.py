"""Stable, sanitized errors for the readback verifier."""

from __future__ import annotations


class OfficeVerifyError(Exception):
    """封装 `OfficeVerifyError` 对应的功能、状态或数据结构。"""
    def __init__(self, code: str, stage: str, message: str) -> None:
        self.code = code
        self.stage = stage
        self.message = message
        super().__init__(f"{code}:{stage}: {message}")

    def as_dict(self) -> dict[str, str]:
        """处理 `as_dict` 所标识的输入、状态或结果。返回：返回类型按注解 `dict[str, str]` 声明。"""
        return {"error_code": self.code, "failed_stage": self.stage, "message": self.message}
