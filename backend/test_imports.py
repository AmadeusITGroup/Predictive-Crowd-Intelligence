import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.abspath('.'))

try:
    from app.models.indicators import TravelStage, OvercrowdingLevel
    print("Successfully imported from app.models.indicators")
    
    from app.services.indicator_service import OvercrowdingIndicatorService
    print("Successfully imported OvercrowdingIndicatorService")
    
    print("\nAll imports successful!")
    
except ImportError as e:
    print(f"Import error: {e}")
    print("\nPython path:")
    for path in sys.path:
        print(f"- {path}")
