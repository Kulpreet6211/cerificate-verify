-- Database initialization script for Certificate Verification System
-- This script runs when the PostgreSQL container starts for the first time

-- Create database if it doesn't exist (this is handled by POSTGRES_DB env var)
-- CREATE DATABASE certificate_verify;

-- Connect to the certificate_verify database
\c certificate_verify;

-- Create extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create indexes for better performance
-- These will be created when the tables are created by SQLAlchemy

-- Insert sample data for testing
-- Note: This will be handled by the application's sample data creation

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE certificate_verify TO postgres;

-- Create a view for verification statistics
CREATE OR REPLACE VIEW verification_stats AS
SELECT 
    status,
    COUNT(*) as count,
    ROUND(AVG(confidence_score), 2) as avg_confidence,
    ROUND(AVG(score_percentage), 2) as avg_score_percentage,
    DATE(created_at) as verification_date
FROM verification_logs 
GROUP BY status, DATE(created_at)
ORDER BY verification_date DESC;

-- Create a view for daily verification trends
CREATE OR REPLACE VIEW daily_verification_trends AS
SELECT 
    DATE(created_at) as date,
    COUNT(*) as total_verifications,
    COUNT(CASE WHEN status = 'VERIFIED' THEN 1 END) as verified_count,
    COUNT(CASE WHEN status = 'MISMATCH' THEN 1 END) as mismatch_count,
    COUNT(CASE WHEN status = 'FORGED' THEN 1 END) as forged_count,
    ROUND(
        COUNT(CASE WHEN status = 'FORGED' THEN 1 END) * 100.0 / COUNT(*), 
        2
    ) as forgery_rate
FROM verification_logs 
GROUP BY DATE(created_at)
ORDER BY date DESC;

-- Create a function to get verification summary
CREATE OR REPLACE FUNCTION get_verification_summary()
RETURNS TABLE(
    total_verifications bigint,
    verified_count bigint,
    mismatch_count bigint,
    forged_count bigint,
    forgery_rate numeric
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*) as total_verifications,
        COUNT(CASE WHEN status = 'VERIFIED' THEN 1 END) as verified_count,
        COUNT(CASE WHEN status = 'MISMATCH' THEN 1 END) as mismatch_count,
        COUNT(CASE WHEN status = 'FORGED' THEN 1 END) as forged_count,
        ROUND(
            COUNT(CASE WHEN status = 'FORGED' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 
            2
        ) as forgery_rate
    FROM verification_logs;
END;
$$ LANGUAGE plpgsql;

-- Create a function to clean up old verification logs
CREATE OR REPLACE FUNCTION cleanup_old_verification_logs(days_to_keep integer DEFAULT 90)
RETURNS integer AS $$
DECLARE
    deleted_count integer;
BEGIN
    DELETE FROM verification_logs 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '1 day' * days_to_keep;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Create a trigger to automatically update updated_at columns
-- This will be added to tables when they are created

-- Insert some sample data for development
INSERT INTO users (username, email, hashed_password, is_active) VALUES 
('admin', 'admin@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HSKzK2K', true),
('testuser', 'test@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HSKzK2K', true)
ON CONFLICT (username) DO NOTHING;

-- Insert sample certificates
INSERT INTO certificates (name, roll_number, certificate_id, marks) VALUES 
('John Doe', 'CS2023001', 'CERT-2023-001', 85.5),
('Jane Smith', 'CS2023002', 'CERT-2023-002', 92.0),
('Bob Johnson', 'CS2023003', 'CERT-2023-003', 78.5),
('Alice Williams', 'CS2023004', 'CERT-2023-004', 88.0),
('Charlie Brown', 'CS2023005', 'CERT-2023-005', 76.0)
ON CONFLICT (certificate_id) DO NOTHING;

-- Create some sample verification logs
INSERT INTO verification_logs (extracted_data, status, confidence_score, score_percentage, database_match_id, user_id) VALUES 
('{"name": "John Doe", "roll_number": "CS2023001", "certificate_id": "CERT-2023-001", "marks": 85.5}', 'VERIFIED', 0.95, 95.0, 1, 1),
('{"name": "Jane Smith", "roll_number": "CS2023002", "certificate_id": "CERT-2023-002", "marks": 92.0}', 'VERIFIED', 0.92, 92.0, 2, 1),
('{"name": "Bob Johnson", "roll_number": "CS2023003", "certificate_id": "CERT-2023-003", "marks": 78.5}', 'VERIFIED', 0.88, 88.0, 3, 1),
('{"name": "Unknown Person", "roll_number": "CS2099999", "certificate_id": "CERT-2023-999", "marks": 95.0}', 'FORGED', 0.15, 15.0, NULL, 1),
('{"name": "Alice Williams", "roll_number": "CS2023004", "certificate_id": "CERT-2023-004", "marks": 85.0}', 'MISMATCH', 0.75, 75.0, 4, 1)
ON CONFLICT DO NOTHING;

-- Create some sample blacklisted certificates
INSERT INTO blacklisted_certificates (certificate_id, reason, blacklisted_by) VALUES 
('CERT-2023-999', 'Suspected forgery', 'admin'),
('CERT-2023-888', 'Invalid certificate format', 'admin')
ON CONFLICT (certificate_id) DO NOTHING;

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_verification_logs_status ON verification_logs(status);
CREATE INDEX IF NOT EXISTS idx_verification_logs_created_at ON verification_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_verification_logs_user_id ON verification_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_certificates_certificate_id ON certificates(certificate_id);
CREATE INDEX IF NOT EXISTS idx_certificates_roll_number ON certificates(roll_number);
CREATE INDEX IF NOT EXISTS idx_blacklisted_certificates_certificate_id ON blacklisted_certificates(certificate_id);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO postgres;
