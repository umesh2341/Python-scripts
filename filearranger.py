
from pathlib import Path
import configparser 
import logging
import datetime
import argparse 
import shutil
import sys

# Configure logging
logging.basicConfig(
    filename='file_operations.log', 
    encoding='utf-8', 
    level=logging.DEBUG,
    format='%(levelname)s | %(asctime)s | %(message)s', 
    datefmt='%m/%d/%Y %I:%M:%S %p'
)
logger = logging.getLogger(__name__)

# Parse command line arguments
parser = argparse.ArgumentParser(description="FORMAT:- python 13project.py <filetype> <action> <backup?>")
parser.add_argument('filetype', help='enter the filetype you want to perform your action on')
parser.add_argument('action', help='enter the action you want to perform (copy/move)')
parser.add_argument('backup', nargs='?', default=None, help='pass "backup" to also zip files to a backup folder')  # FIX 1: nargs='?' instead of required=False

try:
    args = parser.parse_args()
    logger.info(f"Arguments parsed successfully: filetype={args.filetype}, action={args.action}, backup={args.backup}")
except SystemExit as e:
    logger.error(f"Argument parsing failed: {e}")
    sys.exit(1)

cur_dirc = Path.cwd()
logger.info(f"Current directory: {cur_dirc}")

CONFIG_FILE = Path("rules.ini")

# Create config file if it doesn't exist
if not CONFIG_FILE.exists():
    try:
        config = configparser.ConfigParser()
        config["DEFAULT"] = {
            "jpg": "Pictures",
            "pdf": "Documents",
            "png": "Stickers",
            "exe": "Apps",
            "backup": "Backup"
        }  
        with open(CONFIG_FILE, "w") as f:
            config.write(f)
        logger.info(f"Configuration file created at: {CONFIG_FILE}")
    except IOError as e:
        logger.error(f"Failed to create configuration file: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error while creating configuration file: {e}")
        sys.exit(1)
else:
    logger.info(f"Configuration file already exists: {CONFIG_FILE}")

# Retrieve list of files
try:
    files = list(cur_dirc.glob(f'*.{args.filetype}'))
    if not files:
        logger.warning(f"No files found with extension: {args.filetype}")
        print(f"Warning: No files found with extension: {args.filetype}")
    else:
        logger.info(f"Found {len(files)} file(s) with extension: {args.filetype}")
except Exception as e:
    logger.error(f"Error while retrieving files: {e}")
    sys.exit(1)

# FIX 2: Load config once, outside the loop
config = configparser.ConfigParser()
try:
    config.read(str(CONFIG_FILE))
    logger.info(f"Configuration loaded successfully from: {CONFIG_FILE}")
except configparser.Error as e:
    logger.error(f"Configuration parsing error: {e}")
    sys.exit(1)

# Resolve destination path once, outside the loop
destination_key = args.filetype
if destination_key not in config["DEFAULT"]:
    logger.warning(f"Filetype '{args.filetype}' not found in config. Using default path.")
    destination_path = Path.home() / args.filetype
else:
    dest_folder = config["DEFAULT"][destination_key]
    destination_path = Path.home() / dest_folder

try:
    destination_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Destination directory ensured: {destination_path}")
except OSError as e:
    logger.error(f"Failed to create destination directory {destination_path}: {e}")
    sys.exit(1)

# Process each file
backupfold = cur_dirc / "backup_zip"

for file in files:  # FIX 4: `file` is already absolute, no need for cur_dirc / file.name
    try:
        # Handle backup copy
        if args.backup == "backup":
            try:
                if not backupfold.exists():
                    backupfold.mkdir()
                    logger.info(f"Backup folder created: {backupfold}")
                shutil.copy(str(file), str(backupfold / file.name))
                logger.info(f"File backed up: {file.name} -> {backupfold}")
            except OSError as e:
                logger.error(f"Failed to create or copy to backup folder: {e}")
                continue
            except Exception as e:
                logger.error(f"Unexpected error during backup operation: {e}")
                continue

        # Copy or move file
        if args.action == "copy":
            shutil.copy(str(file), str(destination_path / file.name))
            logger.info(f"File copied: {file.name} -> {destination_path}")
            print(f"✓ Copied: {file.name}")
        elif args.action == "move":
            shutil.move(str(file), str(destination_path / file.name))
            logger.info(f"File moved: {file.name} -> {destination_path}")
            print(f"✓ Moved: {file.name}")
        else:
            logger.warning(f"Invalid action: {args.action}. Expected 'copy' or 'move'")
            print(f"Warning: Invalid action '{args.action}'. Expected 'copy' or 'move'")

    except shutil.Error as e:
        logger.error(f"Shutil error while processing {file.name}: {e}")
        print(f"✗ Error processing {file.name}: {e}")
    except OSError as e:
        logger.error(f"OS error while processing {file.name}: {e}")
        print(f"✗ Error processing {file.name}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error while processing file {file.name}: {e}")
        print(f"✗ Unexpected error processing {file.name}: {e}")

# Create backup archive if requested
if args.backup == "backup":
    try:
        if backupfold.exists() and list(backupfold.iterdir()):
            logger.info("Creating backup archive...")
            archive_name = f"{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{args.filetype}_backup"
            archive_path = str(cur_dirc / archive_name)
            
            shutil.make_archive(archive_path, "zip", backupfold)
            logger.info(f"Backup archive created: {archive_path}.zip")
            print(f"✓ Backup archive created: {archive_path}.zip")

            backup_dest = Path.home() / config["DEFAULT"]["backup"]
            backup_dest.mkdir(parents=True, exist_ok=True)
            final_backup_path = backup_dest / f"{archive_name}.zip"
            shutil.move(f"{archive_path}.zip", str(final_backup_path))
            logger.info(f"Backup archive moved to: {final_backup_path}")
            print(f"✓ Backup moved to: {final_backup_path}")

            # FIX 3: Clean up temp backup_zip folder after archiving
            shutil.rmtree(backupfold)
            logger.info(f"Temporary backup folder removed: {backupfold}")
        else:
            logger.warning("Backup folder is empty or missing. Skipping archive creation.")
    except (OSError, shutil.Error) as e:
        logger.error(f"Failed during backup archive operation: {e}")
        print(f"✗ Failed during backup archive: {e}")
    except Exception as e:
        logger.error(f"Unexpected error during backup archive operation: {e}")
        print(f"✗ Unexpected error during backup: {e}")

logger.info("File operations completed successfully")