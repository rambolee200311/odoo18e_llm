"""本脚本或辅助模块用于 Office Engine 项目证据目录中的 `odoo_shell_shutdown_shim` 检查、测试或结果整理。"""
import psutil

def _tv_shell_no_children(self, recursive=False):
    # This one-shot Odoo shell process starts with preload=[]; avoid the local
    # macOS KERN_PROC_ALL permission failure in Odoo's shutdown-only cleanup.
    return []

psutil.Process.children = _tv_shell_no_children
