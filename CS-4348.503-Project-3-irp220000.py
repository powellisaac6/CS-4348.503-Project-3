import os
import sys

BLOCK_SIZE = 512
MAG_NUM = b"4348PRJ3"
INT_SIZE = 8
MAX_KEYS = 19
MAX_CHILDREN = 20

# Convert integer to big endian 
def int_to_big(n):
    return n.to_bytes(INT_SIZE, "big")

# Convert big endian to integer
def big_to_int(b):
    return int.from_bytes(b, "big")

# Read one 512 byte block
def read_block(f, block_id):
    f.seek(block_id * BLOCK_SIZE)
    data = f.read(BLOCK_SIZE)
    if len(data) != BLOCK_SIZE:
        raise ValueError(f"Block id: {block_id} invalid read")
    return data

# Write data to one 512 byte block
def write_block(f, block_id, data):
    if len(data) > BLOCK_SIZE:
        raise ValueError("data size exceeds block")
    f.seek(block_id * BLOCK_SIZE)
    f.write(data.ljust(BLOCK_SIZE, b"\x00"))

# Build header by writing its contents to block 0
def write_header(f, root_id, next_block_id):
    write_block(f, 0, MAG_NUM + int_to_big(root_id) + int_to_big(next_block_id))

# Read block 0
def read_header(f):
    block = read_block(f, 0)
    if block[0:8] != MAG_NUM:   # Verifies magic number
        raise ValueError("bad magic number")    
    return big_to_int(block[8:16]), big_to_int(block[16:24])

# Exit system and print error message
def kill(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)

# B tree node
class Node:
    def __init__(self, block_id, parent=0, keys=None, values=None, children=None):
        self.block_id = block_id
        self.parent = parent
        self.keys = keys or []
        self.values = values or []
        self.children = children or [0] * MAX_CHILDREN

# Write a whole node and all its contents to a block
def write_node(f, node):
    # Convert block id, parent id, and current number of keys to big endian
    data = int_to_big(node.block_id) + int_to_big(node.parent) + int_to_big(len(node.keys))

    # Convert keys, values, and children to big endian
    for i in range(MAX_KEYS):
        data += int_to_big(node.keys[i] if i < len(node.keys) else 0)   # Empty slots are padded with 0s
    for i in range(MAX_KEYS):
        data += int_to_big(node.values[i] if i < len(node.values) else 0)
    for child in node.children:
        data += int_to_big(child)

    # Write to block
    write_block(f, node.block_id, data)

# Read from a block as a Node object
def read_node(f, block_id):
    b = read_block(f, block_id) # Read block as bytes
    n = big_to_int(b[16:24])    # Number of keys in the node
    
    # If the number of keys is greater than the maximum number, raise an error.
    if n > MAX_KEYS:
        raise ValueError(f"Block id: {block_id} has a greater amount than {MAX_KEYS} keys ({n}).")

    # Convert keys, values, and children from big endian to integers
    keys = [big_to_int(b[24 + 8 * i:32 + 8 * i]) for i in range(n)]
    values = [big_to_int(b[176 + 8 * i:184 + 8 * i]) for i in range(n)]
    children = [big_to_int(b[328 + 8 * i:336 + 8 * i]) for i in range(MAX_CHILDREN)]

    # Return as a Node object
    return Node(big_to_int(b[0:8]), big_to_int(b[8:16]), keys, values, children)

# Validate index file before opening it
def open_idx(path, mode="r+b"):

    # Check to see if file exists
    if not os.path.isfile(path):
        kill(f"index file '{path}' does not exist")

    # Opens file
    f = open(path, mode)

    # Check file size and read header
    try:
        if os.path.getsize(path) % BLOCK_SIZE != 0:
            raise ValueError("Invalid file size (must be multiple of 512)")
        read_header(f)

    # Check to see if the index file is valid
    except ValueError:
        f.close()
        kill(f"'{path}' is an invalid index file")
    return f

# Check if a key is valid then returns it as an integer
def check_key(s):
    # Valid if ascii and a digit less than 2^64
    if not (s.isascii() and s.isdigit()) or int(s) >= 2 ** 64:
        kill(f"'{s}' is an invalid unsigned integer")
    return int(s)

