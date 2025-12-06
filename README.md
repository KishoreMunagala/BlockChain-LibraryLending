# Library Blockchain System

A decentralized library management system built on Ethereum blockchain, allowing users to borrow, return, and renew books with transparent transaction history and automated fine management.

# Features

- Blockchain-Based Transactions: All book borrowings, returns, and renewals are recorded on Ethereum blockchain
- User Management: User registration and authentication system with role-based access (Admin/User)
- Book Management: Browse available books and manage borrowing history
- Fine Management: Automated fine calculation for overdue books
- Multi-Library Support: Support for multiple library branches
- Admin Dashboard: Complete admin panel for managing the system and viewing blockchain
- Transaction History: View complete transaction history for books and users
- Real-time Updates: All transactions are immediately recorded on the blockchain

# Prerequisites

Before running this application, ensure you have the following installed:

# Required Software

1. Python 3.8 or higher
   - Download from [python.org](https://www.python.org/downloads/)
   - Verify installation: `py --version` or `python --version`

2. Node.js 16+ and npm
   - Download from [nodejs.org](https://nodejs.org/)
   - Verify installation: `node --version` and `npm --version`

# Ethereum Development Environment

This project uses *Hardhat Network* - a local Ethereum development environment that's built into the project.

# Installation

# Step 1: Install Python Dependencies

```bash
# Navigate to the project directory
cd LibraryLending

# Install Python packages
py -m pip install -r requirements.txt
```

Note: On Windows, use `py -m pip` instead of `pip` to ensure you're using the correct Python installation.

# Step 2: Install Node.js Dependencies

```bash
# Install Hardhat and related packages
npm install
```

This will install:
- Hardhat (Ethereum development environment)
- Ethers.js (Ethereum library)
- Hardhat Ethers plugin

# Step 3: Configure Environment Variables

1. Create a `.env` file in the project root directory (copy from `.env.example` )

2. Add the following configuration:

```env
# Ethereum Configuration
ETHEREUM_RPC_URL=http://localhost:8545
ETHEREUM_PRIVATE_KEY=your_private_key_here
CONTRACT_ADDRESS=

# Network configuration
ETHEREUM_NETWORK=local
```

Important: 
- For Hardhat Network, use `http://localhost:8545` (default)
- The `CONTRACT_ADDRESS` will be automatically updated after contract deployment

# Step 4: Get a Private Key

1. Start Hardhat Network (see Step 1 in "Running the Application")
2. Copy one of the private keys from the output (they start with `0x`)
3. Update `ETHEREUM_PRIVATE_KEY` in your `.env` file

Security Warning: Never share your private key or commit it to version control!

# Running the Application

# Step 1: Start Hardhat Network

Open a **terminal** and run:

```bash
npx hardhat node
```

This will:
- Start a local Ethereum node on `http://localhost:8545`
- Display 20 test accounts with 10,000 ETH each
- Show their private keys (use one for your `.env` file)

*Keep this terminal open* - the node must be running while using the application.

# Step 2: Compile the Smart Contract

Open a *new terminal* and run:

```bash
npx hardhat compile
```

This compiles the Solidity contract and generates the ABI and bytecode files in the `artifacts/` folder.

# Step 3: Deploy the Smart Contract

In the same terminal (or a new one):

```bash
py scripts/deploy_with_artifacts.py
```

Important: After deployment, the contract address will be automatically saved to your `.env` file.

# Step 4: Start the Flask Server

Open a new terminal (keep Hardhat Network running) and run:

```bash
# Default port (5000)
py scripts/run_node.py

# Or specify a custom port
py scripts/run_node.py --port 5001

# With debug mode
py scripts/run_node.py --port 5000 --debug
```

The server will start and display:
- Session isolation configuration
- API endpoints
- GUI URL (usually `http://localhost:5000`)

# Step 5: Access the Application

1. Open your web browser
2. Navigate to `http://localhost:5000` (or the port you specified)
3. You'll be redirected to the login page

# First-Time Setup

# Create Admin Account

The admin account must be created manually. You can use Python:

```python
from database.database import get_db

db = get_db("library_users.db")

# Create admin user
db.create_user(
    user_id="1",
    name="Admin User",
    email="admin@library.com",
    phone="1234567890",
    status="active"
)

# Create admin login credentials
db.create_login_credential(
    username="admin",
    password="admin123",  # Change this!
    user_id="1",
    role="admin"
)
```

# Create User Accounts

Users can sign up through the web interface:
1. Go to the login page
2. Click "Sign up here"
3. Fill in the registration form
4. Submit to create account

# Running on Multiple Ports

You can run multiple instances of the application on different ports simultaneously:

Terminal 1:
```bash
py scripts/run_node.py --port 5000
```

Terminal 2:
```bash
py scripts/run_node.py --port 5001
```

Terminal 3:
```bash
py scripts/run_node.py --port 5002
```

Each instance will:
- Have isolated sessions (no cross-port conflicts)
- Share the same Ethereum blockchain
- Work independently

Access each instance via:
- `http://localhost:5000`
- `http://localhost:5001`
- `http://localhost:5002`

The frontend automatically detects the port from the URL.

## Usage Guide

### For Users

1. Login: Use your username and password
2. Browse Books: Click "Available Books" to see all available books
3. Borrow Book: 
   - Go to "Borrow Book" section
   - Enter Book ID and Library ID
   - Click "Borrow"
4. Return Book:
   - Go to "Return Book" section
   - Enter Book ID
   - Click "Return"
5. View History: Check "My Borrowing History" on the dashboard

# For Admins

1. Login: Use admin credentials
2. View Blockchain: Click "Admin Panel" → "View Full Chain"
3. Validate Chain: Click "Validate Chain" to verify blockchain integrity
4. Process Fines: Click "Process Fines" to calculate overdue fines
5. Manage Users: View and manage user accounts
6. View Statistics: Check transaction statistics and system health

# Project Structure

```
LibraryLending/
├── api/
│   └── app.py                 # Flask API server
├── blockchain/
│   ├── contracts/
│   │   ├── LibraryLending.sol # Smart contract source
│   │   └── LibraryLending.abi.json # Contract ABI (fallback)
│   ├── ethereum_blockchain.py # Ethereum integration
│   └── ethereum_config.py     # Configuration management
├── database/
│   ├── database.py           # Database operations
│   └── models.py             # Data models
├── scripts/
│   ├── run_node.py           # Server startup script
│   ├── deploy_with_artifacts.py # Contract deployment
│   ├── deploy.js             # Hardhat deployment script
│   ├── init_database.py      # Database initialization
│   └── init_libraries.py     # Library initialization
├── static/
│   ├── index.html            # Main application page
│   ├── login.html            # Login page
│   ├── app.js                # Frontend JavaScript
│   └── style.css             # Stylesheet
├── .env                      # Environment variables (create this)
├── .env.example              # Environment template
├── .gitignore                # Git ignore rules
├── hardhat.config.js         # Hardhat configuration
├── package.json              # Node.js dependencies
├── package-lock.json         # Dependency lock file
├── requirements.txt          # Python dependencies
├── books.csv                 # Book catalog data
├── library_users.db          # SQLite database (generated)
└── README.md                 # This file
```

# API Endpoints

# Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/status` - Check authentication status
- `POST /api/auth/register` - Register new login credentials

# User Operations
- `POST /api/user/register` - Register new user
- `POST /api/user/borrow` - Borrow a book
- `POST /api/user/return` - Return a book
- `POST /api/user/renew` - Renew a book
- `GET /api/user/status/<user_id>` - Get user status
- `GET /api/user/book-history/<book_id>` - Get book transaction history

# Admin Operations
- `GET /api/admin/chain` - Get full blockchain
- `GET /api/admin/validate` - Validate blockchain
- `GET /api/admin/stats` - Get statistics
- `GET /api/admin/pending-transactions` - Get pending transactions
- `POST /api/admin/mine` - Mine a block (no-op for Ethereum)
- `POST /api/admin/process-fines` - Process fines (no-op for Ethereum)

# Books
- `GET /api/books/available` - Get available books

