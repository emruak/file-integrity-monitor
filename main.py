from pathlib import Path
import sys
import hashlib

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

    print("\nScanning directory...")
    
    try:
        files = scan_directory(input_directory)
    except (FileNotFoundError, NotADirectoryError) as err:
        print(f"Error: {err}")
        sys.exit(1)

    # Display the discovered files
    print(f"\nDiscovered files in '{input_directory}':")
    
    base_path = Path(input_directory)
    for file in files:
        full_file_path = base_path / file
        file_hash = hash_file(full_file_path)
        print(f"{file} -> {file_hash}")
        
        
    # Print the number of files discovered
    print(f"\nTotal files discovered: {len(files)}")
    print(f"\nScan completed.")

if __name__ == "__main__":
    main()