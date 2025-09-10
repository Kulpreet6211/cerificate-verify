import cv2
import numpy as np
import pytesseract
from PIL import Image
import io
import fitz  # PyMuPDF for PDF processing
import re
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)

# Configure tesseract path (adjust for your system)
# For Windows, you might need to set the path to tesseract executable
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class CertificateOCRProcessor:
    def __init__(self):
        # Enhanced patterns for Punjab State Board certificates
        self.name_patterns = [
            # Direct name patterns
            r'name[:\s]*([A-Za-z\s]+?)(?:\s+Son/Daughter|$)',
            r'student[:\s]*name[:\s]*([A-Za-z\s]+?)(?:\s+Son/Daughter|$)',
            r'candidate[:\s]*name[:\s]*([A-Za-z\s]+?)(?:\s+Son/Daughter|$)',
            r'name\s*of\s*student[:\s]*([A-Za-z\s]+?)(?:\s+Son/Daughter|$)',
            # Punjab Board specific patterns
            r'This is to certify that\s+([A-Za-z\s]+?)\s+Son/Daughter',
            r'certify that\s+([A-Za-z\s]+?)\s+Son/Daughter',
        ]
        
        self.roll_patterns = [
            # General roll number patterns
            r'roll[:\s]*no[:\s]*([A-Za-z0-9]+)',
            r'roll[:\s]*number[:\s]*([A-Za-z0-9]+)',
            r'student[:\s]*id[:\s]*([A-Za-z0-9]+)',
            r'registration[:\s]*no[:\s]*([A-Za-z0-9]+)',
            # Punjab Board specific patterns
            r'PSBTE&IT\s+Sr\.\s*([0-9]+)',
            r'Registration\s+No\.\s*([0-9]+)',
            r'C\.S\.\s+No\.\s*:([0-9]+)',
        ]
        
        self.cert_id_patterns = [
            # General certificate ID patterns
            r'certificate[:\s]*id[:\s]*([A-Za-z0-9\-]+)',
            r'certificate[:\s]*no[:\s]*([A-Za-z0-9\-]+)',
            r'cert[:\s]*id[:\s]*([A-Za-z0-9\-]+)',
            r'document[:\s]*id[:\s]*([A-Za-z0-9\-]+)',
            # Punjab Board specific patterns
            r'PSBTE&IT\s+Sr\.\s*([0-9]+)',
            r'Registration\s+No\.\s*([0-9]+)',
            r'C\.S\.\s+No\.\s*:([0-9]+)',
        ]
        
        self.marks_patterns = [
            # General marks patterns
            r'marks[:\s]*([0-9]+\.?[0-9]*)',
            r'score[:\s]*([0-9]+\.?[0-9]*)',
            r'grade[:\s]*([A-F][\+\-]?)',
            r'percentage[:\s]*([0-9]+\.?[0-9]*)',
            r'total[:\s]*([0-9]+\.?[0-9]*)',
            # Punjab Board specific patterns
            r'securing\s+([0-9]+)\s+marks\s+out\s+of\s+([0-9]+)',
            r'([0-9]+)\s+marks\s+out\s+of\s+([0-9]+)\s+marks',
            r'Division\s+securing\s+([0-9]+)',
            r'First\s+Division\s+securing\s+([0-9]+)',
            r'Second\s+Division\s+securing\s+([0-9]+)',
            r'Third\s+Division\s+securing\s+([0-9]+)',
        ]
        
        # Course and institution patterns
        self.course_patterns = [
            r'course\s+in\s+([A-Za-z\s]+?)(?:\s+With\s+Honours|$)',
            r'Diploma\s+Course\s+in\s+([A-Za-z\s]+?)(?:\s+With\s+Honours|$)',
            r'Certificate\s+Course\s+in\s+([A-Za-z\s]+?)(?:\s+With\s+Honours|$)',
        ]
        
        self.institution_patterns = [
            r'at\s+the\s+([A-Za-z\s,]+?)(?:\s+has\s+successfully|$)',
            r'instructions\s+at\s+the\s+([A-Za-z\s,]+?)(?:\s+has\s+successfully|$)',
        ]
        
        # Father's name patterns
        self.father_name_patterns = [
            r'Son/Daughter/Wife\s+of\s+Shri\s+([A-Za-z\s]+?)(?:\s+who\s+having|$)',
            r'of\s+Shri\s+([A-Za-z\s]+?)(?:\s+who\s+having|$)',
        ]

    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for better OCR results with multiple techniques"""
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Resize image if too small (improves OCR accuracy)
        height, width = gray.shape
        if height < 1000 or width < 1000:
            scale_factor = max(1000/height, 1000/width)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
        
        # Apply bilateral filter to reduce noise while preserving edges
        filtered = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(filtered)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)
        
        # Apply adaptive thresholding with different methods
        # Method 1: Gaussian adaptive threshold
        thresh1 = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Method 2: Mean adaptive threshold
        thresh2 = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Method 3: Otsu's threshold
        _, thresh3 = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Combine different thresholding methods
        combined = cv2.bitwise_and(thresh1, thresh2)
        combined = cv2.bitwise_and(combined, thresh3)
        
        # Morphological operations to clean up the image
        # Remove small noise
        kernel_noise = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel_noise)
        
        # Fill small gaps in characters
        kernel_fill = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel_fill)
        
        return cleaned

    def extract_text_from_image(self, image: np.ndarray) -> str:
        """Extract text from image using multiple OCR approaches"""
        try:
            # Preprocess the image
            processed_image = self.preprocess_image(image)
            
            # Try multiple OCR configurations for better results
            texts = []
            
            # Configuration 1: Default with whitelist
            try:
                config1 = r'--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789:-\s().,/'
                text1 = pytesseract.image_to_string(processed_image, config=config1)
                if text1.strip():
                    texts.append(text1)
            except:
                pass
            
            # Configuration 2: Single text block
            try:
                config2 = r'--oem 3 --psm 7'
                text2 = pytesseract.image_to_string(processed_image, config=config2)
                if text2.strip():
                    texts.append(text2)
            except:
                pass
            
            # Configuration 3: Single word
            try:
                config3 = r'--oem 3 --psm 8'
                text3 = pytesseract.image_to_string(processed_image, config=config3)
                if text3.strip():
                    texts.append(text3)
            except:
                pass
            
            # Configuration 4: Single line
            try:
                config4 = r'--oem 3 --psm 7'
                text4 = pytesseract.image_to_string(processed_image, config=config4)
                if text4.strip():
                    texts.append(text4)
            except:
                pass
            
            # Configuration 5: Raw line without any specific page segmentation
            try:
                config5 = r'--oem 3 --psm 13'
                text5 = pytesseract.image_to_string(processed_image, config=config5)
                if text5.strip():
                    texts.append(text5)
            except:
                pass
            
            # Combine all texts and clean up
            combined_text = '\n'.join(texts)
            
            # Clean up common OCR errors
            cleaned_text = self.clean_ocr_text(combined_text)
            
            return cleaned_text
            
        except Exception as e:
            logger.error(f"Error in OCR text extraction: {str(e)}")
            return ""
    
    def clean_ocr_text(self, text: str) -> str:
        """Clean up common OCR errors and improve text quality"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Fix common OCR mistakes
        replacements = {
            '0': 'O',  # Common mistake in names
            '1': 'I',  # Common mistake in names
            '5': 'S',  # Common mistake in names
            '8': 'B',  # Common mistake in names
            '6': 'G',  # Common mistake in names
            '|': 'I',  # Common mistake
            'l': 'I',  # Common mistake
        }
        
        # Apply replacements only in specific contexts
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Only apply replacements to lines that look like names or contain specific patterns
            if any(keyword in line.lower() for keyword in ['name', 'certify', 'student', 'son/daughter']):
                for old, new in replacements.items():
                    line = line.replace(old, new)
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)

    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """Extract text from PDF"""
        try:
            # Open PDF document
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            text = ""
            
            # Extract text from all pages
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                text += page.get_text()
            
            pdf_document.close()
            return text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            return ""

    def extract_field_value(self, text: str, patterns: list) -> Optional[str]:
        """Extract field value using regex patterns"""
        text_lower = text.lower()
        
        for pattern in patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches:
                # Return the first match, cleaned up
                value = matches[0].strip()
                if value and len(value) > 1:  # Ensure it's not just a single character
                    return value
        
        return None

    def extract_certificate_data(self, text: str) -> Dict[str, Any]:
        """Extract certificate data from text with enhanced Punjab Board support"""
        extracted_data = {
            "name": None,
            "roll_number": None,
            "certificate_id": None,
            "marks": None,
            "course": None,
            "institution": None,
            "father_name": None,
            "division": None,
            "raw_text": text
        }
        
        # Extract name with multiple approaches
        name = self.extract_field_value(text, self.name_patterns)
        if name:
            # Clean up the name (remove extra spaces, common OCR errors)
            name = re.sub(r'\s+', ' ', name).strip()
            # Remove common prefixes/suffixes
            name = re.sub(r'^(Mr\.|Ms\.|Mrs\.|Dr\.|Prof\.)\s*', '', name, flags=re.IGNORECASE)
            name = re.sub(r'\s+(Jr\.|Sr\.|III|II|IV)$', '', name, flags=re.IGNORECASE)
            extracted_data["name"] = name
        
        # Extract roll number
        roll_number = self.extract_field_value(text, self.roll_patterns)
        if roll_number:
            extracted_data["roll_number"] = roll_number.upper()
        
        # Extract certificate ID (use roll number if no specific cert ID found)
        cert_id = self.extract_field_value(text, self.cert_id_patterns)
        if cert_id:
            extracted_data["certificate_id"] = cert_id.upper()
        elif roll_number:
            # Use roll number as certificate ID if no specific cert ID found
            extracted_data["certificate_id"] = roll_number.upper()
        
        # Extract marks with enhanced patterns
        marks = self.extract_marks_data(text)
        if marks:
            extracted_data["marks"] = marks
        
        # Extract course
        course = self.extract_field_value(text, self.course_patterns)
        if course:
            extracted_data["course"] = course.strip()
        
        # Extract institution
        institution = self.extract_field_value(text, self.institution_patterns)
        if institution:
            extracted_data["institution"] = institution.strip()
        
        # Extract father's name
        father_name = self.extract_field_value(text, self.father_name_patterns)
        if father_name:
            father_name = re.sub(r'\s+', ' ', father_name).strip()
            extracted_data["father_name"] = father_name
        
        # Extract division
        division_match = re.search(r'(First|Second|Third)\s+Division', text, re.IGNORECASE)
        if division_match:
            extracted_data["division"] = division_match.group(1).title()
        
        return extracted_data
    
    def extract_marks_data(self, text: str) -> Optional[Any]:
        """Extract marks data with enhanced pattern matching"""
        # Try to find marks patterns
        for pattern in self.marks_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                if isinstance(matches[0], tuple):
                    # Handle patterns that capture multiple groups (like "X marks out of Y")
                    if len(matches[0]) == 2:
                        obtained_marks = matches[0][0]
                        total_marks = matches[0][1]
                        try:
                            obtained = float(obtained_marks)
                            total = float(total_marks)
                            percentage = (obtained / total) * 100
                            return {
                                "obtained": obtained,
                                "total": total,
                                "percentage": round(percentage, 2)
                            }
                        except ValueError:
                            continue
                else:
                    # Handle single value patterns
                    marks_value = matches[0].strip()
                    try:
                        # Try to convert to float
                        if marks_value.replace('.', '').isdigit():
                            return float(marks_value)
                        else:
                            # Handle grade-based marks
                            return marks_value.upper()
                    except ValueError:
                        return marks_value
        
        return None

    def process_image_file(self, image_content: bytes) -> Dict[str, Any]:
        """Process image file and extract certificate data"""
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_content, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                logger.error("Could not decode image")
                return {}
            
            # Extract text using OCR
            text = self.extract_text_from_image(image)
            
            if not text.strip():
                logger.warning("No text extracted from image")
                return {}
            
            # Extract certificate data
            extracted_data = self.extract_certificate_data(text)
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error processing image file: {str(e)}")
            return {}

    def process_pdf_file(self, pdf_content: bytes) -> Dict[str, Any]:
        """Process PDF file and extract certificate data"""
        try:
            # Extract text from PDF
            text = self.extract_text_from_pdf(pdf_content)
            
            if not text.strip():
                logger.warning("No text extracted from PDF")
                return {}
            
            # Extract certificate data
            extracted_data = self.extract_certificate_data(text)
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error processing PDF file: {str(e)}")
            return {}

