
# File Integrity Monitor

A small Python tool that records SHA-256 hashes of files in a directory and detects files that have been added, deleted, or modified since the initial scan.

I built this project to improve my Python programming skills and gain practical experience with cryptographic hashing and file integrity verification.

## Features

- Recursive directory scanning
- SHA-256 hashing with chunk-based file reading
- JSON baseline storage
- Detection of added, deleted, modified, and unchanged files
- Interactive and command-line modes
- Baseline overwrite protection
- Symbolic link exclusion
- Exit codes for scripting and automation
- SHA-256 baseline hash validation
- Abort scans when filesystem access errors are detected

## Requirements

Python 3.9 or later is expected to work. Development and testing were performed using Python 3.12.

No external dependencies are required.

## Usage

### Interactive Mode

```bash
python main.py
```

Follow the prompts to create a baseline or verify a directory.

### Command-Line Mode

Create a baseline:

```bash
python main.py init test_folder --baseline baseline.json
```

Verify directory integrity:

```bash
python main.py verify test_folder --baseline baseline.json
```

Intentionally replace an existing baseline:

```bash
python main.py init test_folder --baseline baseline.json --force
```

Display available arguments:

```bash
python main.py --help
```

The baseline must be stored outside the monitored directory.

## Example Output

```text
=== Integrity Check Report ===

ADDED (1):
    - new_file.txt

DELETED (1):
    - old_file.txt

MODIFIED (1):
    - report.txt

UNCHANGED (1):
    - notes.txt

Verification result: CHANGES DETECTED.
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Baseline created or no changes detected |
| 1 | Changes detected |
| 2 | Input or execution error handled by the program |

## Testing

Functional testing was performed using Python 3.12 on Linux, covering file hashing, baseline storage, change detection, interactive and CLI operations, and error handling.

A permanent automated test suite is planned for a future release.

## Limitations

- Verification depends on the baseline remaining trustworthy. Baselines are not digitally signed.
- Changes to file permissions, timestamps, and empty directories are not tracked.
- Symbolic links are excluded.
- The program performs snapshot-based checks rather than continuous monitoring.
- Files modified during a scan may produce inconsistent results.
- The user must select the same monitored directory when verifying a baseline.


This is an educational cybersecurity project, not a production-grade security monitoring system.

## Future Development

- Automated testing
- Digitally signed baselines
- Extended baseline schema validation
- File exclusion rules
- Scheduled and continuous monitoring

## License

See the LICENSE file.
