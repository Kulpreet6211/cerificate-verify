#!/usr/bin/env python3
"""
Test script to verify the Certificate Verification System setup
"""

import asyncio
import sys
import os
from pathlib import Path

# Add current directory to Python path
sys.path.append(str(Path(__file__).parent))

def test_imports():
    """Test if all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import fastapi
        print("✓ FastAPI imported successfully")
    except ImportError as e:
        print(f"✗ FastAPI import failed: {e}")
        return False
    
    try:
        import sqlalchemy
        print("✓ SQLAlchemy imported successfully")
    except ImportError as e:
        print(f"✗ SQLAlchemy import failed: {e}")
        return False
    
    try:
        import cv2
        print("✓ OpenCV imported successfully")
    except ImportError as e:
        print(f"✗ OpenCV import failed: {e}")
        return False
    
    try:
        import pytesseract
        print("✓ Tesseract imported successfully")
    except ImportError as e:
        print(f"✗ Tesseract import failed: {e}")
        return False
    
    try:
        import jwt
        print("✓ PyJWT imported successfully")
    except ImportError as e:
        print(f"✗ PyJWT import failed: {e}")
        return False
    
    try:
        from passlib.context import CryptContext
        print("✓ Passlib imported successfully")
    except ImportError as e:
        print(f"✗ Passlib import failed: {e}")
        return False
    
    return True

def test_tesseract():
    """Test if Tesseract OCR is working"""
    print("\nTesting Tesseract OCR...")
    
    try:
        import pytesseract
        from PIL import Image
        import numpy as np
        
        # Create a simple test image with text
        test_image = np.ones((100, 400, 3), dtype=np.uint8) * 255
        cv2.putText(test_image, "Test Certificate", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        
        # Convert to PIL Image
        pil_image = Image.fromarray(cv2.cvtColor(test_image, cv2.COLOR_BGR2RGB))
        
        # Test OCR
        text = pytesseract.image_to_string(pil_image)
        
        if "Test" in text or "Certificate" in text:
            print("✓ Tesseract OCR is working")
            return True
        else:
            print(f"✗ Tesseract OCR test failed. Extracted text: '{text}'")
            return False
            
    except Exception as e:
        print(f"✗ Tesseract OCR test failed: {e}")
        return False

def test_database_connection():
    """Test database connection"""
    print("\nTesting database connection...")
    
    try:
        from database import engine
        from models import Base
        
        # Try to create tables
        Base.metadata.create_all(bind=engine)
        print("✓ Database connection successful")
        return True
        
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        print("  Make sure PostgreSQL is running and DATABASE_URL is correct")
        return False

def create_sample_data():
    """Create sample certificate data for testing"""
    print("\nCreating sample data...")
    
    try:
        from database import SessionLocal
        from models import Certificate, User
        from auth import get_password_hash
        
        db = SessionLocal()
        
        # Create sample user
        existing_user = db.query(User).filter(User.username == "testuser").first()
        if not existing_user:
            user = User(
                username="testuser",
                email="test@example.com",
                hashed_password=get_password_hash("password123")
            )
            db.add(user)
            print("✓ Sample user created")
        else:
            print("✓ Sample user already exists")
        
        # Create sample certificates
        sample_certificates = [
            {
                "name": "John Doe",
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-001",
                "marks": 85.5
            },
            {
                "name": "Jane Smith",
                "roll_number": "CS2023002", 
                "certificate_id": "CERT-2023-002",
                "marks": 92.0
            },
            {
                "name": "Bob Johnson",
                "roll_number": "CS2023003",
                "certificate_id": "CERT-2023-003",
                "marks": 78.5
            }
        ]
        
        for cert_data in sample_certificates:
            existing_cert = db.query(Certificate).filter(
                Certificate.certificate_id == cert_data["certificate_id"]
            ).first()
            
            if not existing_cert:
                certificate = Certificate(**cert_data)
                db.add(certificate)
                print(f"✓ Sample certificate created: {cert_data['certificate_id']}")
            else:
                print(f"✓ Sample certificate already exists: {cert_data['certificate_id']}")
        
        db.commit()
        db.close()
        
        print("✓ Sample data creation completed")
        return True
        
    except Exception as e:
        print(f"✗ Sample data creation failed: {e}")
        return False

def test_api_endpoints():
    """Test basic API functionality"""
    print("\nTesting API endpoints...")
    
    try:
        from main import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        
        # Test health endpoint
        response = client.get("/health")
        if response.status_code == 200:
            print("✓ Health endpoint working")
        else:
            print(f"✗ Health endpoint failed: {response.status_code}")
            return False
        
        # Test registration
        user_data = {
            "username": "apitest",
            "email": "apitest@example.com",
            "password": "password123"
        }
        
        response = client.post("/register", json=user_data)
        if response.status_code == 200:
            print("✓ User registration working")
        else:
            print(f"✗ User registration failed: {response.status_code}")
        
        # Test login
        login_data = {
            "username": "apitest",
            "password": "password123"
        }
        
        response = client.post("/login", json=login_data)
        if response.status_code == 200:
            print("✓ User login working")
            token = response.json()["access_token"]
            
            # Test protected endpoint
            headers = {"Authorization": f"Bearer {token}"}
            response = client.get("/me", headers=headers)
            if response.status_code == 200:
                print("✓ Protected endpoint working")
            else:
                print(f"✗ Protected endpoint failed: {response.status_code}")
        else:
            print(f"✗ User login failed: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"✗ API testing failed: {e}")
        return False

def main():
    """Main test function"""
    print("Certificate Verification System - Setup Test")
    print("=" * 50)
    
    all_tests_passed = True
    
    # Test imports
    if not test_imports():
        all_tests_passed = False
        print("\n❌ Some required packages are missing. Install them with:")
        print("pip install -r requirements.txt")
        return
    
    # Test Tesseract
    if not test_tesseract():
        all_tests_passed = False
        print("\n❌ Tesseract OCR is not working. Please install it:")
        print("Ubuntu/Debian: sudo apt-get install tesseract-ocr tesseract-ocr-eng")
        print("Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
        print("macOS: brew install tesseract")
    
    # Test database
    if not test_database_connection():
        all_tests_passed = False
        print("\n❌ Database connection failed. Please check:")
        print("1. PostgreSQL is running")
        print("2. DATABASE_URL is correct in .env file")
        print("3. Database 'certificate_verify' exists")
    
    # Create sample data
    if test_database_connection():
        create_sample_data()
    
    # Test API
    test_api_endpoints()
    
    print("\n" + "=" * 50)
    if all_tests_passed:
        print("✅ All tests passed! The system is ready to use.")
        print("\nTo start the server, run:")
        print("uvicorn main:app --reload --host 0.0.0.0 --port 8000")
        print("\nThen visit: http://localhost:8000/docs")
    else:
        print("❌ Some tests failed. Please fix the issues above.")
        print("\nFor Docker setup, run:")
        print("docker-compose up --build")

if __name__ == "__main__":
    main()
