import importlib.util
import os
import random
import sys

path_to_project = sys.argv[1] if len(sys.argv) > 1 else "CS-4348.503-Project-3-irp220000.py"
spec = importlib.util.spec_from_file_location("p3", path_to_project)
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)


def collect(f, block_id, parent_id, out):
    node = p3.read_node(f, block_id)
    assert node.parent == parent_id, f"bad parent id in block {block_id}"
    assert len(node.keys) <= p3.MAX_KEYS
    n = len(node.keys)
    leaf = node.children[0] == 0
    for i in range(n):
        if not leaf:
            collect(f, node.children[i], block_id, out)
        out.append(node.keys[i])
    if not leaf:
        collect(f, node.children[n], block_id, out)


def run(name, keys):
    path = "test.idx"
    if os.path.exists(path):
        os.remove(path)
    with open(path, "xb") as f:
        p3.write_header(f, 0, 1)
    with open(path, "r+b") as f:
        for k in keys:
            p3.insert_kv(f, k, k * 10)
        for k in keys:
            assert p3.search_tree(f, k) == (k, k * 10), f"{name}: key {k} missing"
        root_id, next_block_id = p3.read_header(f)
        assert os.path.getsize(path) == next_block_id * p3.BLOCK_SIZE, f"{name}: next block id wrong"
        out = []
        collect(f, root_id, 0, out)
        assert out == sorted(keys), f"{name}: keys out of order"
    print(name, "ok")


keys = list(range(1, 1001))
run("ascending", keys)
run("descending", keys[::-1])
random.shuffle(keys)
run("random", keys)
