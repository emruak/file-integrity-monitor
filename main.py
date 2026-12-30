from pathlib import Path
import sys
import hashlib
import json

def scan_directory(directory):
    # Validate the directory path and Scans the directory 
    path = Path(directory)
    
    # Check if the path exists
    if not path.exists():
        raise FileNotFoundError(f"The directory {directory} does not exist.")
    
    # Check if the path is a directory
    if not path.is_dir():
        raise NotADirectoryError(f"The path {directory} is not a directory.")
    
    discovered_files = []
    
    # Recursively scan the directory
    for item in path.rglob('*'):
        # Skip symbolic links
        if item.is_symlink():
            continue  
        
        if item.is_file():
            # Store the relative path
            relative_path = item.relative_to(path).as_posix()
            discovered_files.append(relative_path)

    # Return the list of discovered files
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
        return json.load(f)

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

def main():
    while True:
        # Ask the user for the directory to scan and clean accidental spaces or qoutes
        input_directory = input("Enter the directory to scan: ").strip().strip('"').strip("'")
    
        # Check if the user provided an empty input
        if not input_directory:
            confirm = input("Input left empty. Scan the current directory? (y/n): ").strip().lower()

            if confirm in ("y", "yes"):
                input_directory = str(Path.cwd())
                break   # Exit loop and proceed with current directory
            else:
                print("Please enter a valid directory path. \n")
                continue    # Restart the loop and ask for directory again
        else:
            break   # If user entered a non-empty path, exit the loop and proceed

    # Keep baseline.json outside the monitored folder
    baseline_file = Path(__file__).resolve().parent / "baseline.json"

    print("\nSelect an option:")
    print("1. Create new baseline snapshot")
    print("2. Compare current directory against saved baseline")
    choice = input("Enter choice (1 or 2): ").strip()
    
    print("\nScanning directory...")
    
    try:
        current_snapshot = create_snapshot(input_directory)
    except (FileNotFoundError, NotADirectoryError) as err:
        print(f"Error: {err}")
        sys.exit(1)

    if choice == "1":
        save_baseline(current_snapshot, baseline_file)
        print(f"\nBaseline saved to: {baseline_file}")
        print(f"Total files hashed: {len(current_snapshot)}")
        for rel_path, file_hash in sorted(current_snapshot.items()):
            print(f"    {rel_path} -> {file_hash}")
            
    
    
    
    elif choice == "2":
        try:
            baseline = load_baseline(baseline_file)
        except FileNotFoundError as err:
            print(f"Error: {err}")
            print("Run option 1 first to create a baseline.")
            sys.exit(1)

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
    else:
        print("Invalid choice. Exiting.")
        sys.exit(1)

    print(f"\nScan completed.")

if __name__ == "__main__":
    main()