# Search tree for a node with a key that matches the key we are searching for. If found, return the key and its value. If not found, return None.
def search_tree(f, key):
    # Read the header to get the block id of the root
    block_id, _ = read_header(f)

    # block_id = 0 means no node
    # Traverse the tree until the block id is 0
    while block_id != 0:
        # Read current node
        node = read_node(f, block_id)
        
        # Start at first key
        i = 0

        # Skip any keys less than what we are searching for
        while i < len(node.keys) and key > node.keys[i]:
            i += 1

        # i is the first key either equal to or greater than the key we are searching for
        if i < len(node.keys) and node.keys[i] == key:
            return node.keys[i], node.values[i] # If the key is equal, return the key and its value.
        block_id = node.children[i] # No match -> child is now the next node we look at

    # No more nodes to check
    return None

# Update the parent id of a block without loading into memory
def set_parent(f, block_id, parent_id):
    f.seek(block_id * BLOCK_SIZE + 8)
    f.write(int_to_big(parent_id))

# Split full child and move middle key up
def split_child(f, parent, i, child, new_block_id):
    mid = MAX_KEYS // 2     # Middle key index

    # The 9 keys and values after the middle key go into the new node
    new_node = Node(new_block_id, parent.block_id, child.keys[mid + 1:], child.values[mid + 1:], child.children[mid + 1:] + [0] * (mid + 1))

    # Middle key and value moves up to the parent
    # New child added to the parent
    parent.keys.insert(i, child.keys[mid])
    parent.values.insert(i, child.values[mid])
    parent.children.insert(i + 1, new_node.block_id)
    parent.children.pop()   # Pop the empty slot so there are 20 child pointers

    # The 9 keys and values before the middle key go into the child
    child.keys = child.keys[:mid]
    child.values = child.values[:mid]
    child.children = child.children[:mid + 1] + [0] * (MAX_CHILDREN - mid - 1)

    # Save nodes
    write_node(f, child)
    write_node(f, new_node)
    write_node(f, parent)

    # Update parent ids of children that moved
    for c in new_node.children:
        if c != 0:
            set_parent(f, c, new_node.block_id)

    return new_node

# Insert a key and value into the tree
def insert_kv(f, key, value):
    # Read header
    root_id, next_block_id = read_header(f)

    # Case 1: Tree is empty
    if root_id == 0:
        node = Node(next_block_id, 0, [key], [value])       # Create node with block id of 1
        write_node(f, node)                                 # Save node to index file
        write_header(f, node.block_id, next_block_id + 1)   # Update header
        return

    # Case 2: Tree is not empty, start at the root
    node = read_node(f, root_id)

    # Create new root and split the old root if it is full
    if len(node.keys) == MAX_KEYS:
        root = Node(next_block_id, 0, [], [], [node.block_id] + [0] * (MAX_CHILDREN - 1))
        node.parent = root.block_id
        split_child(f, root, 0, node, next_block_id + 1)
        root_id = root.block_id
        next_block_id += 2
        write_header(f, root_id, next_block_id)
        node = root
        root = None     # Drop the extra reference so only the nodes in use stay in memory

    # Traverse down the tree, splitting any full node in the process
    while True:
        i = 0
        while i < len(node.keys) and key > node.keys[i]: # Iterate until correct position has been found
            i += 1

        # If the key exists in the node, overwrite its value
        if i < len(node.keys) and node.keys[i] == key:
            node.values[i] = value
            write_node(f, node)
            return

        # Add key and value in sorted position if leaf node
        if node.children[0] == 0:
            node.keys.insert(i, key)
            node.values.insert(i, value)
            write_node(f, node)
            return

        # Read the child if not a leaf
        child = read_node(f, node.children[i])

        # If child is full, split it first
        if len(child.keys) == MAX_KEYS:
            new_node = split_child(f, node, i, child, next_block_id)
            next_block_id += 1
            write_header(f, root_id, next_block_id)

            # Middle key moved up, check it before picking a side
            if key == node.keys[i]:
                node.values[i] = value
                write_node(f, node)
                return
            if key > node.keys[i]:
                child = new_node

        # Move down to the child
        node = child
        new_node = None     # Drop the extra reference so only the nodes in use stay in memory

