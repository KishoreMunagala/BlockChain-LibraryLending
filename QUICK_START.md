# Quick Start Guide

Follow these steps to run the Library Blockchain System.

# Prerequisites Check

Make sure you have:
- ✅ Python 3.8+ installed (`py --version`)
- ✅ Node.js 16+ installed (`node --version`)
- ✅ All dependencies installed (see Step 1 below)

# Step-by-Step Instructions

# Step 1: Install Dependencies (One-time setup)

*Terminal 1 - Install Python packages:
```bash
py -m pip install -r requirements.txt
```

*Terminal 1 - Install Node.js packages:
```bash
npm install
```

# Step 2: Configure Environment

1. Open `.env` file (create it if it doesn't exist)
2. Set these values:
```env
ETHEREUM_RPC_URL=http://localhost:8545
ETHEREUM_PRIVATE_KEY=0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
CONTRACT_ADDRESS=
ETHEREUM_NETWORK=local
```

Note: The private key above is the default Hardhat account #0. It will be shown when you start Hardhat.

# Step 3: Start Hardhat Network

*Terminal 1 - Start the local Ethereum node:
```bash
npx hardhat node
```

Keep this terminal open! You should see:
- Accounts with 10,000 ETH each
- Server running on `http://127.0.0.1:8545/`

# Step 4: Compile Smart Contract

* Terminal 2 (new terminal) - Compile the contract:
```bash
npx hardhat compile
```

You should see: `Compiled 1 Solidity file successfully`

# Step 5: Deploy Smart Contract

* Terminal 2 - Deploy the contract:
```bash
py scripts/deploy_with_artifacts.py
```

Important: The contract address will be automatically saved to `.env` file.

# Step 6: Start the Application

* Terminal 3 (new terminal) - Start Flask server:
```bash
py scripts/run_node.py
```

You should see:
- Server running on `http://localhost:5000`
- Session configuration message

# Step 7: Access the Application

1. Open your web browser
2. Go to: `http://localhost:5000`
3. You'll be redirected to the login page

# First Login

# Create Admin Account (One-time)

You need to create an admin account first. Use Python:

Terminal 4 (new terminal):
```python
from database.database import get_db

db = get_db("library_users.db")
db.create_user(
    user_id="1",
    name="Admin User",
    email="admin@library.com",
    phone="1234567890",
    status="active"
)
db.create_login_credential(
    username="admin",
    password="admin123",
    user_id="1",
    role="admin"
)
print("Admin created! Username: admin, Password: admin123")
```

Or use the web interface to register a regular user first.

# Summary: What's Running?

When everything is set up, you should have:

1. Terminal 1: Hardhat Network (`npx hardhat node`) - Keep running
2. Terminal 2: py scripts/deploy_with_artifacts.py (`Deploy Contract`) - Keep running
3. Terminal 3: Flask Server (`py scripts/run_node.py`) - Keep running
4. Browser: `http://localhost:5000` - application

# Quick Commands Reference

```bash
# Start Hardhat Network
npx hardhat node

# Compile contract
npx hardhat compile

# Deploy contract
py scripts/deploy_with_artifacts.py

# Start Flask server (default port 5000)
py scripts/run_node.py

# Start Flask server (custom port)
py scripts/run_node.py --port 5001
```

# Troubleshooting

# "Failed to connect to Ethereum node"
→ Make sure Hardhat Network is running (Terminal 1)

# "Account has no balance"
→ Use the private key from Hardhat output (account #0 shown above)

# "Contract not deployed"
→ Run `py scripts/deploy_with_artifacts.py` and check `.env` has `CONTRACT_ADDRESS`


→ Use a different port: `py scripts/run_node.py --port 5001`

# Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check the Admin Panel to view the blockchain
- Register users through the web interface
- Start borrowing and returning books!
