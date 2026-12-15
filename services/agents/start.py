"""Wrapper to start agents service with better error reporting."""
import sys
import traceback

try:
    # Import and run the main app
    from app.main import app
    import uvicorn
    
    # Print startup info
    print("=" * 70)
    print("SonaSetu Agents Service Starting...")
    print("=" * 70)
    
    # Run the server
    uvicorn.run(app, host="0.0.0.0", port=8100)
    
except Exception as e:
    print("=" * 70)
    print("FATAL ERROR DURING STARTUP:")
    print("=" * 70)
    traceback.print_exc()
    print("=" * 70)
    print(f"Error: {e}")
    print("=" * 70)
    sys.exit(1)
