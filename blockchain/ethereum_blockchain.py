"""
Ethereum blockchain integration for library lending system
"""
import os
import json
from typing import Dict, Any, Optional, List
from web3 import Web3
try:
    from web3.middleware import ExtraDataToPOAMiddleware as geth_poa_middleware
except ImportError:
    try:
        from web3.middleware import geth_poa_middleware
    except ImportError:
        geth_poa_middleware = None
from eth_account import Account
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class EthereumBlockchain:
    """Ethereum blockchain wrapper for library lending"""
    
    def __init__(self, rpc_url: Optional[str] = None, private_key: Optional[str] = None,
                 contract_address: Optional[str] = None, contract_abi: Optional[List] = None):
        """
        Initialize Ethereum blockchain connection
        
        Args:
            rpc_url: Ethereum RPC URL (defaults to environment variable or localhost)
            private_key: Private key for signing transactions (defaults to environment variable)
            contract_address: Deployed contract address
            contract_abi: Contract ABI (Application Binary Interface)
        """
        # Get configuration from environment or use defaults
        self.rpc_url = rpc_url or os.getenv('ETHEREUM_RPC_URL', 'http://localhost:8545')
        self.private_key = private_key or os.getenv('ETHEREUM_PRIVATE_KEY')
        self.contract_address = contract_address or os.getenv('CONTRACT_ADDRESS')
        
        # Initialize Web3 connection
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        
        # Add POA middleware for networks like Hardhat Network, BSC, Polygon
        if geth_poa_middleware:
            try:
                self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            except:
                pass  # Not a POA network or middleware not needed
        
        # Check connection
        if not self.w3.is_connected():
            raise ConnectionError(f"Failed to connect to Ethereum node at {self.rpc_url}")
        
        # Set up account if private key is provided
        self.account = None
        if self.private_key:
            self.account = Account.from_key(self.private_key)
            self.w3.eth.default_account = self.account.address
        
        # Load contract ABI
        if contract_abi is None:
            contract_abi = self._load_contract_abi()
        
        self.contract_abi = contract_abi
        
        # Initialize contract instance if address and ABI are available
        self.contract = None
        if self.contract_address and self.contract_abi:
            self.contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.contract_address),
                abi=self.contract_abi
            )
    
    def _load_contract_abi(self) -> Optional[List]:
        """Load contract ABI from Hardhat artifacts or fallback to old ABI file"""
        # Try Hardhat artifacts first (preferred)
        artifact_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'artifacts',
            'contracts',
            'LibraryLending.sol',
            'LibraryLending.json'
        )
        
        if os.path.exists(artifact_path):
            try:
                with open(artifact_path, 'r') as f:
                    artifact = json.load(f)
                    return artifact.get('abi')
            except Exception as e:
                print(f"Warning: Could not load ABI from Hardhat artifacts: {e}")
        
        # Fallback to old ABI file
        abi_path = os.path.join(
            os.path.dirname(__file__),
            'contracts',
            'LibraryLending.abi.json'
        )
        
        if os.path.exists(abi_path):
            with open(abi_path, 'r') as f:
                return json.load(f)
        return None
    
    def deploy_contract(self, max_borrow_days: int = 14, max_renewals: int = 2,
                       fine_per_day: int = 1, max_books_per_user: int = 5) -> str:
        """
        Deploy the LibraryLending contract
        
        Args:
            max_borrow_days: Maximum days a book can be borrowed
            max_renewals: Maximum number of renewals allowed
            fine_per_day: Fine amount per day (in wei)
            max_books_per_user: Maximum books a user can borrow simultaneously
            
        Returns:
            Contract address
        """
        if not self.account:
            raise ValueError("Private key required for contract deployment")
        
        # Load contract bytecode
        bytecode_path = os.path.join(
            os.path.dirname(__file__),
            'contracts',
            'LibraryLending.bin'
        )
        
        if not os.path.exists(bytecode_path):
            raise FileNotFoundError("Contract bytecode not found. Please compile the contract first.")
        
        with open(bytecode_path, 'r') as f:
            bytecode_raw = f.read().strip()
        
        # Extract only the bytecode (remove any metadata or extra content)
        # Bytecode should start with 6080604052 (standard Ethereum contract prefix)
        import re
        
        # Remove all whitespace and newlines
        bytecode_raw = re.sub(r'\s+', '', bytecode_raw)
        
        # Look for the contract bytecode (starts with 6080604052)
        if bytecode_raw.startswith('0x'):
            # Remove 0x prefix temporarily for processing
            bytecode_raw = bytecode_raw[2:]
        
        # Find the start of the contract bytecode
        if '6080604052' in bytecode_raw:
            idx = bytecode_raw.find('6080604052')
            bytecode_raw = bytecode_raw[idx:]
        
        # Extract only hex characters (remove any non-hex)
        hex_chars = re.sub(r'[^0-9a-fA-F]', '', bytecode_raw)
        
        # Remove metadata if present (metadata starts with a2646970667358221220)
        # The actual contract bytecode ends before the metadata
        metadata_marker = 'a2646970667358221220'
        if metadata_marker in hex_chars:
            metadata_idx = hex_chars.find(metadata_marker)
            hex_chars = hex_chars[:metadata_idx]
        
        # Ensure it starts with 0x
        bytecode = '0x' + hex_chars
        
        # Load ABI
        abi = self._load_contract_abi()
        if not abi:
            raise FileNotFoundError("Contract ABI not found. Please compile the contract first.")
        
        # Create contract instance
        LibraryLending = self.w3.eth.contract(abi=abi, bytecode=bytecode)
        
        # Build constructor transaction
        constructor = LibraryLending.constructor(
            max_borrow_days,
            max_renewals,
            fine_per_day,
            max_books_per_user
        )
        
        # Get transaction count for nonce (use 'pending' to get latest)
        nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')
        
        # Build transaction
        transaction = constructor.build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': 8000000,  # Increased gas limit for large contract
            'gasPrice': self.w3.eth.gas_price or 20000000000  # 20 gwei default for local networks
        })
        
        # Try to estimate gas first (may fail, but gives us info)
        try:
            estimated_gas = constructor.estimate_gas({'from': self.account.address})
            print(f"Estimated gas: {estimated_gas}")
            transaction['gas'] = int(estimated_gas * 1.2)  # Add 20% buffer
        except Exception as e:
            print(f"Gas estimation failed (this is OK): {e}")
            # Use default gas
        
        # Sign and send transaction
        # Always use raw transaction for better compatibility
        signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
        
        # Send transaction (web3 v7 uses raw_transaction instead of rawTransaction)
        raw_tx = signed_txn.raw_transaction if hasattr(signed_txn, 'raw_transaction') else signed_txn.rawTransaction
        
        # Debug: Print bytecode length being sent
        print(f"Deploying contract with bytecode length: {len(bytecode) - 2} hex chars ({len(bytecode) // 2 - 1} bytes)")
        print(f"Using nonce: {nonce}, Gas: {transaction['gas']}")
        
        tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
        
        # Wait for transaction receipt
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get contract address
        contract_address = tx_receipt.contractAddress
        
        # Update contract instance
        self.contract_address = contract_address
        self.contract = self.w3.eth.contract(
            address=contract_address,
            abi=abi
        )
        
        return contract_address
    
    def borrow_book(self, user_id: str, book_id: str, library_id: str) -> Dict[str, Any]:
        """
        Borrow a book on Ethereum blockchain
        
        Args:
            user_id: User ID
            book_id: Book ID
            library_id: Library ID
            
        Returns:
            Transaction receipt information
        """
        if not self.contract:
            raise ValueError("Contract not initialized. Deploy or set contract address first.")
        
        if not self.account:
            raise ValueError("Private key required for transactions")
        
        # Build transaction
        nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')
        
        # Estimate gas first
        try:
            estimated_gas = self.contract.functions.borrowBook(
                user_id,
                book_id,
                library_id
            ).estimate_gas({'from': self.account.address})
            gas_limit = int(estimated_gas * 1.5)  # Add 50% buffer
        except Exception as e:
            # If estimation fails, use default
            gas_limit = 500000
        
        transaction = self.contract.functions.borrowBook(
            user_id,
            book_id,
            library_id
        ).build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': self.w3.eth.gas_price or 20000000000
        })
        
        # Sign and send transaction
        signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
        raw_tx = signed_txn.raw_transaction if hasattr(signed_txn, 'raw_transaction') else signed_txn.rawTransaction
        tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
        
        # Wait for receipt
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        return {
            'transaction_hash': tx_hash.hex(),
            'block_number': tx_receipt.blockNumber,
            'gas_used': tx_receipt.gasUsed,
            'status': tx_receipt.status
        }
    
    def return_book(self, user_id: str, book_id: str, library_id: str) -> Dict[str, Any]:
        """
        Return a book on Ethereum blockchain
        
        Args:
            user_id: User ID
            book_id: Book ID
            library_id: Library ID
            
        Returns:
            Transaction receipt information
        """
        if not self.contract:
            raise ValueError("Contract not initialized")
        
        if not self.account:
            raise ValueError("Private key required for transactions")
        
        nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')
        
        # Estimate gas first
        try:
            estimated_gas = self.contract.functions.returnBook(
                user_id,
                book_id,
                library_id
            ).estimate_gas({'from': self.account.address})
            gas_limit = int(estimated_gas * 1.5)  # Add 50% buffer
        except Exception as e:
            # If estimation fails, use default
            gas_limit = 500000
        
        transaction = self.contract.functions.returnBook(
            user_id,
            book_id,
            library_id
        ).build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': self.w3.eth.gas_price or 20000000000
        })
        
        signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
        raw_tx = signed_txn.raw_transaction if hasattr(signed_txn, 'raw_transaction') else signed_txn.rawTransaction
        tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        return {
            'transaction_hash': tx_hash.hex(),
            'block_number': tx_receipt.blockNumber,
            'gas_used': tx_receipt.gasUsed,
            'status': tx_receipt.status
        }
    
    def renew_book(self, user_id: str, book_id: str, library_id: str) -> Dict[str, Any]:
        """
        Renew a book on Ethereum blockchain
        
        Args:
            user_id: User ID
            book_id: Book ID
            library_id: Library ID
            
        Returns:
            Transaction receipt information
        """
        if not self.contract:
            raise ValueError("Contract not initialized")
        
        if not self.account:
            raise ValueError("Private key required for transactions")
        
        nonce = self.w3.eth.get_transaction_count(self.account.address, 'pending')
        
        # Estimate gas first
        try:
            estimated_gas = self.contract.functions.renewBook(
                user_id,
                book_id,
                library_id
            ).estimate_gas({'from': self.account.address})
            gas_limit = int(estimated_gas * 1.5)  # Add 50% buffer
        except Exception as e:
            # If estimation fails, use default
            gas_limit = 500000
        
        transaction = self.contract.functions.renewBook(
            user_id,
            book_id,
            library_id
        ).build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': self.w3.eth.gas_price or 20000000000
        })
        
        signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
        raw_tx = signed_txn.raw_transaction if hasattr(signed_txn, 'raw_transaction') else signed_txn.rawTransaction
        tx_hash = self.w3.eth.send_raw_transaction(raw_tx)
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        return {
            'transaction_hash': tx_hash.hex(),
            'block_number': tx_receipt.blockNumber,
            'gas_used': tx_receipt.gasUsed,
            'status': tx_receipt.status
        }
    
    def get_book_history(self, book_id: str) -> List[Dict[str, Any]]:
        """
        Get transaction history for a book
        
        Args:
            book_id: Book ID
            
        Returns:
            List of transaction dictionaries
        """
        if not self.contract:
            raise ValueError("Contract not initialized")
        
        # Call view function (no gas needed)
        transactions = self.contract.functions.getBookHistory(book_id).call()
        
        # Convert to list of dictionaries
        history = []
        for tx in transactions:
            history.append({
                'transaction_type': ['Borrow', 'Return', 'Renew', 'Fine'][tx[0]],
                'user_id': tx[1],
                'book_id': tx[2],
                'library_id': tx[3],
                'timestamp': tx[4],
                'due_date': tx[5],
                'fine_amount': tx[6],
                'block_number': tx[7]
            })
        
        return history
    
    def get_book_borrowing(self, book_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current borrowing information for a book
        
        Args:
            book_id: Book ID
            
        Returns:
            Borrowing information or None if not borrowed
        """
        if not self.contract:
            raise ValueError("Contract not initialized")
        
        borrowing = self.contract.functions.getBookBorrowing(book_id).call()
        
        if not borrowing[5]:  # isActive
            return None
        
        return {
            'user_id': borrowing[0],
            'library_id': borrowing[1],
            'borrow_timestamp': borrowing[2],
            'due_date': borrowing[3],
            'renewal_count': borrowing[4],
            'is_active': borrowing[5]
        }
    
    def get_user_borrow_count(self, user_id: str) -> int:
        """
        Get count of active borrowings for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Number of active borrowings
        """
        if not self.contract:
            raise ValueError("Contract not initialized")
        
        return self.contract.functions.getUserBorrowCount(user_id).call()
    
    def get_chain_id(self) -> int:
        """Get the chain ID of the connected network"""
        return self.w3.eth.chain_id
    
    def get_latest_block(self) -> int:
        """Get the latest block number"""
        return self.w3.eth.block_number
    
    def get_account_balance(self, address: Optional[str] = None) -> int:
        """
        Get account balance in wei
        
        Args:
            address: Account address (defaults to contract owner)
            
        Returns:
            Balance in wei
        """
        if address is None:
            if self.account:
                address = self.account.address
            else:
                raise ValueError("No account address provided")
        
        return self.w3.eth.get_balance(Web3.to_checksum_address(address))
    
    def is_connected(self) -> bool:
        """Check if connected to Ethereum node"""
        return self.w3.is_connected()
    
    def can_borrow(self, user_id: str, book_id: str) -> tuple[bool, str]:
        """
        Check if a user can borrow a book (without making a transaction)
        
        Args:
            user_id: User ID
            book_id: Book ID
            
        Returns:
            Tuple of (can_borrow: bool, reason: str)
        """
        if not self.contract:
            return False, "Contract not initialized"
        
        try:
            # Check user borrow count
            borrow_count = self.get_user_borrow_count(user_id)
            max_books = self.contract.functions.maxBooksPerUser().call()
            
            if borrow_count >= max_books:
                return False, f"User has reached maximum borrowing limit ({max_books})"
            
            # Check if book is available
            borrowing = self.get_book_borrowing(book_id)
            if borrowing:
                if borrowing['user_id'] == user_id:
                    return False, "User already has this book borrowed"
                else:
                    return False, "Book is currently borrowed by another user"
            
            return True, "Borrow allowed"
        except Exception as e:
            return False, f"Error checking borrow status: {str(e)}"
    
    def can_return(self, user_id: str, book_id: str) -> tuple[bool, str]:
        """
        Check if a user can return a book
        
        Args:
            user_id: User ID
            book_id: Book ID
            
        Returns:
            Tuple of (can_return: bool, reason: str)
        """
        if not self.contract:
            return False, "Contract not initialized"
        
        try:
            borrowing = self.get_book_borrowing(book_id)
            if not borrowing:
                return False, "Book is not currently borrowed"
            
            if borrowing['user_id'] != user_id:
                return False, "Book is not borrowed by this user"
            
            return True, "Return allowed"
        except Exception as e:
            return False, f"Error checking return status: {str(e)}"
    
    def can_renew(self, user_id: str, book_id: str) -> tuple[bool, str]:
        """
        Check if a user can renew a book
        
        Args:
            user_id: User ID
            book_id: Book ID
            
        Returns:
            Tuple of (can_renew: bool, reason: str)
        """
        if not self.contract:
            return False, "Contract not initialized"
        
        try:
            borrowing = self.get_book_borrowing(book_id)
            if not borrowing:
                return False, "Book is not currently borrowed"
            
            if borrowing['user_id'] != user_id:
                return False, "Book is not borrowed by this user"
            
            max_renewals = self.contract.functions.maxRenewals().call()
            if borrowing['renewal_count'] >= max_renewals:
                return False, f"Maximum renewals ({max_renewals}) already used"
            
            return True, "Renewal allowed"
        except Exception as e:
            return False, f"Error checking renewal status: {str(e)}"
    
    def get_all_transactions(self) -> List[Dict[str, Any]]:
        """
        Get all transactions from the contract (by reading events)
        Note: This reads from events, so it requires events to be indexed properly
        
        Returns:
            List of all transaction dictionaries
        """
        if not self.contract:
            return []
        
        try:
            # Get total transaction count
            total_txs = self.contract.functions.getTotalTransactions().call()
            
            # Get all transactions
            all_transactions = []
            for i in range(total_txs):
                try:
                    tx = self.contract.functions.getTransaction(i).call()
                    all_transactions.append({
                        'transaction_type': ['Borrow', 'Return', 'Renew', 'Fine'][tx[0]],
                        'user_id': tx[1],
                        'book_id': tx[2],
                        'library_id': tx[3],
                        'timestamp': tx[4],
                        'due_date': tx[5],
                        'fine_amount': tx[6],
                        'block_number': tx[7]
                    })
                except:
                    continue
            
            return all_transactions
        except Exception as e:
            # If getTotalTransactions doesn't exist, return empty list
            return []
    
    def get_user_status(self, user_id: str) -> Dict[str, Any]:
        """
        Get user's borrowing status (similar to custom blockchain's get_balance)
        
        Args:
            user_id: User ID
            
        Returns:
            Dictionary with active borrowings and total fines
        """
        if not self.contract:
            return {"active_borrowings": [], "total_fines": 0.0}
        
        try:
            # First, get all transactions to find which books were borrowed by this user
            all_transactions = self.get_all_transactions()
            
            # Track which books are currently borrowed (not returned)
            borrowed_books = set()
            total_fines = 0.0
            
            # Process transactions in chronological order
            for tx in all_transactions:
                if tx['user_id'] != user_id:
                    continue
                
                book_id = tx['book_id']
                tx_type = tx['transaction_type'].lower()
                
                if tx_type == 'borrow':
                    borrowed_books.add(book_id)
                elif tx_type == 'return':
                    borrowed_books.discard(book_id)
                elif tx_type == 'fine':
                    total_fines += tx.get('fine_amount', 0) / 1e18  # Convert from wei to ETH
            
            # Now get current borrowing state directly from contract for accurate timestamps
            active_borrowings = []
            for book_id in borrowed_books:
                try:
                    borrowing_info = self.get_book_borrowing(book_id)
                    if borrowing_info and borrowing_info.get('user_id') == user_id:
                        # Use contract data which has accurate timestamps
                        borrow_timestamp = borrowing_info.get('borrow_timestamp', 0)
                        due_date = borrowing_info.get('due_date', 0)
                        
                        active_borrowings.append({
                            'book_id': book_id,
                            'library_id': borrowing_info.get('library_id', 'N/A'),
                            'borrow_timestamp': borrow_timestamp,
                            'borrow_date': borrow_timestamp,  # Alias for frontend compatibility
                            'due_date': due_date
                        })
                except Exception as e:
                    # If we can't get contract data, fall back to transaction data
                    # Find the most recent borrow transaction for this book
                    for tx in reversed(all_transactions):
                        if (tx.get('user_id') == user_id and 
                            tx.get('book_id') == book_id and 
                            tx.get('transaction_type', '').lower() == 'borrow'):
                            active_borrowings.append({
                                'book_id': book_id,
                                'library_id': tx.get('library_id', 'N/A'),
                                'borrow_timestamp': tx.get('timestamp', 0),
                                'borrow_date': tx.get('timestamp', 0),
                                'due_date': tx.get('due_date', 0)
                            })
                            break
            
            return {
                "active_borrowings": active_borrowings,
                "total_fines": total_fines
            }
        except Exception as e:
            import traceback
            print(f"Error in get_user_status: {e}")
            print(traceback.format_exc())
            return {"active_borrowings": [], "total_fines": 0.0}
    
    def _load_books_from_csv(self) -> Dict[str, Dict[str, Any]]:
        """
        Load books from books.csv file
        
        Returns:
            Dictionary mapping book_id to book information
        """
        import csv
        books = {}
        
        # Try to find books.csv in various locations
        possible_paths = [
            "books.csv",
            os.path.join(os.path.dirname(os.path.dirname(__file__)), "books.csv"),
            os.path.join(os.path.dirname(__file__), "..", "books.csv")
        ]
        
        actual_path = None
        for path in possible_paths:
            if os.path.exists(path):
                actual_path = path
                break
        
        if not actual_path:
            return books
        
        try:
            with open(actual_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    book_id = row.get('bookID', '').strip()
                    if book_id:
                        books[book_id] = {
                            "book_id": book_id,
                            "title": row.get('title', '').strip() or 'N/A',
                            "authors": row.get('authors', '').strip() or 'N/A',
                            "average_rating": row.get('average_rating', '').strip() or '0',
                            "isbn": row.get('isbn', '').strip() or 'N/A',
                            "isbn13": row.get('isbn13', '').strip() or 'N/A',
                            "language_code": row.get('language_code', '').strip() or 'N/A',
                            "num_pages": row.get('num_pages', '').strip() or '0',
                            "ratings_count": row.get('ratings_count', '').strip() or '0',
                            "text_reviews_count": row.get('text_reviews_count', '').strip() or '0',
                            "publication_date": row.get('publication_date', '').strip() or 'N/A',
                            "publisher": row.get('publisher', '').strip() or 'N/A'
                        }
        except Exception as e:
            print(f"Error loading books.csv: {e}")
        
        return books
    
    def _normalize_book_id(self, book_id: str) -> str:
        """
        Normalize book ID to match CSV format (bookID is numeric)
        
        Args:
            book_id: Book ID from transaction
            
        Returns:
            Normalized book ID (numeric string)
        """
        book_id = str(book_id).strip().upper()
        if book_id.startswith("BOOK"):
            book_id = book_id[4:].lstrip('0') or '0'
        else:
            book_id = book_id.lstrip('0') or '0'
        return book_id
    
    def get_available_books(self) -> Dict[str, Any]:
        """
        Get all available books (books that are not currently borrowed)
        Uses books.csv as the source of all books
        
        Returns:
            Dictionary with available books and their information
        """
        if not self.contract:
            return {"available_books": [], "total_available": 0, "total_books": 0}
        
        # Load all books from CSV
        all_books_csv = self._load_books_from_csv()
        
        # Track borrowed books from blockchain
        borrowed_books = set()
        book_locations = {}
        
        # Get all transactions to determine which books are borrowed
        all_transactions = self.get_all_transactions()
        
        for tx in all_transactions:
            book_id = tx['book_id']
            
            # Skip system/genesis transactions
            if book_id in ["genesis"] or tx['user_id'] == "system":
                continue
            
            # Normalize book_id to match CSV format
            normalized_id = self._normalize_book_id(book_id)
            tx_type = tx['transaction_type'].lower()
            
            # Update book status based on transaction type
            if tx_type == 'borrow':
                borrowed_books.add(normalized_id)
                book_locations[normalized_id] = tx['library_id']
            elif tx_type == 'return':
                borrowed_books.discard(normalized_id)
                book_locations[normalized_id] = tx['library_id']
            elif tx_type == 'renew':
                book_locations[normalized_id] = tx['library_id']
        
        # Filter to get only available books
        available_books = []
        for book_id, book_info in all_books_csv.items():
            if book_id not in borrowed_books:
                available_book = {
                    **book_info,
                    "library_id": book_locations.get(book_id, "library1"),
                    "status": "available"
                }
                available_books.append(available_book)
        
        return {
            "available_books": available_books,
            "total_available": len(available_books),
            "total_books": len(all_books_csv),
            "borrowed_count": len(borrowed_books)
        }

