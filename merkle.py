import csv
import hashlib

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

    current_level = leaf_hashes[:] 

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
    
    return current_level[0] 

def create_merkle_tree_from_csv(filepath):
    csv_data = read_csv_data(filepath)
    leaf_hashes = [hash_leaf(row) for row in csv_data]
    merkle_root = build_merkle_tree(leaf_hashes)
    return merkle_root

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python merkle.py <path_to_csv>")
        sys.exit(1)

    csv_filepath = sys.argv[1]
    merkle_root = create_merkle_tree_from_csv(csv_filepath)
    print(f"Merkle Root: {merkle_root}")