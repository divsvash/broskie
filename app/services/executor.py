import subprocess
import tempfile
import os
import shutil

class CodeExecutor:
    def execute_python(self, code: str):
        # Create a temporary directory for execution
        temp_dir = tempfile.mkdtemp(prefix="agent_exec_")
        file_path = os.path.join(temp_dir, "main.py")
        
        try:
            # Write code to a file
            with open(file_path, "w") as f:
                f.write(code)
            
            # Execute the code with restricted environment and resource limits
            # P0-2: Strip environment variables to prevent secret leakage
            result = subprocess.run(
                ["python3", file_path],
                capture_output=True,
                text=True,
                timeout=30,  # Safety timeout
                env={},      # Strip all environment variables
                cwd=temp_dir # Ensure execution happens within the temp directory
            )
            
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "stdout": "",
                "stderr": "Execution timed out",
                "exit_code": -1
            }
        except Exception as e:
            return {
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1
            }
        finally:
            # Cleanup
            shutil.rmtree(temp_dir)
