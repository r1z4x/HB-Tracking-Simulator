"""
Test script for backend endpoints
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_health():
    """Test health endpoint"""
    print("Testing /health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_api_health():
    """Test API health endpoint"""
    print("Testing /api/health endpoint...")
    response = requests.get(f"{BASE_URL}/api/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_create_visitor():
    """Test visitor creation"""
    print("Testing /api/visitor/create endpoint...")
    response = requests.post(f"{BASE_URL}/api/visitor/create")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    visitor_id = response.json().get('visitor_id')
    print()
    return visitor_id

def test_track_action(visitor_id):
    """Test action tracking"""
    print(f"Testing /api/visitor/{visitor_id}/action endpoint...")
    payload = {
        "action_type": "button_click",
        "metadata": {
            "description": "Test button click"
        }
    }
    response = requests.post(
        f"{BASE_URL}/api/visitor/{visitor_id}/action",
        json=payload,
        headers={'Content-Type': 'application/json'}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_get_visitor(visitor_id):
    """Test get visitor"""
    print(f"Testing /api/visitor/{visitor_id} endpoint...")
    response = requests.get(f"{BASE_URL}/api/visitor/{visitor_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

if __name__ == "__main__":
    print("=" * 50)
    print("Backend API Test Script")
    print("=" * 50)
    print()
    
    try:
        test_health()
        test_api_health()
        visitor_id = test_create_visitor()
        
        if visitor_id:
            test_track_action(visitor_id)
            test_get_visitor(visitor_id)
        
        print("=" * 50)
        print("All tests completed!")
        print("=" * 50)
    except requests.exceptions.ConnectionError:
        print("ERROR: Backend is not running!")
        print("Please start the backend first: python app.py")
    except Exception as e:
        print(f"ERROR: {str(e)}")

