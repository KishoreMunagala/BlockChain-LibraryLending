"""
Flask REST API for Library Blockchain System
"""
from flask import Flask, request, jsonify, Response, send_from_directory, session
from flask_cors import CORS
import json
import os
from typing import Dict, Any, Optional
import sys
import hashlib
from functools import wraps
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blockchain.ethereum_blockchain import EthereumBlockchain
from blockchain.ethereum_config import EthereumConfig
from database.database import get_db
from database.models import User
from datetime import datetime


# Get the base directory (parent of api folder)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

# Static directory configuration

# Create Flask app
app = Flask(__name__, static_folder=None)  # Don't set static folder yet
# Use port-specific secret key from environment if set (set by run_node.py)
# This ensures each server instance on different ports has isolated sessions
app.secret_key = os.environ.get('SECRET_KEY', 'library-blockchain-secret-key-change-in-production')

# Configure port-specific session cookie if port is set in environment
flask_port = os.environ.get('FLASK_PORT')
if flask_port:
    app.config['SESSION_COOKIE_NAME'] = f'session_port_{flask_port}'
    app.config['SESSION_COOKIE_PATH'] = '/'
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

CORS(app, supports_credentials=True)  # Enable CORS for all routes with credentials

# Register root route IMMEDIATELY - before anything else
def index():
    """Serve the main GUI"""
    try:
        index_path = os.path.join(STATIC_DIR, 'index.html')
        if not os.path.exists(index_path):
            return jsonify({"error": f"File not found: {index_path}"}), 404
        
        with open(index_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        return Response(html_content, mimetype='text/html')
    except Exception as e:
        return jsonify({"error": f"Error loading GUI: {str(e)}"}), 500

# Register route using add_url_rule to ensure it's first
app.add_url_rule('/', 'index', index, methods=['GET'])

# Login page route
def login_page():
    """Serve the login page"""
    try:
        login_path = os.path.join(STATIC_DIR, 'login.html')
        if not os.path.exists(login_path):
            return jsonify({"error": f"Login page not found: {login_path}"}), 404
        
        with open(login_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        return Response(html_content, mimetype='text/html')
    except Exception as e:
        return jsonify({"error": f"Error loading login page: {str(e)}"}), 500

app.add_url_rule('/login', 'login_page', login_page, methods=['GET'])

# Now add static folder for CSS/JS files - AFTER route registration
app.static_folder = STATIC_DIR
app.static_url_path = '/static'

# Add route to serve static files explicitly - register early
def serve_static(filename):
    """Serve static files"""
    try:
        file_path = os.path.join(STATIC_DIR, filename)
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            return jsonify({"error": f"File not found: {filename}"}), 404
        
        # Determine content type
        if filename.endswith('.css'):
            mimetype = 'text/css'
        elif filename.endswith('.js'):
            mimetype = 'application/javascript'
        elif filename.endswith('.html'):
            mimetype = 'text/html'
        else:
            mimetype = 'application/octet-stream'
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return Response(content, mimetype=mimetype)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Register static route
app.add_url_rule('/static/<path:filename>', 'serve_static', serve_static, methods=['GET'])


# Before request hook to validate session port on EVERY request
@app.before_request
def validate_session_port():
    """Validate that session belongs to current port - prevents cross-port session sharing"""
    # Skip validation for static files, health check, and login/register endpoints
    if (request.path.startswith('/static/') or 
        request.path == '/api/health' or 
        request.path == '/api/auth/login' or 
        request.path == '/api/auth/register' or
        request.path == '/' or
        request.path == '/login'):
        return
    
    current_port = os.environ.get('FLASK_PORT')
    
    # If we have session data but no port stored, it's an old session - clear it
    if session and ('logged_in' in session or 'username' in session or 'user_id' in session):
        if '_port' not in session:
            # Old session format without port - clear it
            session.clear()
            return
        
        # Validate port matches
        session_port = session.get('_port')
        if current_port and session_port and session_port != current_port:
            # Session is from a different port - clear it
            session.clear()


# Ethereum blockchain instance
ethereum_blockchain: Optional[EthereumBlockchain] = None

# Authentication decorators
def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session and 'username' not in session:
            return jsonify({"error": "Authentication required"}), 401
        
        # Validate session is from the correct port (prevent cross-port session sharing)
        current_port = os.environ.get('FLASK_PORT')
        session_port = session.get('_port')
        if current_port and session_port and session_port != current_port:
            # Session is from a different port, invalidate it
            session.clear()
            return jsonify({"error": "Session expired. Please login again."}), 401
        
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Validate session is from the correct port first
        current_port = os.environ.get('FLASK_PORT')
        session_port = session.get('_port')
        if current_port and session_port and session_port != current_port:
            # Session is from a different port, invalidate it
            session.clear()
            return jsonify({"error": "Session expired. Please login again."}), 401
        
        if 'role' not in session or session.get('role') != 'admin':
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated_function

# Configuration
DATABASE_PATH = "library_users.db"


def get_ethereum_blockchain() -> Optional[EthereumBlockchain]:
    """Get or create Ethereum blockchain instance"""
    global ethereum_blockchain
    
    if ethereum_blockchain is None:
        config = EthereumConfig.get_config()
        if config['is_configured']:
            try:
                ethereum_blockchain = EthereumBlockchain(
                    rpc_url=config['rpc_url'],
                    private_key=config['private_key'],
                    contract_address=config['contract_address']
                )
            except Exception as e:
                print(f"Failed to initialize Ethereum blockchain: {e}")
                return None
    
    return ethereum_blockchain


# ==================== AUTHENTICATION ENDPOINTS ====================

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login endpoint for both admin and user"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        role = data.get('role', 'user')  # 'admin' or 'user'
        
        if not username or not password:
            return jsonify({"error": "Username and password are required"}), 400
        
        db = get_db(DATABASE_PATH)
        credentials = db.verify_login(username, password)
        
        if not credentials:
            return jsonify({"error": "Invalid username or password"}), 401
        
        # Check if role matches
        if credentials['role'] != role:
            return jsonify({"error": f"Invalid role. Expected {role}"}), 403
        
        # Set session with port information for isolation
        # IMPORTANT: Always store the port to prevent cross-port session sharing
        flask_port = os.environ.get('FLASK_PORT')
        if not flask_port:
            # If port is not set, try to get it from the request
            flask_port = str(request.environ.get('SERVER_PORT', 'unknown'))
        
        session['username'] = credentials['username']
        session['user_id'] = credentials['user_id']
        session['role'] = credentials['role']
        session['logged_in'] = True
        session['_port'] = flask_port  # Always store port - critical for isolation
        
        return jsonify({
            "success": True,
            "message": "Login successful",
            "username": credentials['username'],
            "user_id": credentials['user_id'],
            "role": credentials['role']
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Logout endpoint"""
    try:
        session.clear()
        return jsonify({"success": True, "message": "Logged out successfully"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/status', methods=['GET'])
def auth_status():
    """Check authentication status"""
    try:
        # Validate session is from the correct port
        current_port = os.environ.get('FLASK_PORT')
        session_port = session.get('_port')
        if current_port and session_port and session_port != current_port:
            # Session is from a different port, invalidate it
            session.clear()
            return jsonify({"logged_in": False}), 200
        
        if 'logged_in' in session and session['logged_in']:
            return jsonify({
                "logged_in": True,
                "username": session.get('username'),
                "user_id": session.get('user_id'),
                "role": session.get('role')
            }), 200
        else:
            return jsonify({"logged_in": False}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/auth/register', methods=['POST'])
def register_login():
    """Register a new login account (for users)"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        user_id = data.get('user_id')
        role = data.get('role', 'user')
        
        if not username or not password:
            return jsonify({"error": "Username and password are required"}), 400
        
        # Only allow user role registration via this endpoint
        if role != 'user':
            return jsonify({"error": "Only user accounts can be registered via this endpoint"}), 403
        
        db = get_db(DATABASE_PATH)
        
        # Check if username already exists
        existing = db.get_login_by_username(username)
        if existing:
            return jsonify({"error": "Username already exists"}), 400
        
        # Create login credentials
        success = db.create_login_credential(username, password, user_id, role)
        if success:
            return jsonify({
                "success": True,
                "message": "Account created successfully"
            }), 201
        else:
            return jsonify({"error": "Failed to create account"}), 500
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== USER ENDPOINTS ====================

@app.route('/api/user/register', methods=['POST'])
def register_user():
    """Register a new user"""
    try:
        import re
        data = request.json
        user_id = data.get('user_id')
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        notes = data.get('notes')
        
        if not user_id or not name:
            return jsonify({"error": "user_id and name are required"}), 400
        
        # Validate user_id: must be numeric only (no characters allowed)
        user_id = user_id.strip() if isinstance(user_id, str) else str(user_id)
        if not user_id.isdigit():
            return jsonify({"error": "User ID must contain only numbers (no letters or special characters allowed)"}), 400
        
        # Validate email format if provided
        if email:
            email = email.strip() if isinstance(email, str) else None
            if email:  # Only validate if email is not empty after stripping
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_pattern, email):
                    return jsonify({"error": "Invalid email format. Please use format: user@example.com"}), 400
        
        # Validate phone number format if provided (must be exactly 10 digits)
        if phone:
            phone = phone.strip() if isinstance(phone, str) else None
            if phone:  # Only validate if phone is not empty after stripping
                phone_pattern = r'^[0-9]{10}$'
                if not re.match(phone_pattern, phone):
                    return jsonify({"error": "Phone number must be exactly 10 digits"}), 400
        
        db = get_db(DATABASE_PATH)
        
        # Check if user already exists
        existing_user = db.get_user(user_id)
        if existing_user:
            return jsonify({"error": f"User {user_id} already exists"}), 400
        
        # Create new user
        user = User(
            user_id=user_id,
            name=name,
            email=email.strip() if email else None,
            phone=phone.strip() if phone else None,
            registration_date=datetime.now(),
            status="active",
            notes=notes
        )
        
        success = db.create_user(user)
        if success:
            return jsonify({
                "success": True,
                "message": "User registered successfully",
                "user": user.to_dict()
            }), 201
        else:
            return jsonify({"error": "Failed to create user"}), 500
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/<user_id>', methods=['GET'])
def get_user(user_id):
    """Get user information"""
    try:
        db = get_db(DATABASE_PATH)
        user = db.get_user(user_id)
        
        if user is None:
            return jsonify({"error": "User not found"}), 404
        
        return jsonify({
            "success": True,
            "user": user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/<user_id>', methods=['PUT'])
def update_user(user_id):
    """Update user information"""
    try:
        import re
        data = request.json
        db = get_db(DATABASE_PATH)
        
        # Check if user exists
        user = db.get_user(user_id)
        if user is None:
            return jsonify({"error": "User not found"}), 404
        
        # Update allowed fields
        update_fields = {}
        if 'name' in data:
            update_fields['name'] = data['name']
        if 'email' in data:
            email = data['email']
            if email:
                email = email.strip() if isinstance(email, str) else None
                if email:  # Only validate if email is not empty after stripping
                    # Validate email format
                    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                    if not re.match(email_pattern, email):
                        return jsonify({"error": "Invalid email format. Please use format: user@example.com"}), 400
                    update_fields['email'] = email
                else:
                    update_fields['email'] = None
            else:
                update_fields['email'] = None
        if 'phone' in data:
            phone = data['phone']
            if phone:
                phone = phone.strip() if isinstance(phone, str) else None
                if phone:  # Only validate if phone is not empty after stripping
                    # Validate phone number format (must be exactly 10 digits)
                    phone_pattern = r'^[0-9]{10}$'
                    if not re.match(phone_pattern, phone):
                        return jsonify({"error": "Phone number must be exactly 10 digits"}), 400
                    update_fields['phone'] = phone
                else:
                    update_fields['phone'] = None
            else:
                update_fields['phone'] = None
        if 'status' in data:
            if data['status'] in ['active', 'suspended', 'inactive']:
                update_fields['status'] = data['status']
            else:
                return jsonify({"error": "Invalid status. Must be: active, suspended, or inactive"}), 400
        if 'notes' in data:
            update_fields['notes'] = data['notes']
        
        if not update_fields:
            return jsonify({"error": "No valid fields to update"}), 400
        
        success = db.update_user(user_id, **update_fields)
        if success:
            updated_user = db.get_user(user_id)
            return jsonify({
                "success": True,
                "message": "User updated successfully",
                "user": updated_user.to_dict()
            }), 200
        else:
            return jsonify({"error": "Failed to update user"}), 500
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/users', methods=['GET'])
def list_users():
    """List all users, optionally filtered by status"""
    try:
        status = request.args.get('status')  # active, suspended, inactive
        db = get_db(DATABASE_PATH)
        
        users = db.get_all_users(status=status)
        
        return jsonify({
            "success": True,
            "count": len(users),
            "users": [user.to_dict() for user in users]
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/<user_id>/borrowings', methods=['GET'])
def get_user_borrowings(user_id):
    """Get user's borrowing history"""
    try:
        active_only = request.args.get('active_only', 'false').lower() == 'true'
        db = get_db(DATABASE_PATH)
        
        # Check if user exists
        user = db.get_user(user_id)
        if user is None:
            return jsonify({"error": "User not found"}), 404
        
        borrowings = db.get_user_borrowings(user_id, active_only=active_only)
        
        return jsonify({
            "success": True,
            "user_id": user_id,
            "active_only": active_only,
            "count": len(borrowings),
            "borrowings": borrowings
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/borrow', methods=['POST'])
def borrow_book():
    """User endpoint to borrow a book"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        # Validate user_id: must be numeric only (no characters allowed)
        user_id = user_id.strip() if isinstance(user_id, str) else str(user_id)
        if not user_id.isdigit():
            return jsonify({"error": "User ID must contain only numbers (no letters or special characters allowed)"}), 400
        
        # Check if user exists in database
        db = get_db(DATABASE_PATH)
        user = db.get_user(user_id)
        if user is None:
            return jsonify({"error": f"User {user_id} not found. Please register first."}), 404
        
        if user.status != "active":
            return jsonify({"error": f"User {user_id} is {user.status}. Cannot borrow books."}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed. Please deploy the contract first."}), 400
        
        # Check if borrow is allowed
        can_borrow, reason = eth.can_borrow(user_id, book_id)
        if not can_borrow:
            return jsonify({"error": reason}), 400
        
        # Execute transaction on Ethereum
        tx_receipt = eth.borrow_book(user_id, book_id, library_id)
        
        # Get transaction details for database sync
        borrowing_info = eth.get_book_borrowing(book_id)
        if borrowing_info:
            borrow_date = datetime.fromtimestamp(borrowing_info['borrow_timestamp'])
            due_date = datetime.fromtimestamp(borrowing_info['due_date'])
            db.add_borrowing(user_id, book_id, library_id, borrow_date, due_date)
        
        # Get borrowing info for response
        borrowing_info = eth.get_book_borrowing(book_id)
        
        # Save transaction to database for persistence
        import time
        db.save_transaction({
            'transaction_hash': tx_receipt.get('transaction_hash'),
            'transaction_type': 'borrow',
            'user_id': user_id,
            'book_id': book_id,
            'library_id': library_id,
            'timestamp': int(time.time()),
            'block_number': tx_receipt.get('block_number'),
            'fine_amount': 0.0,
            'metadata': {}
        })
        
        response_data = {
            "success": True,
            "message": "Book borrowed successfully",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used']
        }
        
        if borrowing_info:
            response_data['borrowing_info'] = {
                'book_id': book_id,
                'due_date': borrowing_info['due_date'],
                'borrow_timestamp': borrowing_info['borrow_timestamp']
            }
            response_data['due_date'] = borrowing_info['due_date']
        
        return jsonify(response_data), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/return', methods=['POST'])
def return_book():
    """User endpoint to return a book"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        # Validate user_id: must be numeric only (no characters allowed)
        user_id = user_id.strip() if isinstance(user_id, str) else str(user_id)
        if not user_id.isdigit():
            return jsonify({"error": "User ID must contain only numbers (no letters or special characters allowed)"}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        # Check if return is allowed
        can_return, reason = eth.can_return(user_id, book_id)
        if not can_return:
            return jsonify({"error": reason}), 400
        
        # Get borrow library to check for cross-library return
        book_history = eth.get_book_history(book_id)
        borrow_library_id = None
        for tx in reversed(book_history):
            if tx['user_id'] == user_id and tx['transaction_type'].lower() in ["borrow", "renew"]:
                borrow_library_id = tx['library_id']
                break
        
        cross_library_return = borrow_library_id and library_id != borrow_library_id
        
        # Execute return transaction on Ethereum (contract handles fine calculation)
        tx_receipt = eth.return_book(user_id, book_id, library_id)
        
        # Get fine amount from transaction history if any
        fine_amount = 0.0
        recent_history = eth.get_book_history(book_id)
        for tx in reversed(recent_history):
            if tx['transaction_type'].lower() == 'fine' and tx['user_id'] == user_id and tx['book_id'] == book_id:
                fine_amount = tx['fine_amount'] / 1e18  # Convert from wei to ETH
                break
        
        # Sync with database
        db = get_db(DATABASE_PATH)
        return_date = datetime.now()
        db.return_borrowing(user_id, book_id, return_date, fine_amount)
        
        # Save transaction to database for persistence
        import time
        db.save_transaction({
            'transaction_hash': tx_receipt.get('transaction_hash'),
            'transaction_type': 'return',
            'user_id': user_id,
            'book_id': book_id,
            'library_id': library_id,
            'timestamp': int(time.time()),
            'block_number': tx_receipt.get('block_number'),
            'fine_amount': fine_amount,
            'metadata': {'cross_library_return': cross_library_return}
        })
        
        return jsonify({
            "success": True,
            "message": "Book returned successfully",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used'],
            "fine_applied": fine_amount,
            "cross_library_return": cross_library_return,
            "borrow_library": borrow_library_id,
            "return_library": library_id
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/renew', methods=['POST'])
def renew_book():
    """User endpoint to renew a book"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        # Validate user_id: must be numeric only (no characters allowed)
        user_id = user_id.strip() if isinstance(user_id, str) else str(user_id)
        if not user_id.isdigit():
            return jsonify({"error": "User ID must contain only numbers (no letters or special characters allowed)"}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        # Check if renewal is allowed
        can_renew, reason = eth.can_renew(user_id, book_id)
        if not can_renew:
            return jsonify({"error": reason}), 400
        
        # Execute renewal transaction on Ethereum
        tx_receipt = eth.renew_book(user_id, book_id, library_id)
        
        # Save transaction to database for persistence
        import time
        db = get_db(DATABASE_PATH)
        db.save_transaction({
            'transaction_hash': tx_receipt.get('transaction_hash'),
            'transaction_type': 'renew',
            'user_id': user_id,
            'book_id': book_id,
            'library_id': library_id,
            'timestamp': int(time.time()),
            'block_number': tx_receipt.get('block_number'),
            'fine_amount': 0.0,
            'metadata': {}
        })
        
        return jsonify({
            "success": True,
            "message": "Book renewed successfully",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used']
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/status/<user_id>', methods=['GET'])
def get_user_status(user_id):
    """Get user's borrowing status (from database and blockchain)"""
    try:
        eth = get_ethereum_blockchain()
        db = get_db(DATABASE_PATH)
        
        # Get status from database
        db_status = db.get_user_status(user_id)
        
        # Get blockchain status for active borrowings
        blockchain_status = {"active_borrowings": [], "total_fines": 0.0}
        if eth and eth.contract:
            blockchain_status = eth.get_user_status(user_id)
        
        # Format active borrowings with proper date fields
        formatted_borrowings = []
        for borrowing in blockchain_status.get("active_borrowings", []):
            formatted_borrowings.append({
                'book_id': borrowing.get('book_id'),
                'library_id': borrowing.get('library_id'),
                'borrow_date': borrowing.get('borrow_timestamp'),  # Add borrow_date alias
                'borrow_timestamp': borrowing.get('borrow_timestamp'),
                'due_date': borrowing.get('due_date')
            })
        
        # Get transaction history for this user (from both blockchain and database)
        transaction_history = []
        seen_transactions = set()  # Use composite key for deduplication
        
        # Helper function to create a unique key for a transaction
        # Normalize transaction_type to lowercase for case-insensitive comparison
        def get_tx_key(tx):
            tx_type = str(tx.get('transaction_type', '')).lower().strip()
            return (
                str(tx.get('user_id', '')),
                str(tx.get('book_id', '')),
                tx_type,
                str(tx.get('timestamp', 0))
            )
        
        # Get from blockchain first
        if eth and eth.contract:
            blockchain_transactions = eth.get_all_transactions()
            if blockchain_transactions:
                for tx in blockchain_transactions:
                    if tx.get('user_id') == user_id:
                        tx_key = get_tx_key(tx)
                        if tx_key not in seen_transactions:
                            seen_transactions.add(tx_key)
                            transaction_history.append({
                                'book_id': tx.get('book_id'),
                                'transaction_type': tx.get('transaction_type'),
                                'timestamp': tx.get('timestamp'),
                                'library_id': tx.get('library_id'),
                                'due_date': tx.get('due_date')
                            })
        
        # Get from database (persistent history)
        db_transactions = db.get_all_transactions(user_id=user_id)
        for tx in db_transactions:
            tx_key = get_tx_key(tx)
            if tx_key not in seen_transactions:
                seen_transactions.add(tx_key)
                transaction_history.append({
                    'book_id': tx.get('book_id'),
                    'transaction_type': tx.get('transaction_type'),
                    'timestamp': tx.get('timestamp'),
                    'library_id': tx.get('library_id'),
                    'due_date': None  # Database doesn't store due_date in transaction_history
                })
        
        # Sort by timestamp (newest first)
        transaction_history.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
        
        # Merge database and blockchain data
        result = {
            **db_status,
            "active_borrowings": formatted_borrowings,  # Use formatted borrowings
            "blockchain_active_borrowings": formatted_borrowings,  # Keep for backward compatibility
            "transaction_history": transaction_history,  # Add transaction history
            "blockchain_total_fines": blockchain_status.get("total_fines", 0.0)
        }
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/user/book-history/<book_id>', methods=['GET'])
def get_book_history(book_id):
    """Get transaction history for a specific book (from both blockchain and database)"""
    try:
        eth = get_ethereum_blockchain()
        db = get_db(DATABASE_PATH)
        
        # Get from blockchain
        blockchain_history = []
        if eth and eth.contract:
            blockchain_history = eth.get_book_history(book_id) or []
        
        # Get from database (persistent history)
        db_history = db.get_all_transactions(book_id=book_id)
        
        # Merge histories, remove duplicates using composite key
        seen_transactions = set()
        merged_history = []
        
        # Helper function to create a unique key for a transaction
        # Normalize transaction_type to lowercase for case-insensitive comparison
        def get_tx_key(tx):
            tx_type = str(tx.get('transaction_type', '')).lower().strip()
            return (
                str(tx.get('user_id', '')),
                str(tx.get('book_id', '')),
                tx_type,
                str(tx.get('timestamp', 0))
            )
        
        # Add blockchain history first
        for tx in blockchain_history:
            tx_key = get_tx_key(tx)
            if tx_key not in seen_transactions:
                seen_transactions.add(tx_key)
                merged_history.append(tx)
        
        # Add database history that's not in blockchain
        for tx in db_history:
            # Format database transaction to match blockchain format
            formatted_tx = {
                'transaction_hash': tx.get('transaction_hash'),
                'transaction_type': tx.get('transaction_type', 'unknown'),
                'user_id': tx.get('user_id'),
                'book_id': tx.get('book_id'),
                'library_id': tx.get('library_id'),
                'timestamp': tx.get('timestamp', 0),
                'block_number': tx.get('block_number'),
                'fine_amount': tx.get('fine_amount', 0.0)
            }
            tx_key = get_tx_key(formatted_tx)
            if tx_key not in seen_transactions:
                seen_transactions.add(tx_key)
                merged_history.append(formatted_tx)
        
        # Sort by timestamp (newest first)
        merged_history.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
        
        return jsonify({
            "success": True,
            "book_id": book_id,
            "history": merged_history
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== BOOKS ENDPOINTS ====================

# Test route to verify server is working (remove after testing)
@app.route('/api/books/test', methods=['GET'])
def test_books_route():
    """Test route to verify books endpoints are working"""
    return jsonify({"message": "Books endpoint is working", "route": "/api/books/available"}), 200

@app.route('/api/books/available', methods=['GET'])
@login_required
def get_available_books():
    """Get all available books (accessible to both admin and user)"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({
                "success": False,
                "error": "Ethereum blockchain not configured. Please check your .env file."
            }), 400
        
        if not eth.contract:
            config = EthereumConfig.get_config()
            contract_addr = config.get('contract_address', '')
            if not contract_addr or contract_addr.strip() == '':
                return jsonify({
                    "success": False,
                    "error": "Smart contract not deployed. Please deploy the contract first by running: py scripts/deploy_with_artifacts.py"
                }), 400
            else:
                return jsonify({
                    "success": False,
                    "error": f"Failed to connect to contract at {contract_addr}. Please verify the contract address is correct."
                }), 400
        
        books_data = eth.get_available_books()
        
        # Add debug info if no books found
        if books_data.get('total_books', 0) == 0:
            return jsonify({
                "success": True,
                **books_data,
                "debug": {
                    "message": "No books loaded from CSV. Check if books.csv exists.",
                    "current_dir": os.getcwd(),
                    "base_dir": os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "csv_paths_tried": [
                        "books.csv",
                        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "books.csv")
                    ]
                }
            }), 200
        
        return jsonify({
            "success": True,
            **books_data
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


# ==================== ADMIN ENDPOINTS ====================

@app.route('/api/admin/chain', methods=['GET'])
@admin_required
def get_chain():
    """Admin endpoint to get all transactions from Ethereum blockchain"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({
                "error": "Ethereum blockchain not configured. Please check your .env file."
            }), 400
        
        if not eth.contract:
            config = EthereumConfig.get_config()
            contract_addr = config.get('contract_address', '')
            if not contract_addr or contract_addr.strip() == '':
                return jsonify({
                    "error": "Smart contract not deployed. Please deploy the contract first by running: py scripts/deploy_with_artifacts.py"
                }), 400
            else:
                return jsonify({
                    "error": f"Failed to connect to contract at {contract_addr}. Please verify the contract address is correct."
                }), 400
        
        # Get transactions from blockchain
        blockchain_transactions = eth.get_all_transactions() if eth.contract else []
        
        # Get transactions from database (persistent history)
        db = get_db(DATABASE_PATH)
        db_transactions = db.get_all_transactions()
        
        # Merge transactions: combine blockchain and database, remove duplicates
        all_transactions = []
        seen_transactions = set()  # Use composite key for deduplication
        
        # Helper function to create a unique key for a transaction
        # Normalize transaction_type to lowercase for case-insensitive comparison
        def get_tx_key(tx):
            tx_type = str(tx.get('transaction_type', '')).lower().strip()
            return (
                str(tx.get('user_id', '')),
                str(tx.get('book_id', '')),
                tx_type,
                str(tx.get('timestamp', 0))
            )
        
        # Add blockchain transactions first (most recent/accurate)
        if blockchain_transactions:
            for tx in blockchain_transactions:
                tx_key = get_tx_key(tx)
                if tx_key not in seen_transactions:
                    seen_transactions.add(tx_key)
                    all_transactions.append(tx)
        
        # Add database transactions that aren't in blockchain (for persistence)
        for tx in db_transactions:
            # Format database transaction to match blockchain format
            formatted_tx = {
                'transaction_hash': tx.get('transaction_hash'),
                'transaction_type': tx.get('transaction_type', 'unknown'),
                'user_id': tx.get('user_id'),
                'book_id': tx.get('book_id'),
                'library_id': tx.get('library_id'),
                'timestamp': tx.get('timestamp', 0),
                'block_number': tx.get('block_number'),
                'fine_amount': tx.get('fine_amount', 0.0)
            }
            tx_key = get_tx_key(formatted_tx)
            if tx_key not in seen_transactions:
                seen_transactions.add(tx_key)
                all_transactions.append(formatted_tx)
        
        # Sort by timestamp (newest first)
        all_transactions.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
        
        # Ensure all_transactions is a list
        if all_transactions is None:
            all_transactions = []
        elif not isinstance(all_transactions, list):
            all_transactions = []
        
        # Format transactions as blocks for compatibility with frontend
        # Group transactions by block number (or create virtual blocks)
        blocks = []
        if all_transactions:
            # Group transactions by block number
            transactions_by_block = {}
            for tx in all_transactions:
                block_num = tx.get('block_number', 0)
                if block_num not in transactions_by_block:
                    transactions_by_block[block_num] = []
                transactions_by_block[block_num].append(tx)
            
            # Create block structure
            previous_hash = '0' * 64
            for idx, (block_num, txs) in enumerate(sorted(transactions_by_block.items())):
                # Use first transaction's timestamp as block timestamp
                block_timestamp = txs[0].get('timestamp', 0) if txs else 0
                
                # Generate a simple hash from block data
                block_data = f"{block_num}{block_timestamp}{len(txs)}{previous_hash}"
                block_hash = hashlib.sha256(block_data.encode()).hexdigest()
                
                blocks.append({
                    'index': idx,
                    'timestamp': block_timestamp,
                    'transactions': txs,
                    'hash': block_hash,
                    'previous_hash': previous_hash
                })
                
                previous_hash = block_hash
        
        # If no transactions, return empty chain
        if not blocks:
            blocks = [{
                'index': 0,
                'timestamp': int(datetime.now().timestamp()),
                'transactions': [],
                'hash': '0' * 64,
                'previous_hash': '0' * 64
            }]
        
        return jsonify({
            "chain": blocks,
            "length": len(blocks),
            "node_id": request.args.get('node_id', 'node1'),
            "transactions": all_transactions,
            "total_transactions": len(all_transactions)
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@app.route('/api/admin/active-borrowings', methods=['GET'])
@admin_required
def get_active_borrowings():
    """Admin endpoint to get all active borrowings with due dates"""
    try:
        eth = get_ethereum_blockchain()
        if not eth or not eth.contract:
            return jsonify({
                "error": "Ethereum blockchain not configured"
            }), 400
        
        # Get all books from available books
        books_data = eth.get_available_books()
        active_borrowings = []
        
        # Check each book to see if it's currently borrowed
        for book in books_data.get('books', []):
            book_id = str(book.get('book_id', ''))
            borrowing_info = eth.get_book_borrowing(book_id)
            
            if borrowing_info and borrowing_info.get('is_active'):
                active_borrowings.append({
                    'user_id': borrowing_info.get('user_id'),
                    'book_id': book_id,
                    'library_id': borrowing_info.get('library_id'),
                    'borrow_timestamp': borrowing_info.get('borrow_timestamp'),
                    'due_date': borrowing_info.get('due_date'),
                    'renewal_count': borrowing_info.get('renewal_count', 0)
                })
        
        return jsonify({
            "success": True,
            "active_borrowings": active_borrowings,
            "count": len(active_borrowings)
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@app.route('/api/admin/validate', methods=['GET'])
@admin_required
def validate_chain():
    """Admin endpoint to validate Ethereum blockchain connection"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({
                "valid": False,
                "message": "Ethereum blockchain not configured"
            }), 200
        
        is_connected = eth.is_connected()
        return jsonify({
            "valid": is_connected,
            "connected": is_connected,
            "chain_id": eth.get_chain_id() if is_connected else None,
            "latest_block": eth.get_latest_block() if is_connected else None,
            "contract_address": eth.contract_address
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/admin/pending-transactions', methods=['GET'])
@admin_required
def get_pending_transactions():
    """Admin endpoint to get pending transactions (Ethereum doesn't have pending pool like custom blockchain)"""
    try:
        # Ethereum transactions are mined immediately, so there are no pending transactions
        return jsonify({
            "pending_transactions": [],
            "count": 0,
            "message": "Ethereum transactions are processed immediately when submitted"
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/admin/mine', methods=['POST'])
@admin_required
def mine_block():
    """Admin endpoint - Not applicable for Ethereum (transactions are mined automatically)"""
    try:
        return jsonify({
            "success": False,
            "message": "Ethereum transactions are automatically mined by the network. No manual mining needed."
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/admin/process-fines', methods=['POST'])
@admin_required
def process_fines():
    """Admin endpoint - Fines are automatically calculated by the smart contract on return"""
    try:
        return jsonify({
            "success": True,
            "message": "Fines are automatically calculated by the Ethereum smart contract when books are returned. No manual processing needed."
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_stats():
    """Admin endpoint to get blockchain statistics"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({
                "error": "Ethereum blockchain not configured. Please check your .env file and ensure ETHEREUM_RPC_URL is set correctly."
            }), 400
        
        if not eth.contract:
            config = EthereumConfig.get_config()
            contract_addr = config.get('contract_address', '')
            if not contract_addr or contract_addr.strip() == '':
                return jsonify({
                    "error": "Smart contract not deployed. Please deploy the contract first by running: py scripts/deploy_with_artifacts.py",
                    "help": "Make sure Hardhat Network is running (npx hardhat node) before deploying."
                }), 400
            else:
                return jsonify({
                    "error": f"Failed to connect to contract at {contract_addr}. Please verify the contract address is correct and the node is running."
                }), 400
        
        all_transactions = eth.get_all_transactions()
        
        stats = {
            "total_transactions": len(all_transactions),
            "pending_transactions": 0,
            "is_valid": eth.is_connected(),
            "chain_id": eth.get_chain_id() if eth.is_connected() else None,
            "latest_block": eth.get_latest_block() if eth.is_connected() else None,
            "contract_address": eth.contract_address,
            "transaction_types": {}
        }
        
        # Count transaction types
        for tx_dict in all_transactions:
            tx_type = tx_dict.get("transaction_type", "unknown").lower()
            stats["transaction_types"][tx_type] = stats["transaction_types"].get(tx_type, 0) + 1
        
        return jsonify(stats), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/admin/delete-test-users', methods=['POST'])
@admin_required
def delete_test_users():
    """Admin endpoint to delete all test users"""
    try:
        data = request.json or {}
        delete_all = data.get('delete_all', False)  # If True, delete all users; if False, only TEST% pattern
        
        db = get_db(DATABASE_PATH)
        
        if delete_all:
            deleted_count = db.delete_all_users()
            return jsonify({
                "success": True,
                "message": f"Deleted all {deleted_count} users",
                "deleted_count": deleted_count
            }), 200
        else:
            deleted_count = db.delete_test_users("TEST%")
            return jsonify({
                "success": True,
                "message": f"Deleted {deleted_count} test users (user_id starting with 'TEST')",
                "deleted_count": deleted_count
            }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== NODE ENDPOINTS ====================
# Note: Node synchronization is not applicable for Ethereum blockchain
# Ethereum uses a decentralized network where all nodes automatically sync


# ==================== ETHEREUM BLOCKCHAIN ENDPOINTS ====================

@app.route('/api/ethereum/status', methods=['GET'])
@login_required
def ethereum_status():
    """Get Ethereum blockchain status"""
    try:
        eth = get_ethereum_blockchain()
        
        if not eth:
            return jsonify({
                "enabled": False,
                "message": "Ethereum blockchain not configured"
            }), 200
        
        config = EthereumConfig.get_config()
        
        return jsonify({
            "enabled": True,
            "connected": eth.is_connected(),
            "network": config['network'],
            "chain_id": eth.get_chain_id() if eth.is_connected() else None,
            "latest_block": eth.get_latest_block() if eth.is_connected() else None,
            "contract_address": config['contract_address'],
            "account_address": eth.account.address if eth.account else None,
            "account_balance_eth": eth.get_account_balance() / 1e18 if eth.account and eth.is_connected() else None
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/borrow', methods=['POST'])
@login_required
def ethereum_borrow_book():
    """Borrow a book on Ethereum blockchain"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed. Please deploy the contract first."}), 400
        
        # Execute transaction on Ethereum
        tx_receipt = eth.borrow_book(user_id, book_id, library_id)
        
        return jsonify({
            "success": True,
            "message": "Book borrowed on Ethereum blockchain",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used']
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/return', methods=['POST'])
@login_required
def ethereum_return_book():
    """Return a book on Ethereum blockchain"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        tx_receipt = eth.return_book(user_id, book_id, library_id)
        
        return jsonify({
            "success": True,
            "message": "Book returned on Ethereum blockchain",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used']
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/renew', methods=['POST'])
@login_required
def ethereum_renew_book():
    """Renew a book on Ethereum blockchain"""
    try:
        data = request.json
        user_id = data.get('user_id')
        book_id = data.get('book_id')
        library_id = data.get('library_id', 'library1')
        
        if not user_id or not book_id:
            return jsonify({"error": "user_id and book_id are required"}), 400
        
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        tx_receipt = eth.renew_book(user_id, book_id, library_id)
        
        return jsonify({
            "success": True,
            "message": "Book renewed on Ethereum blockchain",
            "transaction_hash": tx_receipt['transaction_hash'],
            "block_number": tx_receipt['block_number'],
            "gas_used": tx_receipt['gas_used']
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/book-history/<book_id>', methods=['GET'])
@login_required
def ethereum_get_book_history(book_id):
    """Get transaction history for a book from Ethereum"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        history = eth.get_book_history(book_id)
        
        return jsonify({
            "book_id": book_id,
            "history": history,
            "count": len(history)
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/book-borrowing/<book_id>', methods=['GET'])
@login_required
def ethereum_get_book_borrowing(book_id):
    """Get current borrowing information for a book from Ethereum"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        borrowing = eth.get_book_borrowing(book_id)
        
        if borrowing is None:
            return jsonify({
                "book_id": book_id,
                "is_borrowed": False,
                "message": "Book is not currently borrowed"
            }), 200
        
        return jsonify({
            "book_id": book_id,
            "is_borrowed": True,
            "borrowing": borrowing
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ethereum/user-borrow-count/<user_id>', methods=['GET'])
@login_required
def ethereum_get_user_borrow_count(user_id):
    """Get count of active borrowings for a user from Ethereum"""
    try:
        eth = get_ethereum_blockchain()
        if not eth:
            return jsonify({"error": "Ethereum blockchain not configured"}), 400
        
        if not eth.contract:
            return jsonify({"error": "Smart contract not deployed"}), 400
        
        count = eth.get_user_borrow_count(user_id)
        
        return jsonify({
            "user_id": user_id,
            "active_borrowings": count
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== HEALTH CHECK ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "Library Blockchain API"}), 200






if __name__ == '__main__':
    # Suppress Flask warnings
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)

