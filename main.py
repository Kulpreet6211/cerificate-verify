from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import jwt
import os
from datetime import datetime, timedelta
import logging

from database import get_db, engine
from models import Base
from models import User, Certificate, VerificationLog, BlacklistedCertificate
from auth import verify_token, create_access_token, get_password_hash, verify_password
from ocr_service import process_certificate_image
from verification_service import verify_certificate_data

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Certificate Verification System",
    description="A web-based system for verifying certificates using OCR and database comparison",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models
class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    
    class Config:
        from_attributes = True

class CertificateCreate(BaseModel):
    name: str
    roll_number: str
    certificate_id: str
    marks: float

class CertificateResponse(BaseModel):
    id: int
    name: str
    roll_number: str
    certificate_id: str
    marks: float
    created_at: datetime
    
    class Config:
        from_attributes = True

class VerificationResult(BaseModel):
    status: str  # VERIFIED, MISMATCH, FORGED
    extracted_data: dict
    database_match: Optional[CertificateResponse] = None
    confidence_score: float
    score_percentage: float
    field_analysis: Optional[dict] = None

class Token(BaseModel):
    access_token: str
    token_type: str

# Authentication endpoints
@app.post("/register", response_model=UserResponse)
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user already exists
    existing_user = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    logger.info(f"New user registered: {user.username}")
    return db_user

@app.post("/login", response_model=Token)
async def login_user(user: UserLogin, db: Session = Depends(get_db)):
    """Login user and return JWT token"""
    # Verify user credentials
    db_user = db.query(User).filter(User.username == user.username).first()
    
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": db_user.username})
    
    logger.info(f"User logged in: {user.username}")
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me", response_model=UserResponse)
async def get_current_user(current_user: User = Depends(verify_token)):
    """Get current user information"""
    return current_user

# Certificate management endpoints
@app.post("/certificates", response_model=CertificateResponse)
async def create_certificate(
    certificate: CertificateCreate,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Create a new certificate record"""
    # Check if certificate ID already exists
    existing_cert = db.query(Certificate).filter(
        Certificate.certificate_id == certificate.certificate_id
    ).first()
    
    if existing_cert:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certificate ID already exists"
        )
    
    # Create new certificate
    db_certificate = Certificate(
        name=certificate.name,
        roll_number=certificate.roll_number,
        certificate_id=certificate.certificate_id,
        marks=certificate.marks
    )
    
    db.add(db_certificate)
    db.commit()
    db.refresh(db_certificate)
    
    logger.info(f"Certificate created: {certificate.certificate_id}")
    return db_certificate

@app.get("/certificates", response_model=List[CertificateResponse])
async def get_certificates(
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get all certificates"""
    certificates = db.query(Certificate).all()
    return certificates

@app.get("/certificates/{certificate_id}", response_model=CertificateResponse)
async def get_certificate(
    certificate_id: str,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get a specific certificate by ID"""
    certificate = db.query(Certificate).filter(
        Certificate.certificate_id == certificate_id
    ).first()
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )
    
    return certificate

# Main verification endpoint
@app.post("/upload_certificate", response_model=VerificationResult)
async def upload_certificate(
    file: UploadFile = File(...),
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Upload and verify a certificate image or PDF"""
    
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/jpg", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File type not supported. Please upload JPEG, PNG, or PDF files."
        )
    
    # Validate file size (max 10MB)
    file_size = 0
    content = await file.read()
    file_size = len(content)
    
    if file_size > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size too large. Maximum size is 10MB."
        )
    
    try:
        # Process the certificate image/PDF with OCR
        logger.info(f"Processing certificate file: {file.filename}")
        extracted_data = await process_certificate_image(content, file.content_type)
        
        if not extracted_data:
            logger.warning(f"No data extracted from certificate: {file.filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract data from the certificate. Please ensure the image is clear and readable."
            )
        
        # Check if we have at least some meaningful data
        if not any([
            extracted_data.get("name"),
            extracted_data.get("roll_number"),
            extracted_data.get("certificate_id"),
            extracted_data.get("marks")
        ]):
            logger.warning(f"No meaningful data extracted from certificate: {file.filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract meaningful data from the certificate. Please ensure the image is clear and contains readable text."
            )
        
        # Verify the extracted data against the database
        verification_result = await verify_certificate_data(extracted_data, db, current_user.id)
        
        logger.info(f"Verification completed for file: {file.filename}, Status: {verification_result['status']}")
        return verification_result
        
    except Exception as e:
        logger.error(f"Error processing certificate: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing certificate: {str(e)}"
        )

