"""
Deploy contract using Hardhat's compiled artifacts
"""
import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blockchain.ethereum_blockchain import EthereumBlockchain
from blockchain.ethereum_config import EthereumConfig
from web3 import Web3

def main():
    print("=" * 60)
    print("Deploying LibraryLending Contract (using Hardhat artifacts)")
    print("=" * 60)
    
    # Load Hardhat's compiled artifact
    # Try the new path first (with blockchain/contracts structure)
    artifact_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'artifacts',
        'blockchain',
        'contracts',
        'LibraryLending.sol',
        'LibraryLending.json'
    )
    
    # Fallback to old path structure
    if not os.path.exists(artifact_path):
        artifact_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'artifacts',
            'contracts',
            'LibraryLending.sol',
            'LibraryLending.json'
        )
    
    if not os.path.exists(artifact_path):
        print("ERROR: Hardhat artifact not found!")
        print("Please run: npx hardhat compile")
        return
    
    with open(artifact_path, 'r') as f:
        artifact = json.load(f)
    
    bytecode = artifact['bytecode']
    abi = artifact['abi']
    
    print(f"✓ Loaded artifact")
    print(f"  Bytecode length: {len(bytecode) - 2} hex chars")
    print(f"  ABI functions: {len([x for x in abi if x.get('type') == 'function'])}")
    
    # Get config
    config = EthereumConfig.get_config()
    
    if not config['is_configured']:
        print("ERROR: Ethereum not configured!")
        return
    
    print(f"\nNetwork: {config['network']}")
    print(f"RPC URL: {config['rpc_url']}")
    
    # Initialize Web3
    w3 = Web3(Web3.HTTPProvider(config['rpc_url']))
    
    if not w3.is_connected():
        print("ERROR: Failed to connect to Ethereum node")
        return
    
    # Get account
    from eth_account import Account
    account = Account.from_key(config['private_key'])
    
    print(f"Account: {account.address}")
    balance = w3.eth.get_balance(account.address)
    print(f"Balance: {balance / 1e18:.4f} ETH")
    
    if balance == 0:
        print("WARNING: Account has no balance!")
        return
    
    # Contract parameters
    max_borrow_days = 14
    max_renewals = 2
    fine_per_day = 1000000000000000  # 0.001 ETH in wei
    max_books_per_user = 5
    
    print("\n" + "=" * 60)
    print("Deploying contract...")
    print("=" * 60)
    
    # Create contract
    LibraryLending = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    # Build constructor
    constructor = LibraryLending.constructor(
        max_borrow_days,
        max_renewals,
        fine_per_day,
        max_books_per_user
    )
    
    # Get nonce
    nonce = w3.eth.get_transaction_count(account.address, 'pending')
    
    # Build transaction
    transaction = constructor.build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 8000000,
        'gasPrice': w3.eth.gas_price or 20000000000
    })
    
    # Sign transaction
    signed_txn = w3.eth.account.sign_transaction(transaction, config['private_key'])
    raw_tx = signed_txn.raw_transaction if hasattr(signed_txn, 'raw_transaction') else signed_txn.rawTransaction
    
    print(f"Bytecode length: {len(bytecode) - 2} hex chars")
    print(f"Nonce: {nonce}, Gas: {transaction['gas']}")
    print("Sending transaction...")
    
    # Send transaction
    tx_hash = w3.eth.send_raw_transaction(raw_tx)
    print(f"Transaction hash: {tx_hash.hex()}")
    
    # Wait for receipt
    print("Waiting for confirmation...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    contract_address = tx_receipt.contractAddress
    
    print("\n" + "=" * 60)
    print("✓ Contract deployed successfully!")
    print("=" * 60)
    print(f"Contract Address: {contract_address}")
    print(f"Transaction Hash: {tx_hash.hex()}")
    print(f"Block Number: {tx_receipt.blockNumber}")
    print(f"Gas Used: {tx_receipt.gasUsed}")
    print("=" * 60)
    
    # Update .env file
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        updated = False
        for i, line in enumerate(lines):
            if line.startswith('CONTRACT_ADDRESS='):
                lines[i] = f'CONTRACT_ADDRESS={contract_address}\n'
                updated = True
                break
        
        if not updated:
            lines.append(f'CONTRACT_ADDRESS={contract_address}\n')
        
        with open(env_path, 'w') as f:
            f.writelines(lines)
        
        print(f"\n✓ Updated .env file with contract address")
    
    print("\nYou can now start the server:")
    print("  py scripts/run_node.py")

if __name__ == "__main__":
    main()

