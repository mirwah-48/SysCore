#!/usr/bin/env python3
"""SysCORE - Desktop system management application for Linux."""

import argparse
import logging
import signal
import sys
import threading
import time
from typing import Optional

import httpx
import uvicorn
from PyQt6.QtWidgets import QApplication

from api import app as fastapi_app
from backend.config import Config
from ui.main_window import MainWindow

logger = logging.getLogger(__name__)

# Global reference for SIGINT handler
_qt_app: Optional[QApplication] = None


def _setup_logging(debug: bool = False) -> None:
    """Configure logging format and level."""
    log_level = "DEBUG" if debug else Config.LOG_LEVEL
    log_format = "%(levelname)s | %(asctime)s | %(name)s: %(message)s"
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    logger.info(f"Logging initialized at level: {log_level}")


def _wait_for_server(host: str, port: int, timeout: int = 10) -> bool:
    """Check if FastAPI server is responding.
    
    Args:
        host: Server host
        port: Server port
        timeout: Maximum wait time in seconds
        
    Returns:
        True if server responds, False if timeout
    """
    url = f"http://{host}:{port}/api/status"
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            response = httpx.get(url, timeout=1.0)
            if response.status_code == 200:
                logger.info(f"✓ FastAPI server responding at {url}")
                return True
        except (httpx.ConnectError, httpx.TimeoutException):
            time.sleep(0.1)
    
    logger.error(f"✗ FastAPI server did not respond within {timeout}s at {url}")
    return False


def _sigint_handler(signum, frame) -> None:
    """Handle SIGINT (Ctrl+C) gracefully."""
    logger.info("Received SIGINT, shutting down...")
    if _qt_app is not None:
        _qt_app.quit()
    sys.exit(0)


def main() -> None:
    """Main entry point for SysCORE application."""
    parser = argparse.ArgumentParser(
        description="SysCORE - Desktop system management for Linux"
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Run API server only (headless mode)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Set log level to DEBUG"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Override API port (default: from Config.API_PORT)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    _setup_logging(debug=args.debug)
    logger.info("SysCORE starting...")
    
    # Override port if specified
    api_port = args.port or Config.API_PORT
    api_host = Config.API_HOST
    
    logger.info(f"API server will start at {api_host}:{api_port}")
    
    # Setup SIGINT handler
    signal.signal(signal.SIGINT, _sigint_handler)
    
    # Start FastAPI server in background thread
    logger.info("Starting FastAPI server in background...")
    server_thread = threading.Thread(
        target=uvicorn.run,
        args=(fastapi_app,),
        kwargs={
            "host": api_host,
            "port": api_port,
            "log_level": "warning"  # Reduce uvicorn verbosity
        },
        daemon=True
    )
    server_thread.start()
    
    # Wait for server to be ready
    time.sleep(1)
    if not _wait_for_server(api_host, api_port):
        logger.error("Failed to start API server")
        sys.exit(1)
    
    # If --no-gui, keep server running in foreground
    if args.no_gui:
        logger.info("Running in headless mode. Press Ctrl+C to exit.")
        try:
            # Keep main thread alive
            threading.Event().wait()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            sys.exit(0)
    
    # Start PyQt6 application
    logger.info("Starting GUI application...")
    global _qt_app
    _qt_app = QApplication(sys.argv)
    
    window = MainWindow()
    window.show()
    
    logger.info("GUI window displayed, entering event loop.")
    sys.exit(_qt_app.exec())


if __name__ == "__main__":
    main()