# Admin endpoints
@app.get("/admin/verifications")
async def get_verification_history(
    page: int = 1,
    limit: int = 10,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get verification history for admin dashboard"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    query = db.query(VerificationLog)
    
    # Apply filters
    if status:
        query = query.filter(VerificationLog.status == status)
    
    if search:
        query = query.filter(
            VerificationLog.extracted_data.contains(search)
        )
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * limit
    verifications = query.offset(offset).limit(limit).all()
    
    return {
        "verifications": verifications,
        "total": total,
        "page": page,
        "total_pages": (total + limit - 1) // limit
    }

@app.get("/admin/trends")
async def get_forgery_trends(
    timeRange: str = "7d",
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get forgery trends data for charts"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Calculate date range
    from datetime import timedelta
    end_date = datetime.utcnow()
    
    if timeRange == "7d":
        start_date = end_date - timedelta(days=7)
    elif timeRange == "30d":
        start_date = end_date - timedelta(days=30)
    elif timeRange == "1y":
        start_date = end_date - timedelta(days=365)
    else:
        start_date = end_date - timedelta(days=7)
    
    # Get verification logs in date range
    logs = db.query(VerificationLog).filter(
        VerificationLog.created_at >= start_date,
        VerificationLog.created_at <= end_date
    ).all()
    
    # Group by date and status
    from collections import defaultdict
    daily_stats = defaultdict(lambda: {"VERIFIED": 0, "MISMATCH": 0, "FORGED": 0})
    
    for log in logs:
        date_key = log.created_at.date().isoformat()
        daily_stats[date_key][log.status] += 1
    
    # Prepare chart data
    dates = sorted(daily_stats.keys())
    verified_data = [daily_stats[date]["VERIFIED"] for date in dates]
    mismatch_data = [daily_stats[date]["MISMATCH"] for date in dates]
    forged_data = [daily_stats[date]["FORGED"] for date in dates]
    
    return {
        "labels": dates,
        "datasets": [
            {
                "label": "Verified",
                "data": verified_data,
                "borderColor": "rgb(34, 197, 94)",
                "backgroundColor": "rgba(34, 197, 94, 0.1)"
            },
            {
                "label": "Mismatch",
                "data": mismatch_data,
                "borderColor": "rgb(245, 158, 11)",
                "backgroundColor": "rgba(245, 158, 11, 0.1)"
            },
            {
                "label": "Forged",
                "data": forged_data,
                "borderColor": "rgb(239, 68, 68)",
                "backgroundColor": "rgba(239, 68, 68, 0.1)"
            }
        ]
    }

@app.get("/admin/blacklist")
async def get_blacklisted_certificates(
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get all blacklisted certificates"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    blacklisted = db.query(BlacklistedCertificate).all()
    return blacklisted

@app.post("/admin/blacklist")
async def add_to_blacklist(
    data: dict,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Add certificate to blacklist"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    certificate_id = data.get("certificate_id")
    reason = data.get("reason", "Manually blacklisted by admin")
    
    if not certificate_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certificate ID is required"
        )
    
    # Check if already blacklisted
    existing = db.query(BlacklistedCertificate).filter(
        BlacklistedCertificate.certificate_id == certificate_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certificate already blacklisted"
        )
    
    # Add to blacklist
    blacklisted = BlacklistedCertificate(
        certificate_id=certificate_id,
        reason=reason,
        blacklisted_by=current_user.username
    )
    
    db.add(blacklisted)
    db.commit()
    db.refresh(blacklisted)
    
    return blacklisted

@app.delete("/admin/blacklist/{certificate_id}")
async def remove_from_blacklist(
    certificate_id: str,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Remove certificate from blacklist"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    blacklisted = db.query(BlacklistedCertificate).filter(
        BlacklistedCertificate.certificate_id == certificate_id
    ).first()
    
    if not blacklisted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found in blacklist"
        )
    
    db.delete(blacklisted)
    db.commit()
    
    return {"message": "Certificate removed from blacklist"}

@app.post("/admin/blacklist/{certificate_id}")
async def blacklist_certificate(
    certificate_id: str,
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Blacklist a specific certificate ID"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Check if already blacklisted
    existing = db.query(BlacklistedCertificate).filter(
        BlacklistedCertificate.certificate_id == certificate_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certificate already blacklisted"
        )
    
    # Add to blacklist
    blacklisted = BlacklistedCertificate(
        certificate_id=certificate_id,
        reason="Blacklisted by admin",
        blacklisted_by=current_user.username
    )
    
    db.add(blacklisted)
    db.commit()
    db.refresh(blacklisted)
    
    return blacklisted

@app.get("/admin/stats")
async def get_admin_stats(
    current_user: User = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get admin dashboard statistics"""
    # Check if user is admin
    if not (current_user.username == "admin" or "admin" in current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Get counts
    total_verifications = db.query(VerificationLog).count()
    verified_count = db.query(VerificationLog).filter(VerificationLog.status == "VERIFIED").count()
    mismatch_count = db.query(VerificationLog).filter(VerificationLog.status == "MISMATCH").count()
    forged_count = db.query(VerificationLog).filter(VerificationLog.status == "FORGED").count()
    blacklisted_count = db.query(BlacklistedCertificate).count()
    
    forgery_rate = (forged_count / total_verifications * 100) if total_verifications > 0 else 0
    
    return {
        "total_verifications": total_verifications,
        "verified_count": verified_count,
        "mismatch_count": mismatch_count,
        "forged_count": forged_count,
        "blacklisted_count": blacklisted_count,
        "forgery_rate": round(forgery_rate, 2)
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
