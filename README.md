# Certificate Verification System

A FastAPI-based web application for verifying certificates using OCR (Optical Character Recognition) and database comparison.

## Features

### Backend Features
- **Certificate Upload**: Upload certificate images (JPEG, PNG) or PDF files
- **OCR Processing**: Extract text using Tesseract OCR and OpenCV
- **Data Extraction**: Automatically extract Name, Roll Number, Certificate ID, and Marks
- **Database Verification**: Compare extracted data with PostgreSQL database
- **Verification Status**: Returns VERIFIED, MISMATCH, or FORGED status
- **JWT Authentication**: Secure user authentication with JWT tokens
- **RESTful API**: Clean and well-documented API endpoints

### Frontend Features
- **🎨 Modern UI**: Beautiful, responsive design with Tailwind CSS
- **📁 Drag & Drop Upload**: Intuitive file upload with visual feedback
- **🔐 User Authentication**: Secure login/registration system
- **📊 Real-time Results**: Live verification status with detailed analysis
- **📱 Responsive Design**: Works perfectly on all devices
- **⚡ Fast Performance**: Optimized React components with hooks

## API Endpoints

### Authentication
- `POST /register` - Register a new user
- `POST /login` - Login and get JWT token
- `GET /me` - Get current user information

### Certificate Management
- `POST /certificates` - Create a new certificate record
- `GET /certificates` - Get all certificates
- `GET /certificates/{certificate_id}` - Get specific certificate

### Verification
- `POST /upload_certificate` - Upload and verify a certificate

### Utility
- `GET /health` - Health check endpoint

## Setup Instructions

### Prerequisites

- Python 3.11+
- PostgreSQL 12+
- Tesseract OCR
- Node.js 16+ (for frontend)
- Docker (optional)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd certificate_verify
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Tesseract OCR**
   
   **Ubuntu/Debian:**
   ```bash
   sudo apt-get install tesseract-ocr tesseract-ocr-eng
   ```
   
   **Windows:**
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Add to PATH or update the path in `ocr_service.py`
   
   **macOS:**
   ```bash
   brew install tesseract
   ```

5. **Setup PostgreSQL database**
   ```bash
   # Create database
   createdb certificate_verify
   
   # Or using psql
   psql -U postgres
   CREATE DATABASE certificate_verify;
   ```

6. **Configure environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your database credentials and secret key
   ```

7. **Run the application**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### Frontend Setup

1. **Navigate to frontend directory**
   ```bash
   cd frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Start development server**
   ```bash
   npm start
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000

### Docker Setup

1. **Backend only (Recommended for development)**
   ```bash
   docker-compose up --build
   ```

2. **Full stack (Backend + Frontend)**
   ```bash
   docker-compose -f docker-compose.full.yml up --build
   ```

3. **Using Docker only**
   ```bash
   # Build the backend image
   docker build -t certificate-verify .
   
   # Run with PostgreSQL
   docker run -d --name postgres -e POSTGRES_PASSWORD=password -e POSTGRES_DB=certificate_verify -p 5432:5432 postgres:15
   
   # Run the backend application
   docker run -d --name app --link postgres -p 8000:8000 -e DATABASE_URL=postgresql://postgres:password@postgres:5432/certificate_verify certificate-verify
   ```

## Usage

### 1. Register a User
```bash
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@example.com",
    "password": "password123"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password123"
  }'
```

### 3. Create Certificate Records
```bash
curl -X POST "http://localhost:8000/certificates" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "roll_number": "CS2023001",
    "certificate_id": "CERT-2023-001",
    "marks": 85.5
  }'
```

### 4. Upload and Verify Certificate
```bash
curl -X POST "http://localhost:8000/upload_certificate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@certificate.jpg"
```

### 5. Test Fuzzy Matching
```bash
# Run the fuzzy matching test suite
python test_fuzzy_matching.py

# Create a sample certificate for testing
python create_sample_certificate.py
```

## API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Verification Logic

The system performs the following verification steps:

1. **OCR Processing**: Extract text from uploaded image/PDF
2. **Data Extraction**: Parse Name, Roll Number, Certificate ID, and Marks
3. **Fuzzy Matching**: Compare extracted data with all database records using advanced similarity algorithms
4. **Weighted Scoring**: Calculate match confidence using weighted field comparison:
   - Name: 30% weight
   - Roll Number: 25% weight  
   - Certificate ID: 25% weight
   - Marks: 20% weight
5. **Status Determination**:
   - **VERIFIED**: Score ≥ 85% (High confidence match)
   - **MISMATCH**: Score 60-84% (Partial match with some discrepancies)
   - **FORGED**: Score < 60% (No significant match found)

### Fuzzy Matching Features

- **Multiple Similarity Algorithms**: Uses Sequence Matcher, Jaccard similarity, and Levenshtein distance
- **OCR Error Tolerance**: Handles common OCR mistakes (0/O, 1/l, etc.)
- **Partial Matching**: Works with incomplete or slightly different data
- **Field-by-Field Analysis**: Provides detailed similarity scores for each field
- **Intelligent Scoring**: Weighted combination of different similarity measures

## Configuration

### Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: JWT secret key (change in production!)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token expiration time
- `DEBUG`: Enable debug mode
- `LOG_LEVEL`: Logging level

### OCR Configuration

The system uses multiple regex patterns to extract certificate data. You can modify the patterns in `ocr_service.py` to match your certificate format.

## Security Considerations

- Change the default SECRET_KEY in production
- Use HTTPS in production
- Implement rate limiting
- Add input validation and sanitization
- Use environment variables for sensitive data
- Regular security updates

## Troubleshooting

### Common Issues

1. **Tesseract not found**
   - Install Tesseract OCR
   - Update the path in `ocr_service.py` if needed

2. **Database connection errors**
   - Check PostgreSQL is running
   - Verify DATABASE_URL in .env

3. **OCR accuracy issues**
   - Ensure clear, high-resolution images
   - Check image orientation
   - Verify text is readable

4. **Import errors**
   - Install all dependencies: `pip install -r requirements.txt`
   - Check Python version compatibility

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.
