"""
Script to run a blockchain node
"""
import sys
import os
import argparse
import warnings
import logging

# Suppress Flask development server warnings
os.environ['FLASK_ENV'] = 'development'
warnings.filterwarnings('ignore', category=UserWarning)

# Suppress the Flask development server warning message
logging.getLogger('werkzeug').setLevel(logging.ERROR)

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    """Run a blockchain node"""
    parser = argparse.ArgumentParser(description='Run a library blockchain node')
    parser.add_argument('--port', type=int, default=5000, help='Port to run the node on')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--debug', action='store_true', help='Run in debug mode')
    
    args = parser.parse_args()
    
    # Set port-specific secret key BEFORE importing app to ensure each instance has unique sessions
    import hashlib
    port_secret = hashlib.sha256(f'library-blockchain-secret-{args.port}'.encode()).hexdigest()
    os.environ['SECRET_KEY'] = port_secret
    os.environ['FLASK_PORT'] = str(args.port)  # Store port for app to use
    
    from api.app import app
    
    # Set the secret key and cookie configuration on the app instance for complete session isolation
    app.secret_key = port_secret
    cookie_name = f'session_port_{args.port}'
    app.config['SESSION_COOKIE_NAME'] = cookie_name  # Port-specific cookie name
    app.config['SESSION_COOKIE_PATH'] = '/'  # Root path
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    # Force Flask to use the custom cookie name
    app.config['SESSION_COOKIE_SECURE'] = False  # Allow HTTP for localhost
    
    # Verify configuration
    print(f"Session isolation configured:")
    print(f"  - Secret key: {port_secret[:16]}... (port-specific)")
    print(f"  - Cookie name: {cookie_name}")
    print(f"  - Port: {args.port}")



    print(f"Starting Library Blockchain Node on {args.host}:{args.port}")
    print(f"Debug mode: {args.debug}")
    print("\nAPI Endpoints:")
    print("  User: POST /api/user/borrow")
    print("  User: POST /api/user/return")
    print("  User: POST /api/user/renew")
    print("  User: GET  /api/user/status/<user_id>")
    print("  Admin: GET  /api/admin/chain")
    print("  Admin: GET  /api/admin/validate")
    print("  Admin: POST /api/admin/mine")
    print("  Health: GET  /api/health")
    print("\nStarting server...")
    print(f"GUI available at: http://localhost:{args.port}")
    print(f"API available at: http://localhost:{args.port}/api")
    print("\n" + "="*60)
    
    # Suppress Flask development server warning by filtering stderr
    class FilteredStderr:
        """Filter stderr to remove Flask development server warning"""
        def __init__(self, original_stderr):
            self.original_stderr = original_stderr
            
        def write(self, message):
            # Filter out the development server warning
            if "WARNING: This is a development server" not in message:
                if "Do not use it in a production deployment" not in message:
                    self.original_stderr.write(message)
                    
        def flush(self):
            self.original_stderr.flush()
    
    # Redirect stderr to filter
    original_stderr = sys.stderr
    sys.stderr = FilteredStderr(original_stderr)
    
    # Suppress werkzeug logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    try:
        # Run the app
        app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)
    finally:
        # Restore original stderr
        sys.stderr = original_stderr


if __name__ == "__main__":
    main()

