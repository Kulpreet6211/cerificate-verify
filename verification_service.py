from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List, Tuple
import logging
from difflib import SequenceMatcher
import re
from models import Certificate

logger = logging.getLogger(__name__)

class CertificateVerifier:
    def __init__(self):
        # Updated thresholds as requested
        self.verified_threshold = 0.85  # 85% for VERIFIED
        self.mismatch_threshold = 0.60  # 60% for MISMATCH (60-84%)
        # Below 60% = FORGED

    def calculate_fuzzy_score(self, extracted_data: Dict[str, Any], db_certificate: Certificate) -> float:
        """Calculate fuzzy matching score between extracted data and database certificate"""
        scores = []
        weights = []
        
        # Name matching (weight: 0.3)
        if extracted_data.get("name") and db_certificate.name:
            name_score = self._calculate_string_similarity(
                extracted_data["name"], 
                db_certificate.name
            )
            scores.append(name_score)
            weights.append(0.3)
        
        # Roll number matching (weight: 0.25)
        if extracted_data.get("roll_number") and db_certificate.roll_number:
            roll_score = self._calculate_string_similarity(
                extracted_data["roll_number"].upper(), 
                db_certificate.roll_number.upper()
            )
            scores.append(roll_score)
            weights.append(0.25)
        
        # Certificate ID matching (weight: 0.25)
        if extracted_data.get("certificate_id") and db_certificate.certificate_id:
            cert_id_score = self._calculate_string_similarity(
                extracted_data["certificate_id"].upper(), 
                db_certificate.certificate_id.upper()
            )
            scores.append(cert_id_score)
            weights.append(0.25)
        
        # Marks matching (weight: 0.2)
        if extracted_data.get("marks") and db_certificate.marks:
            marks_score = self._calculate_marks_similarity(
                extracted_data["marks"], 
                db_certificate.marks
            )
            scores.append(marks_score)
            weights.append(0.2)
        
        # If no fields to compare, return 0
        if not scores:
            return 0.0
        
        # Calculate weighted average
        total_weight = sum(weights)
        weighted_score = sum(score * weight for score, weight in zip(scores, weights))
        
        return weighted_score / total_weight if total_weight > 0 else 0.0

    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings using multiple methods"""
        if not str1 or not str2:
            return 0.0
        
        # Normalize strings
        str1 = str1.strip().lower()
        str2 = str2.strip().lower()
        
        # Exact match
        if str1 == str2:
            return 1.0
        
        # Sequence similarity using difflib
        sequence_similarity = SequenceMatcher(None, str1, str2).ratio()
        
        # Word-based similarity
        words1 = set(str1.split())
        words2 = set(str2.split())
        
        if not words1 or not words2:
            return sequence_similarity
        
        # Jaccard similarity
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        jaccard_similarity = len(intersection) / len(union) if union else 0
        
        # Levenshtein-based similarity (approximate)
        levenshtein_similarity = self._levenshtein_similarity(str1, str2)
        
        # Weighted combination of different similarity measures
        final_score = (
            sequence_similarity * 0.4 +
            jaccard_similarity * 0.3 +
            levenshtein_similarity * 0.3
        )
        
        return min(final_score, 1.0)  # Cap at 1.0

    def _levenshtein_similarity(self, str1: str, str2: str) -> float:
        """Calculate Levenshtein distance-based similarity"""
        if len(str1) < len(str2):
            return self._levenshtein_similarity(str2, str1)
        
        if len(str2) == 0:
            return 0.0
        
        previous_row = list(range(len(str2) + 1))
        for i, c1 in enumerate(str1):
            current_row = [i + 1]
            for j, c2 in enumerate(str2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        max_len = max(len(str1), len(str2))
        distance = previous_row[-1]
        return 1.0 - (distance / max_len) if max_len > 0 else 1.0

    def _calculate_marks_similarity(self, extracted_marks: Any, db_marks: float) -> float:
        """Calculate similarity between extracted marks and database marks"""
        try:
            # Convert extracted marks to float
            if isinstance(extracted_marks, str):
                # Remove any non-numeric characters except decimal point and minus
                numeric_part = re.sub(r'[^\d.\-]', '', extracted_marks)
                if numeric_part:
                    extracted_marks = float(numeric_part)
                else:
                    return 0.0
            
            if not isinstance(extracted_marks, (int, float)):
                return 0.0
            
            # Calculate percentage difference
            if db_marks == 0:
                return 1.0 if extracted_marks == 0 else 0.0
            
            percentage_diff = abs(extracted_marks - db_marks) / db_marks
            
            # Convert to similarity score (0-1)
            if percentage_diff <= 0.01:  # Within 1%
                return 1.0
            elif percentage_diff <= 0.05:  # Within 5%
                return 0.9
            elif percentage_diff <= 0.1:  # Within 10%
                return 0.8
            elif percentage_diff <= 0.2:  # Within 20%
                return 0.6
            else:
                return max(0.0, 1.0 - percentage_diff)
                
        except (ValueError, TypeError, ZeroDivisionError):
            return 0.0

    def find_best_match(self, extracted_data: Dict[str, Any], db: Session) -> Tuple[Optional[Certificate], float]:
        """Find the best matching certificate using fuzzy matching"""
        all_certificates = db.query(Certificate).all()
        
        if not all_certificates:
            return None, 0.0
        
        best_match = None
        best_score = 0.0
        
        for certificate in all_certificates:
            score = self.calculate_fuzzy_score(extracted_data, certificate)
            if score > best_score:
                best_score = score
                best_match = certificate
        
        return best_match, best_score

    def determine_status(self, score: float) -> str:
        """Determine verification status based on score"""
        if score >= self.verified_threshold:  # >= 85%
            return "VERIFIED"
        elif score >= self.mismatch_threshold:  # 60-84%
            return "MISMATCH"
        else:  # < 60%
            return "FORGED"

    def verify_certificate(self, extracted_data: Dict[str, Any], db: Session) -> Dict[str, Any]:
        """Main verification logic with fuzzy matching and scoring"""
        try:
            logger.info(f"Starting verification for extracted data: {extracted_data}")
            
            # Find the best matching certificate using fuzzy matching
            best_match, best_score = self.find_best_match(extracted_data, db)
            
            # Determine status based on score
            status = self.determine_status(best_score)
            
            # Prepare detailed match information
            match_details = {
                "status": status,
                "extracted_data": extracted_data,
                "database_match": best_match,
                "confidence_score": best_score,
                "score_percentage": round(best_score * 100, 2)
            }
            
            # Add detailed field-by-field analysis if we have a match
            if best_match:
                field_analysis = self._analyze_field_matches(extracted_data, best_match)
                match_details["field_analysis"] = field_analysis
            
            logger.info(f"Verification result: {status} (Score: {best_score:.2f})")
            
            return match_details
            
        except Exception as e:
            logger.error(f"Error in certificate verification: {str(e)}")
            return {
                "status": "ERROR",
                "extracted_data": extracted_data,
                "database_match": None,
                "confidence_score": 0.0,
                "score_percentage": 0.0,
                "error": str(e)
            }

    def _analyze_field_matches(self, extracted_data: Dict[str, Any], db_certificate: Certificate) -> Dict[str, Any]:
        """Analyze individual field matches for detailed reporting"""
        analysis = {}
        
        # Name analysis
        if extracted_data.get("name") and db_certificate.name:
            name_score = self._calculate_string_similarity(
                extracted_data["name"], 
                db_certificate.name
            )
            analysis["name"] = {
                "extracted": extracted_data["name"],
                "database": db_certificate.name,
                "similarity": round(name_score * 100, 2),
                "match": name_score >= 0.8
            }
        
        # Roll number analysis
        if extracted_data.get("roll_number") and db_certificate.roll_number:
            roll_score = self._calculate_string_similarity(
                extracted_data["roll_number"].upper(), 
                db_certificate.roll_number.upper()
            )
            analysis["roll_number"] = {
                "extracted": extracted_data["roll_number"],
                "database": db_certificate.roll_number,
                "similarity": round(roll_score * 100, 2),
                "match": roll_score >= 0.8
            }
        
        # Certificate ID analysis
        if extracted_data.get("certificate_id") and db_certificate.certificate_id:
            cert_id_score = self._calculate_string_similarity(
                extracted_data["certificate_id"].upper(), 
                db_certificate.certificate_id.upper()
            )
            analysis["certificate_id"] = {
                "extracted": extracted_data["certificate_id"],
                "database": db_certificate.certificate_id,
                "similarity": round(cert_id_score * 100, 2),
                "match": cert_id_score >= 0.8
            }
        
        # Marks analysis
        if extracted_data.get("marks") and db_certificate.marks:
            marks_score = self._calculate_marks_similarity(
                extracted_data["marks"], 
                db_certificate.marks
            )
            analysis["marks"] = {
                "extracted": extracted_data["marks"],
                "database": db_certificate.marks,
                "similarity": round(marks_score * 100, 2),
                "match": marks_score >= 0.8
            }
        
        return analysis

# Global instance
certificate_verifier = CertificateVerifier()

async def verify_certificate_data(extracted_data: Dict[str, Any], db: Session, user_id: int = None) -> Dict[str, Any]:
    """Main function to verify certificate data against database"""
    try:
        logger.info(f"Verifying certificate data: {extracted_data}")
        
        # Perform verification
        result = certificate_verifier.verify_certificate(extracted_data, db)
        
        # Log verification attempt
        from models import VerificationLog
        verification_log = VerificationLog(
            extracted_data=extracted_data,
            status=result["status"],
            confidence_score=result["confidence_score"],
            score_percentage=result["score_percentage"],
            database_match_id=result["database_match"].id if result["database_match"] else None,
            user_id=user_id
        )
        db.add(verification_log)
        db.commit()
        
        logger.info(f"Verification result: {result['status']} (confidence: {result['confidence_score']:.2f})")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in verify_certificate_data: {str(e)}")
        return {
            "status": "ERROR",
            "extracted_data": extracted_data,
            "database_match": None,
            "confidence_score": 0.0,
            "score_percentage": 0.0,
            "error": str(e)
        }