# Global instance
ocr_processor = CertificateOCRProcessor()

async def process_certificate_image(content: bytes, content_type: str) -> Optional[Dict[str, Any]]:
    """Main function to process certificate image or PDF"""
    try:
        if content_type.startswith("image/"):
            # Process as image
            extracted_data = ocr_processor.process_image_file(content)
        elif content_type == "application/pdf":
            # Process as PDF
            extracted_data = ocr_processor.process_pdf_file(content)
        else:
            logger.error(f"Unsupported content type: {content_type}")
            return None
        
        # Check if we extracted any meaningful data
        if not extracted_data:
            logger.warning("No data extracted from certificate")
            return None
            
        # Log what we extracted for debugging
        logger.info(f"Extracted data: {extracted_data}")
        
        # Check if we have at least some meaningful data
        has_meaningful_data = any([
            extracted_data.get("name"),
            extracted_data.get("roll_number"),
            extracted_data.get("certificate_id"),
            extracted_data.get("marks")
        ])
        
        if not has_meaningful_data:
            logger.warning("No meaningful data extracted from certificate")
            logger.warning(f"Raw text preview: {text[:500]}...")
            return None
        
        return extracted_data
        
    except Exception as e:
        logger.error(f"Error in process_certificate_image: {str(e)}")
        return None
