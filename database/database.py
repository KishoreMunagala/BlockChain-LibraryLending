"""
Database connection and operations for Library Blockchain System
"""
import sqlite3
import os
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from .models import User


class Database:
    """SQLite database handler for user information"""
    
    def __init__(self, db_path: str = "library_users.db"):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self._ensure_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
        return self.conn
    
    def _ensure_database(self):
        """Create database and tables if they don't exist"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                registration_date TEXT,
                status TEXT DEFAULT 'active',
                total_books_borrowed INTEGER DEFAULT 0,
                total_fines_paid REAL DEFAULT 0.0,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create login_credentials table for user logins
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS login_credentials (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                user_id TEXT,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        
        # Create user_borrowings table (for active borrowings tracking)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_borrowings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                book_id TEXT NOT NULL,
                library_id TEXT NOT NULL,
                borrow_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                return_date TEXT,
                fine_amount REAL DEFAULT 0.0,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                UNIQUE(user_id, book_id, borrow_date)
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_borrowings_user_id 
            ON user_borrowings(user_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_borrowings_book_id 
            ON user_borrowings(book_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_status 
            ON users(status)
        """)
        
        # Create transaction_history table to persist blockchain transactions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_hash TEXT,
                transaction_type TEXT NOT NULL,
                user_id TEXT NOT NULL,
                book_id TEXT NOT NULL,
                library_id TEXT,
                timestamp INTEGER NOT NULL,
                block_number INTEGER,
                fine_amount REAL DEFAULT 0.0,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(transaction_hash) ON CONFLICT IGNORE
            )
        """)
        
        # Create indexes for transaction_history
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transaction_history_user_id 
            ON transaction_history(user_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transaction_history_book_id 
            ON transaction_history(book_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transaction_history_timestamp 
            ON transaction_history(timestamp)
        """)
        
        conn.commit()
    
    def create_user(self, user: User) -> bool:
        """
        Create a new user
        
        Args:
            user: User object to create
            
        Returns:
            True if successful
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        registration_date = user.registration_date
        if registration_date is None:
            registration_date = datetime.now()
        
        try:
            cursor.execute("""
                INSERT INTO users (
                    user_id, name, email, phone, registration_date, 
                    status, total_books_borrowed, total_fines_paid, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user.user_id,
                user.name,
                user.email,
                user.phone,
                registration_date.isoformat() if isinstance(registration_date, datetime) else registration_date,
                user.status,
                user.total_books_borrowed,
                user.total_fines_paid,
                user.notes
            ))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # User already exists
    
    def get_user(self, user_id: str) -> Optional[User]:
        """
        Get user by ID
        
        Args:
            user_id: User ID to retrieve
            
        Returns:
            User object or None if not found
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return self._row_to_user(row)
    
    def get_all_users(self, status: Optional[str] = None) -> List[User]:
        """
        Get all users, optionally filtered by status
        
        Args:
            status: Optional status filter (active, suspended, inactive)
            
        Returns:
            List of User objects
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if status:
            cursor.execute("SELECT * FROM users WHERE status = ? ORDER BY name", (status,))
        else:
            cursor.execute("SELECT * FROM users ORDER BY name")
        
        rows = cursor.fetchall()
        return [self._row_to_user(row) for row in rows]
    
    def update_user(self, user_id: str, **kwargs) -> bool:
        """
        Update user information
        
        Args:
            user_id: User ID to update
            **kwargs: Fields to update (name, email, phone, status, notes, etc.)
            
        Returns:
            True if successful
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Build update query dynamically
        allowed_fields = ['name', 'email', 'phone', 'status', 'notes', 
                         'total_books_borrowed', 'total_fines_paid']
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)
        
        if not updates:
            return False
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(user_id)
        
        query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
        cursor.execute(query, values)
        conn.commit()
        
        return cursor.rowcount > 0
    
    def delete_user(self, user_id: str) -> bool:
        """
        Delete a user (soft delete by setting status to inactive)
        
        Args:
            user_id: User ID to delete
            
        Returns:
            True if successful
        """
        return self.update_user(user_id, status="inactive")
    
    def delete_all_users(self) -> int:
        """
        Delete all users from the database (hard delete)
        Also deletes associated login credentials and borrowings
        
        Returns:
            Number of users deleted
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get count before deletion
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            
            # Delete user borrowings first (foreign key constraint)
            cursor.execute("DELETE FROM user_borrowings")
            
            # Delete login credentials
            cursor.execute("DELETE FROM login_credentials")
            
            # Delete users
            cursor.execute("DELETE FROM users")
            
            conn.commit()
            return count
        except Exception as e:
            conn.rollback()
            print(f"Error deleting users: {e}")
            return 0
    
    def get_users_with_active_borrowings(self) -> List[str]:
        """
        Get list of user_ids who have active (unreturned) borrowings
        
        Returns:
            List of user_ids with active borrowings
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT DISTINCT user_id 
            FROM user_borrowings 
            WHERE return_date IS NULL
        """)
        
        rows = cursor.fetchall()
        return [row[0] for row in rows]
    
    def delete_users_with_active_borrowings(self) -> int:
        """
        Delete all users who have active borrowings
        
        Returns:
            Number of users deleted
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get user IDs with active borrowings
            user_ids = self.get_users_with_active_borrowings()
            
            if not user_ids:
                return 0
            
            count = len(user_ids)
            
            # Delete user borrowings first
            placeholders = ','.join('?' * len(user_ids))
            cursor.execute(f"DELETE FROM user_borrowings WHERE user_id IN ({placeholders})", user_ids)
            
            # Delete login credentials
            cursor.execute(f"DELETE FROM login_credentials WHERE user_id IN ({placeholders})", user_ids)
            
            # Delete users
            cursor.execute(f"DELETE FROM users WHERE user_id IN ({placeholders})", user_ids)
            
            conn.commit()
            return count
        except Exception as e:
            conn.rollback()
            print(f"Error deleting users with active borrowings: {e}")
            return 0
    
    def delete_test_users(self, pattern: str = "TEST%") -> int:
        """
        Delete users matching a test pattern (e.g., user_id starting with "TEST" or "test")
        Case-insensitive matching
        
        Args:
            pattern: SQL LIKE pattern for user_id (default: "TEST%")
            
        Returns:
            Number of users deleted
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get user IDs matching pattern (case-insensitive)
            # SQLite LIKE is case-insensitive by default for ASCII, but we'll use UPPER for safety
            cursor.execute("SELECT user_id FROM users WHERE UPPER(user_id) LIKE UPPER(?)", (pattern,))
            user_ids = [row[0] for row in cursor.fetchall()]
            
            if not user_ids:
                return 0
            
            count = len(user_ids)
            
            # Delete user borrowings first
            placeholders = ','.join('?' * len(user_ids))
            cursor.execute(f"DELETE FROM user_borrowings WHERE user_id IN ({placeholders})", user_ids)
            
            # Delete login credentials
            cursor.execute(f"DELETE FROM login_credentials WHERE user_id IN ({placeholders})", user_ids)
            
            # Delete users
            cursor.execute(f"DELETE FROM users WHERE user_id IN ({placeholders})", user_ids)
            
            conn.commit()
            return count
        except Exception as e:
            conn.rollback()
            print(f"Error deleting test users: {e}")
            return 0
    
    def add_borrowing(self, user_id: str, book_id: str, library_id: str, 
                     borrow_date: datetime, due_date: datetime) -> bool:
        """
        Record a book borrowing
        
        Args:
            user_id: User ID
            book_id: Book ID
            library_id: Library ID
            borrow_date: Borrow date
            due_date: Due date
            
        Returns:
            True if successful
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO user_borrowings (
                    user_id, book_id, library_id, borrow_date, due_date
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                user_id,
                book_id,
                library_id,
                borrow_date.isoformat() if isinstance(borrow_date, datetime) else borrow_date,
                due_date.isoformat() if isinstance(due_date, datetime) else due_date
            ))
            
            # Update user's total books borrowed
            cursor.execute("""
                UPDATE users 
                SET total_books_borrowed = total_books_borrowed + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (user_id,))
            
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def return_borrowing(self, user_id: str, book_id: str, 
                        return_date: datetime, fine_amount: float = 0.0) -> bool:
        """
        Record a book return
        
        Args:
            user_id: User ID
            book_id: Book ID
            return_date: Return date
            fine_amount: Fine amount if any
            
        Returns:
            True if successful
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE user_borrowings 
            SET return_date = ?, fine_amount = ?
            WHERE user_id = ? AND book_id = ? AND return_date IS NULL
        """, (
            return_date.isoformat() if isinstance(return_date, datetime) else return_date,
            fine_amount,
            user_id,
            book_id
        ))
        
        if fine_amount > 0:
            cursor.execute("""
                UPDATE users 
                SET total_fines_paid = total_fines_paid + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (fine_amount, user_id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def get_user_borrowings(self, user_id: str, active_only: bool = False) -> List[Dict[str, Any]]:
        """
        Get user's borrowing history
        
        Args:
            user_id: User ID
            active_only: If True, only return active (not returned) borrowings
            
        Returns:
            List of borrowing records
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute("""
                SELECT * FROM user_borrowings 
                WHERE user_id = ? AND return_date IS NULL
                ORDER BY borrow_date DESC
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT * FROM user_borrowings 
                WHERE user_id = ?
                ORDER BY borrow_date DESC
            """, (user_id,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_user_status(self, user_id: str) -> Dict[str, Any]:
        """
        Get comprehensive user status including database info and blockchain data
        
        Args:
            user_id: User ID
            
        Returns:
            Dictionary with user status information
        """
        user = self.get_user(user_id)
        active_borrowings = self.get_user_borrowings(user_id, active_only=True)
        
        result = {
            "user_id": user_id,
            "user_exists": user is not None,
            "active_borrowings": [],
            "total_fines_paid": 0.0,
            "total_books_borrowed": 0
        }
        
        if user:
            result.update({
                "name": user.name,
                "email": user.email,
                "phone": user.phone,
                "status": user.status,
                "registration_date": user.registration_date.isoformat() if user.registration_date else None,
                "total_books_borrowed": user.total_books_borrowed,
                "total_fines_paid": user.total_fines_paid,
                "notes": user.notes
            })
        
        # Add active borrowings
        for borrowing in active_borrowings:
            result["active_borrowings"].append({
                "book_id": borrowing["book_id"],
                "library_id": borrowing["library_id"],
                "borrow_date": borrowing["borrow_date"],
                "due_date": borrowing["due_date"]
            })
        
        return result
    
    def _row_to_user(self, row: sqlite3.Row) -> User:
        """Convert database row to User object"""
        registration_date = None
        if row["registration_date"]:
            registration_date = datetime.fromisoformat(row["registration_date"])
        
        return User(
            user_id=row["user_id"],
            name=row["name"],
            email=row["email"],
            phone=row["phone"],
            registration_date=registration_date,
            status=row["status"],
            total_books_borrowed=row["total_books_borrowed"],
            total_fines_paid=row["total_fines_paid"],
            notes=row["notes"]
        )
    
    def create_login_credential(self, username: str, password: str, user_id: Optional[str] = None, role: str = 'user') -> bool:
        """Create login credentials"""
        try:
            import hashlib
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Hash password
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            cursor.execute("""
                INSERT INTO login_credentials (username, password_hash, user_id, role)
                VALUES (?, ?, ?, ?)
            """, (username, password_hash, user_id, role))
            
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def verify_login(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Verify login credentials"""
        try:
            import hashlib
            conn = self._get_connection()
            cursor = conn.cursor()
            
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            cursor.execute("""
                SELECT username, user_id, role
                FROM login_credentials
                WHERE username = ? AND password_hash = ?
            """, (username, password_hash))
            
            row = cursor.fetchone()
            if row:
                return {
                    "username": row[0],
                    "user_id": row[1],
                    "role": row[2]
                }
            return None
        except Exception as e:
            print(f"Error verifying login: {e}")
            return None
    
    def get_login_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get login credentials by username"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT username, user_id, role
                FROM login_credentials
                WHERE username = ?
            """, (username,))
            
            row = cursor.fetchone()
            if row:
                return {
                    "username": row[0],
                    "user_id": row[1],
                    "role": row[2]
                }
            return None
        except Exception as e:
            print(f"Error getting login: {e}")
            return None
    
    def save_transaction(self, transaction_data: Dict[str, Any]) -> bool:
        """
        Save a blockchain transaction to the database for persistence
        
        Args:
            transaction_data: Dictionary containing transaction information
                - transaction_hash: Transaction hash (optional)
                - transaction_type: Type of transaction (borrow, return, renew)
                - user_id: User ID
                - book_id: Book ID
                - library_id: Library ID (optional)
                - timestamp: Unix timestamp
                - block_number: Block number (optional)
                - fine_amount: Fine amount (optional)
                - metadata: Additional metadata as JSON string (optional)
        
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR IGNORE INTO transaction_history 
                (transaction_hash, transaction_type, user_id, book_id, library_id, 
                 timestamp, block_number, fine_amount, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                transaction_data.get('transaction_hash'),
                transaction_data.get('transaction_type'),
                transaction_data.get('user_id'),
                transaction_data.get('book_id'),
                transaction_data.get('library_id'),
                transaction_data.get('timestamp'),
                transaction_data.get('block_number'),
                transaction_data.get('fine_amount', 0.0),
                json.dumps(transaction_data.get('metadata', {})) if transaction_data.get('metadata') else None
            ))
            
            conn.commit()
            return True
        except Exception as e:
            print(f"Error saving transaction to database: {e}")
            return False
    
    def get_all_transactions(self, user_id: Optional[str] = None, book_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all transactions from database
        
        Args:
            user_id: Filter by user ID (optional)
            book_id: Filter by book ID (optional)
        
        Returns:
            List of transaction dictionaries
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM transaction_history WHERE 1=1"
            params = []
            
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            
            if book_id:
                query += " AND book_id = ?"
                params.append(book_id)
            
            query += " ORDER BY timestamp DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            transactions = []
            for row in rows:
                transaction = {
                    'transaction_hash': row['transaction_hash'],
                    'transaction_type': row['transaction_type'],
                    'user_id': row['user_id'],
                    'book_id': row['book_id'],
                    'library_id': row['library_id'],
                    'timestamp': row['timestamp'],
                    'block_number': row['block_number'],
                    'fine_amount': row['fine_amount'] or 0.0,
                    'metadata': json.loads(row['metadata']) if row['metadata'] else {}
                }
                transactions.append(transaction)
            
            return transactions
        except Exception as e:
            print(f"Error getting transactions from database: {e}")
            return []
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None


# Global database instance
_db_instance: Optional[Database] = None


def get_db(db_path: str = "library_users.db") -> Database:
    """
    Get global database instance (singleton pattern)
    
    Args:
        db_path: Path to database file
        
    Returns:
        Database instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = Database(db_path)
    return _db_instance

