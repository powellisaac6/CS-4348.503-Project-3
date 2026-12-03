import importlib.util
import os
import random
import subprocess
import sys
import tempfile
import time

# Project file
PROJECT = sys.argv[1] if len(sys.argv) > 1 else "CS-4348.503-Project-3-irp220000.py"

# Load project file
spec = importlib.util.spec_from_file_location("project3", PROJECT)
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)

# Run project file
def run(*args):
    return subprocess.run([sys.executable, PROJECT, *args], capture_output=True, text=True)

# Count depth of the tree
def depth(f):
    root_id, _ = p3.read_header(f)  # Get root id from header
    
    # Empty tree, depth 0
    if root_id == 0:
        return 0
    
    levels = 1
    node = p3.read_node(f, root_id)

    # Increment levels until a leaf node is reached
    while node.children[0] != 0:
        node = p3.read_node(f, node.children[0])
        levels += 1
    return levels

# Load 1,000 key csv file, then run the print and extract commands
def test_csv(tmp):
    keys = random.sample(range(1, 10 ** 6), 1000)   # Random 1,000 keys
    csv_path = os.path.join(tmp, "keys.csv")
    index_path = os.path.join(tmp, "csv.idx")
    out_path = os.path.join(tmp, "out.csv")

    # Create csv file and load with the random pairs
    with open(csv_path, "w") as f:
        for k in keys:
            f.write(f"{k},{k * 2}\n")
    expected = "".join(f"{k},{k * 2}\n" for k in sorted(keys))

    # Create index file
    assert run("create", index_path).returncode == 0, "create failure"

    # Load csv file into index
    assert run("load", index_path, csv_path).returncode == 0, "load failure"

    # Print the index file
    printed = run("print", index_path)
    assert printed.returncode == 0, "print failure"
    assert printed.stdout.replace("\r\n", "\n") == expected, "incorrect print output"

    # Extract the index file into a csv
    assert run("extract", index_path, out_path).returncode == 0, "extract failure"
    with open(out_path, newline="") as f:
        assert f.read() == expected, "incorrect extract output"

    again = run("extract", index_path, out_path)
    assert again.returncode != 0, "extract overwrote an existing file"

    print("PASS: 1,000 key csv with load, print, and extract commands")

# Insert 5,000 keys in a specific order, then check the tree
def test_orders(tmp, name, keys):
    index_path = os.path.join(tmp, f"{name}.idx")

    # Create index file
    with open(index_path, "xb") as f:
        p3.write_header(f, 0, 1) # Write header

    # Insert keys into the index file
    with open(index_path, "r+b") as f:
        for k in keys:
            p3.insert_kv(f, k, k + 1)

       
        got = list(p3.traverse_tree(f)) # List of key,value pairs from traversal
        
        # Ensure that the list is valid
        assert got == [(k, k + 1) for k in sorted(keys)], f"{name}: incorrect traversal" 

        # Check to see if 500 random keys were inserted in the correct position
        for k in random.sample(keys, 500):
            assert p3.search_tree(f, k) == (k, k + 1), f"{name}: search missed {k}"

        # Ensure searching for a key that was never inserted finds nothing
        assert p3.search_tree(f, 10 ** 9) is None, f"{name}: search found a missing key"

        # Check to see if the next free block matches the file size
        _, next_block = p3.read_header(f)
        assert next_block * p3.BLOCK_SIZE == os.path.getsize(index_path), f"{name}: header block id is wrong"

        # Depth of tree
        levels = depth(f)

    print(f"PASS: 5,000 keys {name}. Tree depth: {levels} ")


def main():
    random.seed(4348)   # Random seed
    start = time.time() # Time the tests
    with tempfile.TemporaryDirectory() as tmp:
        test_csv(tmp) # Create csv file in temporary directory

        keys = random.sample(range(1, 10 ** 7), 5000)                  # Random 5000 keys
        test_orders(tmp, "ascending", sorted(keys))                    # Ascending order test
        test_orders(tmp, "descending", sorted(keys, reverse=True))     # Descending order test
        
        shuffled = keys[:]                      # Copy keys
        random.shuffle(shuffled)                # Put keys in random order
        test_orders(tmp, "random", shuffled)    # Random order test

    print(f"All tests passed. Elapsed time: {time.time() - start:.1f} seconds")


if __name__ == "__main__":
    main()