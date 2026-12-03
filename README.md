# CS4348 Project 3

## Files
- CS-4348.503-Project-3-irp220000.py: A command line index file manager that stores a B-Tree's key,value pairs in a file made up of 512 byte blocks.
- devlog.md: development log.
- test.py: tests the load, print, extract, and insert commands in ascending, descending, and random order.

## How to run
python3 CS-4348.503-Project-3-irp220000.py <command> [arguments]

(On Windows: py CS-4348.503-Project-3-irp220000.py <command> [arguments])

Commands:
- create <file>
- insert <file> <key> <value>
- search <file> <key>
- load <file> <csv>
- print <file>
- extract <file> <output>

Testing: python3 test.py CS-4348.503-Project-3-irp220000.py

## Notes
- Both keys and values must be less than 2^64 and unsigned integers.
- 3 nodes or less are allowed in memory at once.