import pytest
from app.services.executor import CodeExecutor

def test_execute_python_success():
    executor = CodeExecutor()
    code = "print('hello world')"
    result = executor.execute_python(code)
    assert result["stdout"].strip() == "hello world"
    assert result["exit_code"] == 0

def test_execute_python_error():
    executor = CodeExecutor()
    code = "raise Exception('test error')"
    result = executor.execute_python(code)
    assert "test error" in result["stderr"]
    assert result["exit_code"] != 0

def test_execute_python_timeout():
    executor = CodeExecutor()
    code = "import time; time.sleep(2)"
    # Mocking timeout for speed
    import subprocess
    original_run = subprocess.run
    def mocked_run(*args, **kwargs):
        kwargs['timeout'] = 0.1
        return original_run(*args, **kwargs)
    
    import app.services.executor
    app.services.executor.subprocess.run = mocked_run
    
    result = executor.execute_python(code)
    assert result["stderr"] == "Execution timed out"
    
    # Restore
    app.services.executor.subprocess.run = original_run
