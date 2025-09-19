import csv
import json
import sha3
from web3 import Web3
import sys

def read_csv_data(filepath):
    """Read CSV data from file"""
    data = []
    with open(filepath, 'r', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            data.append(row)
    return data

def hash_leaf(data_row):
    """Hash a leaf node (CSV row) using Keccak-256 - MUST MATCH SOLIDITY"""
    serialized_row = ",".join(data_row)
    encoded = serialized_row.encode('utf-8')
    hash_bytes = sha3.keccak_256(encoded).digest()
    return Web3.to_hex(hash_bytes)

def build_merkle_tree_solmate_compatible(leaf_hashes):
    """Build Merkle tree compatible with Solmate library"""
    if not leaf_hashes:
        return None

    levels = []
    # Convert to bytes for comparison operations
    current_level_bytes = [Web3.to_bytes(hexstr=h) for h in leaf_hashes]
    # Store hex representation for proof generation
    levels.append(leaf_hashes)

    current_level = current_level_bytes
    
    while len(current_level) > 1:
        next_level_bytes = []
        next_level_hex = []
        
        if len(current_level) % 2 != 0:
            current_level.append(current_level[-1])
            levels[-1].append(levels[-1][-1])

        for i in range(0, len(current_level), 2):
            left_hash = current_level[i]
            right_hash = current_level[i+1]
            
            # CRITICAL: Solmate-compatible sorting - different logic!
            # Solmate uses: if leaf > proofElement then leaf goes first
            # So we need to consistently put the larger hash first
            if left_hash > right_hash:
                combined = left_hash + right_hash
            else:
                combined = right_hash + left_hash
                
            combined_hash = sha3.keccak_256(combined).digest()
            next_level_bytes.append(combined_hash)
            next_level_hex.append(Web3.to_hex(combined_hash))
        
        current_level = next_level_bytes
        levels.append(next_level_hex)
    
    return levels

def get_proof_solmate_compatible(index, levels):
    """Get Merkle proof compatible with Solmate library"""
    proof = []
    current_index = index
    
    for level in levels[:-1]:
        sibling_index = current_index + 1 if current_index % 2 == 0 else current_index - 1
        
        if sibling_index < len(level):
            # Convert to bytes to determine the order Solmate will use
            current_hash_bytes = Web3.to_bytes(hexstr=level[current_index])
            sibling_hash_bytes = Web3.to_bytes(hexstr=level[sibling_index])
            
            # Solmate expects the proof element in a specific order
            # Based on its assembly logic: if leaf > proofElement
            proof.append(level[sibling_index])
        
        current_index //= 2
    
    return proof

def verify_proof_solmate_compatible(proof, root, leaf_hash):
    """Verify proof using the same logic as Solmate library (for testing)"""
    current_hash = Web3.to_bytes(hexstr=leaf_hash)
    
    for proof_element in proof:
        proof_bytes = Web3.to_bytes(hexstr=proof_element)
        
        # Replicate Solmate's assembly logic:
        # if leaf > proofElement then hash(leaf, proofElement)
        # else hash(proofElement, leaf)
        if current_hash > proof_bytes:
            current_hash = sha3.keccak_256(current_hash + proof_bytes).digest()
        else:
            current_hash = sha3.keccak_256(proof_bytes + current_hash).digest()
    
    return Web3.to_hex(current_hash) == root

def create_merkle_tree_from_csv(filepath):
    """Create Merkle tree from CSV file with Solmate compatibility"""
    csv_data = read_csv_data(filepath)
    leaf_hashes = [hash_leaf(row) for row in csv_data]
    levels = build_merkle_tree_solmate_compatible(leaf_hashes)
    merkle_root = levels[-1][0] if levels else "0x"
    return merkle_root, levels, csv_data

def export_proofs_to_json(merkle_root, proofs_dict, filename="proofs.json"):
    export_data = {
        "merkle_root": merkle_root,
        "proofs": proofs_dict
    }
    
    with open(filename, "w") as f:
        json.dump(export_data, f, indent=2)
    
    return filename

def main():
    if len(sys.argv) < 2:
        print("Usage: python merkle.py <path_to_csv> [output_file.json]")
        print("Example: python merkle.py data.csv proofs.json")
        sys.exit(1)

    csv_filepath = sys.argv[1]
    output_filename = sys.argv[2] if len(sys.argv) > 2 else "proofs.json"

    print(f"Reading CSV data from {csv_filepath}...")
    merkle_root, levels, entries = create_merkle_tree_from_csv(csv_filepath)
    print(f"Merkle Root: {merkle_root}")
    print(f"Number of entries: {len(entries)}")

    # Generate proofs for all entries
    proofs_dict = {}
    for i, row in enumerate(entries):
        address = row[0]
        leaf_hash = hash_leaf(row)
        proof = get_proof_solmate_compatible(i, levels)
        
        is_valid = verify_proof_solmate_compatible(proof, merkle_root, leaf_hash)
        
        proofs_dict[address] = {
            "index": i,
            "data": row,
            "leaf_hash": leaf_hash,
            "proof": proof,
            "verified_python": is_valid  
        }
        
        status = "✓" if is_valid else "✗"
        print(f"{status} Proof for {address} ({i+1}/{len(entries)}) - Valid: {is_valid}")

    output_file = export_proofs_to_json(merkle_root, proofs_dict, output_filename)
    print(f"Proofs exported to {output_file}")
    
    valid_count = sum(1 for proof in proofs_dict.values() if proof['verified_python'])
    print(f"Verification: {valid_count}/{len(entries)} proofs valid in Python")

    return merkle_root, proofs_dict

if __name__ == "__main__":
    main()