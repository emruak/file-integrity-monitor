from pathlib import Path
import sys
import hashlib
import json
import argparse
import os
import stat

def scan_directory(directory):
    path = Path(directory)

    if not path.exists():
        raise FileNotFoundError(
            f"The directory {directory} does not exist."
        )

    if not path.is_dir():
        raise NotADirectoryError(
            f"The path {directory} is not a directory."
        )

    def scan_error(error):
        raise error

    discovered_files = []

    for root, directories, files in os.walk(
        path,
        onerror=scan_error,
        followlinks=False
    ):
        root_path = Path(root)

        # Exclude symbolic links to directories.
        directories[:] = [
            name for name in directories
            if not stat.S_ISLNK(
                (root_path / name).lstat().st_mode
            )
        ]

        # Include regular files only.
        for name in files:
            item = root_path / name

            if stat.S_ISREG(item.lstat().st_mode):
                discovered_files.append(
                    item.relative_to(path).as_posix()
                )

    return discovered_files

# Generate SHA-256 hash of a file
def hash_file(file_path, chunk_size = 65536):
    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")
    
    hash_object = hashlib.sha256()
    
    with open(file_path, "rb") as f:
        # Read the file in chunks of 65,536 bytes until EOF
        while chunk := f.read(chunk_size):
            # Update the hash object with each chunk 
            hash_object.update(chunk)
    
    # Return the hexadecimal digest
    return hash_object.hexdigest()

def create_snapshot(directory):
    files = scan_directory(directory)
    base_path = Path(directory)
    
    # Create an empty dict
    snapshot = {}
    
    # Iterate thru the discovered files
    for relative_path in files:
        full_file_path = base_path / relative_path
        
        # Calculate each file's hash using hash_file()
        file_hash = hash_file(full_file_path)
        
        # Store the relative path as the key and hash as the value
        snapshot[relative_path] = file_hash
    
    # Return the dict       
    return snapshot

def save_baseline(snapshot, baseline_path):
    # Ensure parent directories exist if a nested path is given
    path = Path(baseline_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Save the dict in a readable JSON format
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=4, sort_keys=True)

