#!/usr/bin/env python3
"""
Create a sample certificate image for testing the OCR functionality
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os

def create_sample_certificate():
    """Create a sample certificate image with text"""
    
    # Create a white background
    width, height = 800, 600
    image = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Add border
    cv2.rectangle(image, (50, 50), (width-50, height-50), (0, 0, 0), 3)
    
    # Add title
    cv2.putText(image, "CERTIFICATE OF ACHIEVEMENT", (150, 120), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    
    # Add content
    cv2.putText(image, "This is to certify that", (100, 200), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add name (highlighted)
    cv2.putText(image, "Name: John Doe", (100, 250), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
    
    # Add roll number
    cv2.putText(image, "Roll Number: CS2023001", (100, 300), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add certificate ID
    cv2.putText(image, "Certificate ID: CERT-2023-001", (100, 350), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add marks
    cv2.putText(image, "Marks: 85.5", (100, 400), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add completion text
    cv2.putText(image, "has successfully completed the course", (100, 450), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add date
    cv2.putText(image, "Date: 2023-12-01", (100, 500), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Add signature line
    cv2.putText(image, "Authorized Signature", (600, 550), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    return image

def main():
    """Create and save sample certificate"""
    
    print("Creating sample certificate...")
    
    # Create the certificate
    cert_image = create_sample_certificate()
    
    # Create uploads directory if it doesn't exist
    os.makedirs("uploads", exist_ok=True)
    
    # Save the image
    output_path = "uploads/sample_certificate.jpg"
    cv2.imwrite(output_path, cert_image)
    
    print(f"✓ Sample certificate created: {output_path}")
    print("\nYou can use this image to test the certificate verification system.")
    print("The certificate contains:")
    print("- Name: John Doe")
    print("- Roll Number: CS2023001") 
    print("- Certificate ID: CERT-2023-001")
    print("- Marks: 85.5")
    print("\nMake sure to create this certificate in the database first using the API!")

if __name__ == "__main__":
    main()
