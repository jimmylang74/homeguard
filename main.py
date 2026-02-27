#!/usr/bin/env python3
"""
HomeGuard - Smart Home Monitoring System
Main entry point.
"""

import argparse
import os
import sys

from loguru import logger

from packages.config.config_manager import ConfigManager
from packages.core.monitor import HomeGuardMonitor
from packages.utils.logger import setup_logger


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="HomeGuard - Smart Home Monitoring System"
    )
    parser.add_argument(
        "-c", "--config",
        default=os.environ.get("HOMEGUARD_CONFIG", "/workspace/homeguard/config.yaml"),
        help="Path to configuration file"
    )
    parser.add_argument(
        "-l", "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level"
    )
    parser.add_argument(
        "--create-config",
        action="store_true",
        help="Create sample configuration file"
    )
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    
    if args.create_config:
        ConfigManager.create_sample_config(args.config)
        print(f"Sample config created at: {args.config}")
        return 0
    
    config_manager = ConfigManager(args.config)
    
    try:
        config = config_manager.get_config()
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return 1
    
    setup_logger(
        log_level=config.system.log_level,
        log_file=config.system.log_file
    )
    
    logger.info("=" * 50)
    logger.info("HomeGuard - Smart Home Monitoring System")
    logger.info("=" * 50)
    
    if not config.cameras:
        logger.warning("No cameras configured")
        return 1
    
    monitor = HomeGuardMonitor(config)
    
    try:
        if not monitor.start():
            logger.error("Failed to start monitoring system")
            return 1
        
        logger.info("System running. Press Ctrl+C to stop.")
        
        while monitor.is_running:
            import time
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1
    finally:
        monitor.stop()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
