"""
Initialize the user database
Creates the database and tables if they don't exist
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.database import Database, get_db
from database.models import User
from datetime import datetime

def init_database():
    """Initialize the database"""
    print("=" * 60)
    print("Initializing Library User Database")
    print("=" * 60)
    
    # Initialize database (creates tables if they don't exist)
    db = get_db("library_users.db")
    
    print("\n[OK] Database initialized successfully!")
    print(f"[OK] Database file: library_users.db")
    print("\nDatabase tables created:")
    print("  - users (user information)")
    print("  - user_borrowings (borrowing history)")
    
    # Optionally create some sample users
    print("\n" + "=" * 60)
    create_samples = input("Create sample users? (y/n): ").lower().strip()
    
    if create_samples == 'y':
        sample_users = [
            User(
                user_id="USER0001",
                name="John Doe",
                email="john.doe@example.com",
                phone="555-0101",
                registration_date=datetime.now(),
                status="active"
            ),
            User(
                user_id="USER0002",
                name="Jane Smith",
                email="jane.smith@example.com",
                phone="555-0102",
                registration_date=datetime.now(),
                status="active"
            ),
            User(
                user_id="USER0003",
                name="Bob Johnson",
                email="bob.johnson@example.com",
                phone="555-0103",
                registration_date=datetime.now(),
                status="active"
            )
        ]
        
        created = 0
        for user in sample_users:
            if db.create_user(user):
                print(f"  [OK] Created user: {user.user_id} - {user.name}")
                created += 1
            else:
                print(f"  [SKIP] User {user.user_id} already exists")
        
        print(f"\n[OK] Created {created} sample users")
    
    print("\n" + "=" * 60)
    print("Database initialization complete!")
    print("=" * 60)
    print("\nYou can now:")
    print("  - Register users via API: POST /api/user/register")
    print("  - View users via API: GET /api/users")
    print("  - Get user status: GET /api/user/status/<user_id>")

if __name__ == "__main__":
    init_database()

