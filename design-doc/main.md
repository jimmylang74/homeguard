# main.py Design Document

## Overview
HomeGuard CLI entry point for the smart home monitoring system.

## Purpose
Provides command-line interface to run the HomeGuard monitoring system.

## Functions

### parse_args()
Parse command line arguments.

**Arguments:**
- `-c, --config` - Path to configuration file (default: env HOMEGUARD_CONFIG or /workspace/homeguard/config.yaml)
- `-l, --log-level` - Log level: DEBUG, INFO, WARNING, ERROR (default: INFO)
- `--create-config` - Create sample configuration file

**Returns:** argparse.Namespace

### main()
Main entry point.

**Flow:**
1. Parse command line arguments
2. If --create-config: create sample config and exit
3. Load configuration using ConfigManager
4. Setup logger
5. Validate cameras are configured
6. Create and start HomeGuardMonitor
7. Run main loop until interrupted
8. Cleanup on exit

**Returns:** Exit code (0 = success, 1 = error)

## Usage

```bash
# Run with default config
python main.py

# Specify custom config
python main.py -c /path/to/config.yaml

# Set log level
python main.py -l DEBUG

# Create sample config
python main.py --create-config /path/to/config.yaml
```

## Call Flow

```
main.py
    │
    ▼
parse_args()
    │
    ▼
ConfigManager(config_path).get_config()
    │
    ▼
setup_logger()
    │
    ▼
HomeGuardMonitor(config)
    │
    ├──► monitor.start()
    │
    └──► Main loop (while is_running)
              │
              └──► monitor.stop()
```

## Dependencies

- `packages.config.config_manager.ConfigManager`
- `packages.core.monitor.HomeGuardMonitor`
- `packages.utils.logger.setup_logger`
