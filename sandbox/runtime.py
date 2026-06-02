import docker
import logging
from typing import Dict, Any

logger = logging.getLogger("cos.sandbox")

class SecureSandbox:
    """
    Manages isolated execution of tools and commands using Docker containers.
    Prevents execution directly on the host operating system.
    """
    def __init__(self):
        try:
            self.client = docker.from_env()
            logger.info("SecureSandbox initialized connected to Docker daemon.")
        except Exception as e:
            logger.error(f"Failed to connect to Docker daemon: {e}")
            self.client = None

    def execute_command(self, image: str, command: str, timeout: int = 30, limits: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Executes a command in an ephemeral, resource-constrained container.
        """
        if not self.client:
            return {"error": "Docker daemon unavailable", "exit_code": -1}

        mem_limit = limits.get("memory", "128m") if limits else "128m"
        
        try:
            logger.info(f"Allocating sandbox [{image}] for command: {command}")
            # Run in detached mode to allow timeout management
            container = self.client.containers.run(
                image,
                command,
                detach=True,
                mem_limit=mem_limit,
                network_disabled=True, # Deny network by default
                remove=True
            )
            
            # Wait for completion with timeout handling
            result = container.wait(timeout=timeout)
            logs = container.logs().decode('utf-8')
            
            return {
                "exit_code": result.get("StatusCode", -1),
                "output": logs,
                "error": None
            }
            
        except docker.errors.ContainerError as e:
            return {"exit_code": e.exit_status, "output": "", "error": str(e)}
        except Exception as e:
            return {"exit_code": -1, "output": "", "error": str(e)}

sandbox_runtime = SecureSandbox()
