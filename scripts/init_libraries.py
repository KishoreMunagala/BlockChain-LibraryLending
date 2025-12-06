"""
Library Initialization Script
Creates initial setup for 4 libraries in the system
"""
import json
import os

def init_libraries():
    """Initialize library configuration"""
    libraries_config = {
        "libraries": [
            {
                "library_id": "library1",
                "name": "Central Library",
                "address": "123 Main Street",
                "port": 5000
            },
            {
                "library_id": "library2",
                "name": "North Branch Library",
                "address": "456 North Avenue",
                "port": 5001
            },
            {
                "library_id": "library3",
                "name": "South Branch Library",
                "address": "789 South Boulevard",
                "port": 5002
            },
            {
                "library_id": "library4",
                "name": "East Branch Library",
                "address": "321 East Drive",
                "port": 5003
            }
        ],
        "total_libraries": 4
    }
    
    # Save configuration
    config_file = "libraries.json"
    with open(config_file, "w") as f:
        json.dump(libraries_config, f, indent=2)
    
    print("=" * 60)
    print("Library Initialization Complete")
    print("=" * 60)
    print(f"\n✓ Created {libraries_config['total_libraries']} libraries:")
    for lib in libraries_config["libraries"]:
        print(f"  - {lib['library_id']}: {lib['name']}")
        print(f"    Address: {lib['address']}")
        print(f"    Port: {lib['port']}")
    print(f"\n✓ Configuration saved to: {config_file}")
    print("\nYou can now use these libraries in your API calls:")
    print("  - library1, library2, library3, library4")
    print("\nTo test all libraries, run:")
    print("  python scripts/test_four_libraries.py")
    print("=" * 60)

if __name__ == "__main__":
    init_libraries()

