
import subprocess
import sys
import os
import signal
import psutil
import logging

logger = logging.getLogger("ServiceManager")

class ServiceManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ServiceManager, cls).__new__(cls)
            cls._instance.ingestion_process = None
            cls._instance.signal_process = None
        return cls._instance

    # =========================================================================
    # INGESTION SERVICE
    # =========================================================================

    def is_ingestion_running(self):
        """Check if ingestion process is running."""
        if self.ingestion_process is None:
            return False
        
        # Check if process is still alive
        if self.ingestion_process.poll() is not None:
            self.ingestion_process = None
            return False
            
        return True

    def start_ingestion(self):
        """Start the ingestion service as a subprocess."""
        if self.is_ingestion_running():
            logger.info("Ingestion service is already running.")
            return True, "Ingestion service is already running."

        try:
            # Path to ingestion script
            script_path = os.path.join("app", "services", "ingestion.py")
            
            # Run using the same python interpreter
            # Use -u for unbuffered output to capture logs in real-time
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            
            self.ingestion_process = subprocess.Popen(
                [sys.executable, "-u", script_path],
                cwd=os.getcwd(),
                stdout=sys.stdout,
                stderr=sys.stderr,
                env=env,
                text=True
            )
            
            logger.info(f"Started Ingestion Service (PID: {self.ingestion_process.pid})")
            return True, "Ingestion service started successfully."
            
        except Exception as e:
            logger.error(f"Failed to start ingestion: {e}")
            return False, f"Failed to start: {str(e)}"

    def stop_ingestion(self):
        """Stop the ingestion service."""
        if not self.is_ingestion_running():
            return True, "Ingestion service is not running."

        try:
            # Kill the process tree
            parent = psutil.Process(self.ingestion_process.pid)
            for child in parent.children(recursive=True):
                child.kill()
            parent.kill()
            
            self.ingestion_process = None
            logger.info("Stopped Ingestion Service")
            return True, "Ingestion service stopped."
            
        except Exception as e:
            logger.error(f"Failed to stop ingestion: {e}")
            return False, f"Failed to stop: {str(e)}"

    # =========================================================================
    # SIGNAL GENERATOR SERVICE
    # =========================================================================

    def is_signal_generator_running(self):
        """Check if signal generator is running."""
        if self.signal_process is None:
            return False
        if self.signal_process.poll() is not None:
            self.signal_process = None
            return False
        return True

    def start_signal_generator(self):
        """Start the signal generator service."""
        if self.is_signal_generator_running():
            logger.info("Signal Generator is already running.")
            return

        try:
            script_path = os.path.join("app", "workers", "signal_generator.py")
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            
            self.signal_process = subprocess.Popen(
                [sys.executable, "-u", script_path],
                cwd=os.getcwd(),
                stdout=sys.stdout,
                stderr=sys.stderr,
                env=env,
                text=True
            )
            logger.info(f"Started Signal Generator (PID: {self.signal_process.pid})")
        except Exception as e:
            logger.error(f"Failed to start signal generator: {e}")

    def stop_signal_generator(self):
        """Stop the signal generator service."""
        if self.signal_process:
            try:
                parent = psutil.Process(self.signal_process.pid)
                for child in parent.children(recursive=True):
                    child.terminate()
                parent.terminate()
                self.signal_process = None
                logger.info("Stopped Signal Generator")
            except psutil.NoSuchProcess:
                self.signal_process = None
            except Exception as e:
                logger.error(f"Error stopping signal generator: {e}")

    def stop_all(self):
        """Stop all services."""
        self.stop_ingestion()
        self.stop_signal_generator()

# Global Instance
service_manager = ServiceManager()