# Traverse the tree in key order keeping only one node in memory at a time
def traverse_tree(f):
    # Read header
    root_id, _ = read_header(f)

    # Empty tree
    if root_id == 0:
        return

    # Begin where the smallest key is (leftmost leaf)
    node = read_node(f, root_id)
    while node.children[0] != 0:
        node = read_node(f, node.children[0])
    i = 0

    while True:
        # Get next key and value
        if i < len(node.keys):
            yield node.keys[i], node.values[i]

            # Leaf node
            if node.children[0] == 0:
                i += 1 # Go to next key

            # Not a leaf
            else:
                node = read_node(f, node.children[i + 1]) # Load right child
                while node.children[0] != 0:
                    node = read_node(f, node.children[0]) # Traverse down until a leaf is reached
                i = 0

        # The node is finished, move up to parent
        else:
            # Root reached
            if node.parent == 0:
                return
            child_id = node.block_id            # Save block id of node that was just finished
            node = read_node(f, node.parent)    # Set current node to parent
            i = node.children.index(child_id)   # Save index of the child that just finished so we know which parent key comes next

# Validate the create command
def create(args):
    if len(args) != 1:
        kill("usage: py CS-4348.503-Project-3-irp220000.py create <file>")
    path = args[0]
    try:
        with open(path, "xb") as f: # Create new file and write header
            write_header(f, 0, 1)

    # File already exists
    except FileExistsError:
        kill(f"file '{path}' already exists")
    # File can't be created
    except OSError as e:
        kill(f"could not create '{path}': {e.strerror}")

# Validate the search command
def search(args):
    # Kill if invalid number of arguments
    if len(args) != 2:
        kill("usage: py CS-4348.503-Project-3-irp220000.py search <file> <key>")
    key = check_key(args[1])    # Validate key

    # Validate index file and open as f
    with open_idx(args[0], "rb") as f:
        result = search_tree(f, key)    # Search tree for a match on the key given in the arguments
    
    # No key found, kill program
    if result is None:
        kill(f"key {key} not found")
    
    # Print key and value
    print(f"{result[0]},{result[1]}")

# Validate the insert command
def insert(args):
    # Kill if invalid number of arguments
    if len(args) != 3:
        kill("usage: py CS-4348.503-Project-3-irp220000.py insert <file> <key> <value>")
    key = check_key(args[1])    # Validate key
    value = check_key(args[2])  # Validate value

    # Validate index file and open as f, allow read and write
    with open_idx(args[0], "r+b") as f:
        insert_kv(f, key, value)

# Validate the load command
def load(args):
    # Kill if invalid number of arguments
    if len(args) != 2:
        kill("usage: py CS-4348.503-Project-3-irp220000.py load <file> <csv>")

    # Validate index file and open as f, allow read and write
    with open_idx(args[0], "r+b") as f:
        # Kill the program if the csv file doesn't exist
        if not os.path.isfile(args[1]):
            kill(f"csv file '{args[1]}' does not exist")

        # Read each pair line by line and insert
        with open(args[1], "r") as src:
            for line_num, line in enumerate(src, 1):
                line = line.strip()

                # Skip blank lines
                if line == "":
                    continue

                # Kill if not a key,value pair
                parts = line.split(",")
                if len(parts) != 2:
                    kill(f"line {line_num} of '{args[1]}' is not a key,value pair")

                insert_kv(f, check_key(parts[0].strip()), check_key(parts[1].strip()))

# Validate the print command
def print_tree(args):
    # Kill if invalid number of arguments
    if len(args) != 1:
        kill("usage: py CS-4348.503-Project-3-irp220000.py print <file>")

    # Validate index file and open as f
    with open_idx(args[0], "rb") as f:
        # Print each pair in key order
        for key, value in traverse_tree(f):
            print(f"{key},{value}")

# Validate the extract command
def extract(args):
    # Kill if invalid number of arguments
    if len(args) != 2:
        kill("usage: py CS-4348.503-Project-3-irp220000.py extract <file> <output>")

    # Validate index file and open as f
    with open_idx(args[0], "rb") as f:
        try:
            # Error if the output file already exists so an existing file remains unmodified
            with open(args[1], "x", newline="\n") as out:
                # Write each pair in key order
                for key, value in traverse_tree(f):
                    out.write(f"{key},{value}\n")

        # Output file already exists
        except FileExistsError:
            kill(f"file '{args[1]}' already exists")
        # Output file can't be created
        except OSError as e:
            kill(f"could not create '{args[1]}': {e.strerror}")

COMMANDS = {
    "create": create,
    "search": search,
    "insert": insert,
    "load": load,
    "print": print_tree,
    "extract": extract
}

def main():
    if len(sys.argv) < 2:
        kill("usage: py CS-4348.503-Project-3-irp220000.py <command> [args]")
    cmd = sys.argv[1]
    if cmd not in COMMANDS:
        kill(f"invalid command '{cmd}'")
    COMMANDS[cmd](sys.argv[2:])


if __name__ == "__main__":
    main()