#!/usr/bin/env python3
"""
Test script to demonstrate the fuzzy matching functionality
"""

import sys
from pathlib import Path

# Add current directory to Python path
sys.path.append(str(Path(__file__).parent))

from verification_service import CertificateVerifier
from models import Certificate
from database import SessionLocal

def create_test_certificates():
    """Create test certificates for demonstration"""
    db = SessionLocal()
    
    # Clear existing test data
    db.query(Certificate).delete()
    
    # Create test certificates
    test_certificates = [
        Certificate(
            name="John Doe",
            roll_number="CS2023001",
            certificate_id="CERT-2023-001",
            marks=85.5
        ),
        Certificate(
            name="Jane Smith",
            roll_number="CS2023002",
            certificate_id="CERT-2023-002", 
            marks=92.0
        ),
        Certificate(
            name="Robert Johnson",
            roll_number="CS2023003",
            certificate_id="CERT-2023-003",
            marks=78.5
        ),
        Certificate(
            name="Alice Williams",
            roll_number="CS2023004",
            certificate_id="CERT-2023-004",
            marks=88.0
        )
    ]
    
    for cert in test_certificates:
        db.add(cert)
    
    db.commit()
    db.close()
    print("✓ Test certificates created")

def test_fuzzy_matching():
    """Test various fuzzy matching scenarios"""
    print("\n" + "="*60)
    print("FUZZY MATCHING TEST SCENARIOS")
    print("="*60)
    
    db = SessionLocal()
    verifier = CertificateVerifier()
    
    # Test cases with different levels of accuracy
    test_cases = [
        {
            "name": "Perfect Match Test",
            "extracted_data": {
                "name": "John Doe",
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-001",
                "marks": 85.5
            },
            "expected_status": "VERIFIED"
        },
        {
            "name": "Minor OCR Errors Test",
            "extracted_data": {
                "name": "John D0e",  # OCR error: 0 instead of o
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-001",
                "marks": 85.5
            },
            "expected_status": "VERIFIED"
        },
        {
            "name": "Partial Match Test",
            "extracted_data": {
                "name": "John",  # Partial name
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-001",
                "marks": 85.0  # Slight difference in marks
            },
            "expected_status": "MISMATCH"
        },
        {
            "name": "Wrong Certificate Test",
            "extracted_data": {
                "name": "John Doe",
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-999",  # Wrong ID
                "marks": 85.5
            },
            "expected_status": "MISMATCH"
        },
        {
            "name": "Completely Different Test",
            "extracted_data": {
                "name": "Mike Wilson",
                "roll_number": "CS2023999",
                "certificate_id": "CERT-2023-999",
                "marks": 95.0
            },
            "expected_status": "FORGED"
        },
        {
            "name": "OCR Errors Test",
            "extracted_data": {
                "name": "J0hn D0e",  # Multiple OCR errors
                "roll_number": "CS2023001",
                "certificate_id": "CERT-2023-001",
                "marks": 85.5
            },
            "expected_status": "VERIFIED"
        },
        {
            "name": "Name Variation Test",
            "extracted_data": {
                "name": "Robert J. Johnson",  # Name variation
                "roll_number": "CS2023003",
                "certificate_id": "CERT-2023-003",
                "marks": 78.5
            },
            "expected_status": "VERIFIED"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. {test_case['name']}")
        print("-" * 40)
        
        # Perform verification
        result = verifier.verify_certificate(test_case["extracted_data"], db)
        
        # Display results
        print(f"Extracted Data: {test_case['extracted_data']}")
        print(f"Status: {result['status']}")
        print(f"Score: {result['score_percentage']:.2f}%")
        print(f"Expected: {test_case['expected_status']}")
        
        if result['status'] == test_case['expected_status']:
            print("✓ PASS")
        else:
            print("✗ FAIL")
        
        # Show field analysis if available
        if 'field_analysis' in result and result['field_analysis']:
            print("\nField Analysis:")
            for field, analysis in result['field_analysis'].items():
                print(f"  {field}: {analysis['similarity']:.1f}% match")
                print(f"    Extracted: {analysis['extracted']}")
                print(f"    Database:  {analysis['database']}")
    
    db.close()

def test_scoring_thresholds():
    """Test the scoring thresholds"""
    print("\n" + "="*60)
    print("SCORING THRESHOLD TEST")
    print("="*60)
    
    db = SessionLocal()
    verifier = CertificateVerifier()
    
    # Test different score levels
    test_scores = [
        (0.90, "Should be VERIFIED (≥85%)"),
        (0.85, "Should be VERIFIED (≥85%)"),
        (0.84, "Should be MISMATCH (60-84%)"),
        (0.70, "Should be MISMATCH (60-84%)"),
        (0.60, "Should be MISMATCH (60-84%)"),
        (0.59, "Should be FORGED (<60%)"),
        (0.30, "Should be FORGED (<60%)"),
        (0.00, "Should be FORGED (<60%)")
    ]
    
    for score, description in test_scores:
        status = verifier.determine_status(score)
        print(f"Score: {score:.2f} ({score*100:.1f}%) -> {status} ({description})")
    
    db.close()

def main():
    """Main test function"""
    print("Certificate Verification System - Fuzzy Matching Test")
    print("="*60)
    
    try:
        # Create test data
        create_test_certificates()
        
        # Test fuzzy matching
        test_fuzzy_matching()
        
        # Test scoring thresholds
        test_scoring_thresholds()
        
        print("\n" + "="*60)
        print("✅ All tests completed!")
        print("\nThe fuzzy matching system uses:")
        print("- Weighted scoring: Name (30%), Roll Number (25%), Certificate ID (25%), Marks (20%)")
        print("- Multiple similarity algorithms: Sequence, Jaccard, Levenshtein")
        print("- Thresholds: VERIFIED (≥85%), MISMATCH (60-84%), FORGED (<60%)")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