def load_baseline(baseline_path):
    path = Path(baseline_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Baseline file'{baseline_path}' does not exist.")
    
    # Open the JSON file and load the dict
    with open(path, "r", encoding = "utf-8") as f:
        data = json.load(f)
    
    if not isinstance(data, dict):
        raise ValueError(f"Baseline file '{baseline_path}' must contain a JSON object.")
    
    for relative_path, digest in data.items():
        if (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(
                char not in "0123456789abcdefABCDEF"
                for char in digest
            )
        ):
            raise ValueError(
                f"Invalid SHA-256 hash for {relative_path!r}."
            )

    return {
        relative_path: digest.lower()
        for relative_path, digest in data.items()
    }

def compare_snapshots(baseline, current_snapshot):
    baseline_keys = set(baseline.keys())
    current_keys = set(current_snapshot.keys())

    # Exists in current_snapshot but not in baseline
    added = sorted(current_keys - baseline_keys)

    # Exists in baseline but not in current_snapshot
    deleted = sorted(baseline_keys - current_keys)

    # Exists in both; check whether hashes match or differ
    common_keys = baseline_keys & current_keys
    modified = sorted(
        path for path in common_keys if baseline[path] != current_snapshot[path]
    )
    unchanged = sorted(
        path for path in common_keys if baseline[path] == current_snapshot[path]
    )

    return {
        "added": added,
        "deleted": deleted,
        "modified": modified,
        "unchanged": unchanged,
    }

def parse_args():
    parser = argparse.ArgumentParser(description="File Integrity Monitor: create & verify SHA-256 directory baselines.")
    parser.add_argument(
        "operation",
        choices=["init", "verify"],
        help="Operation to perform: 'init' to create a baseline, 'verify' to check integrity.",
    )
    parser.add_argument(
        "directory",
        help="Path to the target directory to monitor.",
    )
    parser.add_argument(
        "--baseline",
        required=True,
        help="Path to the baseline JSON file (must be outside the monitored directory).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow overwriting an existing baseline file during 'init'.",
    )
    return parser.parse_args()

def get_interactive_inputs():
    while True:
        # Ask the user for the directory to scan and clean accidental spaces or quotes
        input_directory = input("Enter the directory to scan: ").strip().strip('"').strip("'")

        # Check if the user provided an empty input
        if not input_directory:
            confirm = input("Input left empty. Scan the current directory? (y/n): ").strip().lower()

            if confirm in ("y", "yes"):
                input_directory = str(Path.cwd())
                break
            else:
                print("Please enter a valid directory path.\n")
                continue
        else:
            break

    # Default baseline location outside the monitored folder (next to main.py)
    default_baseline = Path(__file__).resolve().parent / "baseline.json"
    baseline_input = (
        input(f"Enter baseline file path [Press Enter for '{default_baseline}']: ").strip().strip('"').strip("'")
    )
    baseline_path = baseline_input if baseline_input else str(default_baseline)

    print("\nSelect an option:")
    print("1. Create new baseline snapshot (init)")
    print("2. Compare current directory against saved baseline (verify)")
    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "1":
        operation = "init"
        force = False
        if Path(baseline_path).exists():
            overwrite = (
                input(f"Baseline '{baseline_path}' already exists. Overwrite? (y/n): ")
                .strip()
                .lower()
            )
            force = overwrite in ("y", "yes")
    elif choice == "2":
        operation = "verify"
        force = False
    else:
        print("Invalid choice. Exiting.", file=sys.stderr)
        sys.exit(2)

    return operation, input_directory, baseline_path, force

def run_monitor(operation, directory, baseline_path, force=False):
    target_dir = Path(directory).resolve()
    baseline_file = Path(baseline_path).resolve()

    # Reject a baseline path located inside (or equal to) the monitored directory
    if baseline_file == target_dir or baseline_file.is_relative_to(target_dir):
        print(
            f"Error: Baseline file '{baseline_file}' cannot be inside the monitored directory '{target_dir}'.",
            file=sys.stderr,
        )
        return 2

    # Prevent accidental baseline overwrites on 'init' unless --force is passed
    if operation == "init" and baseline_file.exists() and not force:
        print(
            f"Error: Baseline file '{baseline_file}' already exists. Use --force to overwrite it.",
            file=sys.stderr,
        )
        return 2

    print("\nScanning directory...")

    # Scan the directory and hash files
    try:
        current_snapshot = create_snapshot(target_dir)
    except (FileNotFoundError, NotADirectoryError, PermissionError, OSError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    # Execute requested operation
    if operation == "init":
        try:
            save_baseline(current_snapshot, baseline_file)
        except (PermissionError, OSError) as err:
            print(f"Error: Failed to save baseline file: {err}", file=sys.stderr)
            return 2

        print(f"\nBaseline saved to: {baseline_file}")
        print(f"Total files hashed: {len(current_snapshot)}")
        for rel_path, file_hash in sorted(current_snapshot.items()):
            print(f"    {rel_path} -> {file_hash}")
        print("\nScan completed.")
        return 0

    elif operation == "verify":
        try:
            baseline = load_baseline(baseline_file)
        except (FileNotFoundError, PermissionError, OSError) as err:
            print(f"Error: {err}", file=sys.stderr)
            return 2
        except (json.JSONDecodeError, ValueError) as err:
            print(f"Error: Malformed baseline JSON in '{baseline_file}': {err}", file=sys.stderr)
            return 2

        report = compare_snapshots(baseline, current_snapshot)

        print("\n=== Integrity Check Report ===")
        for category in ("added", "deleted", "modified", "unchanged"):
            items = report[category]
            print(f"\n{category.upper()} ({len(items)}):")
            if items:
                for path in items:
                    print(f"    - {path}")
            else:
                print("    None")

        print("\nScan completed.")

        has_changes = bool(report["added"] or report["deleted"] or report["modified"])
        if has_changes:
            print("Verification result: CHANGES DETECTED.")
            return 1
        else:
            print("Verification result: No changes detected.")
            return 0

    return 2

def main():
    try:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(errors="backslashreplace")
                        
        # If no CLI arguments were provided (only the script name is in sys.argv), use interactive mode
        if len(sys.argv) == 1:
            operation, directory, baseline_path, force = get_interactive_inputs()
        else:
            args = parse_args()
            operation = args.operation
            directory = args.directory
            baseline_path = args.baseline
            force = args.force

        exit_code = run_monitor(operation, directory, baseline_path, force)
        
        
    except Exception as err:
        try:
            print(f"Error: {ascii(err)}", file=sys.stderr)
        except (OSError, UnicodeError):
            pass

        exit_code = 2
    sys.exit(exit_code)

if __name__ == "__main__":
    main()