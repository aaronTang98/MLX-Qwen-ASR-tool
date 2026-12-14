import os
import shutil
import tempfile

# 必须在导入 webui.server 之前设置，保证测试日志不落到用户目录。
LOG_DIR = tempfile.mkdtemp(prefix="mlxasr-test-")
os.environ["MLXASR_LOG_DIR"] = LOG_DIR
os.environ.setdefault("MLXASR_HOST", "127.0.0.1")
os.environ.setdefault("MLXASR_PORT", "8000")


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(LOG_DIR, ignore_errors=True)
