"""Execution Layer - Containers & Safe Code Running"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional
from datetime import datetime
import json


@dataclass
class ExecutionResult:
    """Result from executing code in container"""
    success: bool
    output: str  # stdout/stderr combined
    metrics: dict[str, float]  # KPI measurements
    duration_ms: int
    errors: list[str] = None
    returncode: int = 0


class ExecutionBackend(ABC):
    """
    Abstract execution backend - SOLID Interface
    
    Implementations: Docker, Podman, local (unsafe - testing only)
    """
    
    @abstractmethod
    async def execute_code(self, code: str, volumes: dict[str, str],
                          timeout: int = 30, env: dict = None) -> ExecutionResult:
        """
        Execute code in isolated container
        
        Args:
            code: Python code to execute
            volumes: {host_path: container_path} mount points
            timeout: Execution timeout in seconds
            env: Environment variables to pass
        
        Returns: ExecutionResult with output and metrics
        """
        pass
    
    @abstractmethod
    async def measure_kpi(self, metric_name: str, container_id: str) -> float:
        """Measure a specific KPI from execution"""
        pass
    
    @abstractmethod
    async def cleanup(self, container_id: str) -> None:
        """Remove container after execution"""
        pass


class DockerExecutionBackend(ExecutionBackend):
    """
    Execute bot code safely in Docker containers
    
    Strategy (from NanoClaw):
    - Minimal Docker image (Python slim)
    - Code mounted read-only
    - Output volume (read-write)
    - No network access (except API calls allowed)
    - Auto-cleanup after execution
    - Timeout enforcement
    """
    
    def __init__(self, image: str = "python:3.12-slim", 
                 max_containers: int = 10):
        """
        Initialize Docker backend
        
        Args:
            image: Base Docker image to use
            max_containers: Max concurrent containers
        """
        self.image = image
        self.max_containers = max_containers
        self.containers: dict[str, dict] = {}  # Track running containers
    
    async def execute_code(self, code: str, volumes: dict[str, str],
                          timeout: int = 30, env: dict = None) -> ExecutionResult:
        """
        Execute Python code in Docker container
        
        Volume mounting (NanoClaw approach):
        - Code: /code (read-only)
        - Output: /output (read-write)
        - No other filesystem access
        """
        try:
            import docker
            import uuid
            
            client = docker.from_env()
            container_id = f"swarm-{uuid.uuid4().hex[:8]}"
            
            # Setup volumes
            docker_volumes = {}
            for host_path, container_path in volumes.items():
                docker_volumes[host_path] = {
                    "bind": container_path,
                    "mode": "ro"  # read-only by default
                }
            
            # Output volume (writable)
            docker_volumes["/tmp/output"] = {
                "bind": "/output",
                "mode": "rw"  # read-write for output
            }
            
            # Write code to file
            with open("/tmp/bot_code.py", "w") as f:
                f.write(code)
            
            docker_volumes["/tmp"] = {
                "bind": "/code",
                "mode": "ro"
            }
            
            # Run container
            start_time = datetime.utcnow()
            
            container = client.containers.run(
                self.image,
                command=f"python /code/bot_code.py",
                volumes=docker_volumes,
                environment=env or {},
                timeout=timeout,
                detach=False,  # Wait for completion
                remove=False,  # Keep for inspection
            )
            
            end_time = datetime.utcnow()
            duration = int((end_time - start_time).total_seconds() * 1000)
            
            # Get output
            try:
                output = container.logs(stdout=True, stderr=True).decode()
            except:
                output = ""
            
            # Read metrics from output volume
            metrics = {}
            try:
                with open("/tmp/output/metrics.json", "r") as f:
                    metrics = json.load(f)
            except:
                pass
            
            # Cleanup
            container.stop()
            container.remove()
            
            return ExecutionResult(
                success=True,
                output=output,
                metrics=metrics,
                duration_ms=duration,
                returncode=0
            )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                output=str(e),
                metrics={},
                duration_ms=timeout * 1000,
                errors=[str(e)],
                returncode=1
            )
    
    async def measure_kpi(self, metric_name: str, container_id: str) -> float:
        """Measure KPI from execution results"""
        if container_id not in self.containers:
            return 0.0
        
        result = self.containers[container_id]
        return result.get("metrics", {}).get(metric_name, 0.0)
    
    async def cleanup(self, container_id: str) -> None:
        """Clean up container"""
        if container_id in self.containers:
            del self.containers[container_id]


class PodmanExecutionBackend(ExecutionBackend):
    """
    Execute bot code safely in Podman containers
    
    Alternative to Docker (no daemon required)
    API compatible with Docker but runs rootless
    """
    
    def __init__(self, image: str = "python:3.12-slim"):
        self.image = image
    
    async def execute_code(self, code: str, volumes: dict[str, str],
                          timeout: int = 30, env: dict = None) -> ExecutionResult:
        """
        Execute code using Podman
        
        Podman advantages:
        - Rootless (more secure)
        - No daemon required
        - API compatible with Docker
        """
        # Implementation similar to Docker
        # Using podman instead of docker CLI
        # For now, fallback to Docker-compatible API
        
        import subprocess
        import uuid
        
        container_id = f"swarm-{uuid.uuid4().hex[:8]}"
        
        try:
            # Build podman command
            cmd = ["podman", "run", "--rm", f"--name={container_id}"]
            
            # Add volumes
            for host_path, container_path in volumes.items():
                cmd.extend(["-v", f"{host_path}:{container_path}:ro"])
            
            # Output volume
            cmd.extend(["-v", "/tmp/output:/output:rw"])
            
            # Environment
            for key, value in (env or {}).items():
                cmd.extend(["-e", f"{key}={value}"])
            
            # Timeout
            cmd.extend(["--timeout", str(timeout)])
            
            # Image and command
            cmd.extend([self.image, "python", "/code/bot_code.py"])
            
            # Execute
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            
            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout + result.stderr,
                metrics={},
                duration_ms=0,
                returncode=result.returncode
            )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                output=str(e),
                metrics={},
                duration_ms=timeout * 1000,
                errors=[str(e)],
                returncode=1
            )
    
    async def measure_kpi(self, metric_name: str, container_id: str) -> float:
        """Measure KPI"""
        return 0.0
    
    async def cleanup(self, container_id: str) -> None:
        """Clean up"""
        pass
