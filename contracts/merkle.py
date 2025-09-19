import csv
import hashlib
import json

def read_csv_data(filepath):
    data = []
    with open(filepath, 'r', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            data.append(row)
    return data

def hash_leaf(data_row):
    serialized_row = ",".join(data_row) 
    return hashlib.sha256(serialized_row.encode('utf-8')).hexdigest()

def build_merkle_tree(leaf_hashes):
    if not leaf_hashes:
        return None

    levels = [] 
    current_level = leaf_hashes[:] 
    levels.append(current_level)

    while len(current_level) > 1:
        next_level = []
        if len(current_level) % 2 != 0:
            current_level.append(current_level[-1])

        for i in range(0, len(current_level), 2):
            left_hash = current_level[i]
            right_hash = current_level[i+1]
            combined_hash = hashlib.sha256((left_hash + right_hash).encode('utf-8')).hexdigest()
            next_level.append(combined_hash)
        current_level = next_level
        levels.append(current_level)
    
    return levels  

def get_proof(index, levels):
    proof = []
    for level in levels[:-1]: 
        if len(level) % 2 != 0:
            level = level + [level[-1]]

        is_right_node = index % 2
        sibling_index = index - 1 if is_right_node else index + 1

        if sibling_index < len(level):
            proof.append(level[sibling_index])
        index //= 2
    return proof

def create_merkle_tree_from_csv(filepath):
    csv_data = read_csv_data(filepath)
    leaf_hashes = [hash_leaf(row) for row in csv_data]
    levels = build_merkle_tree(leaf_hashes)
    merkle_root = levels[-1][0]
    return merkle_root, levels, csv_data

if __name__ == "__main__":
    import sys
    if len(sys.argv) <2:
        print("Usage: python merkle.py <path_to_csv> (-ex) to export proofs to proofs.json")
        sys.exit(1)

    csv_filepath = sys.argv[1]
    merkle_root, levels, entries = create_merkle_tree_from_csv(csv_filepath)
    print(f"Merkle Root: {merkle_root}")

    proofs_dict = {}
    for i, row in enumerate(entries):
        addr = row[0]  
        proof = get_proof(i, levels)
        proofs_dict[addr] = {
            "row": row,
            "proof": proof
        }
    if len(sys.argv) == 3 and sys.argv[2] == "-ex":
        with open("proofs.json", "w") as f:
            json.dump({
                "merkle_root": merkle_root,
                "proofs": proofs_dict
            }, f, indent=2)

        print("Proofs exported to proofs.json")
