# Docker Setup Guide

This guide explains how to run the Certificate Verification System using Docker Compose with FastAPI backend, PostgreSQL database, and React frontend.

## Quick Start

### Production Setup
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Development Setup
```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop services
docker-compose -f docker-compose.dev.yml down
```

## Services Overview

### 1. PostgreSQL Database
- **Container**: `certificate_verify_db`
- **Port**: 5432
- **Database**: `certificate_verify`
- **User**: `postgres`
- **Password**: `password`
- **Features**:
  - Automatic database initialization
  - Sample data creation
  - Health checks
  - Data persistence

### 2. FastAPI Backend
- **Container**: `certificate_verify_backend`
- **Port**: 8000
- **Features**:
  - OCR processing with Tesseract
  - JWT authentication
  - File upload handling
  - Admin API endpoints
  - Health checks

### 3. React Frontend
- **Container**: `certificate_verify_frontend`
- **Port**: 3000 (dev) / 80 (prod)
- **Features**:
  - Modern React UI
  - File upload interface
  - Admin dashboard
  - Real-time verification results

### 4. Redis (Optional)
- **Container**: `certificate_verify_redis`
- **Port**: 6379
- **Features**:
  - Session storage
  - Caching
  - Background job queues

### 5. Nginx (Production)
- **Container**: `certificate_verify_nginx`
- **Port**: 80/443
- **Features**:
  - Reverse proxy
  - Load balancing
  - SSL termination
  - Rate limiting

## Configuration

### Environment Variables

#### Backend (.env)
```env
DATABASE_URL=postgresql://postgres:password@postgres:5432/certificate_verify
SECRET_KEY=your-secret-key-change-this-in-production
DEBUG=True
LOG_LEVEL=INFO
```

#### Frontend (.env)
```env
REACT_APP_API_URL=http://localhost:8000
NODE_ENV=production
```

### Database Configuration

The database is automatically initialized with:
- Sample users (admin, testuser)
- Sample certificates
- Sample verification logs
- Database views and functions
- Performance indexes

## Usage

### Accessing the Application

1. **Frontend**: http://localhost:3000
2. **Backend API**: http://localhost:8000
3. **API Documentation**: http://localhost:8000/docs
4. **Database**: localhost:5432

### Default Credentials

- **Admin User**: 
  - Username: `admin`
  - Email: `admin@example.com`
  - Password: `admin123`

- **Test User**:
  - Username: `testuser`
  - Email: `test@example.com`
  - Password: `test123`

### Sample Certificates

The system comes with pre-loaded sample certificates:
- John Doe (CERT-2023-001)
- Jane Smith (CERT-2023-002)
- Bob Johnson (CERT-2023-003)
- Alice Williams (CERT-2023-004)
- Charlie Brown (CERT-2023-005)

## Development

### Development Mode

Use the development compose file for hot reloading:

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# View specific service logs
docker-compose -f docker-compose.dev.yml logs -f backend
docker-compose -f docker-compose.dev.yml logs -f frontend

# Execute commands in containers
docker-compose -f docker-compose.dev.yml exec backend bash
docker-compose -f docker-compose.dev.yml exec frontend sh
```

### Making Changes

1. **Backend Changes**: Files are mounted as volumes, changes are reflected immediately
2. **Frontend Changes**: Hot reloading enabled, changes appear instantly
3. **Database Changes**: Restart the postgres service to apply schema changes

### Debugging

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres

# Access container shell
docker-compose exec backend bash
docker-compose exec frontend sh
docker-compose exec postgres psql -U postgres -d certificate_verify
```

## Production Deployment

### Using Nginx (Recommended)

```bash
# Start with Nginx
docker-compose --profile production up -d

# Access via Nginx
# Frontend: http://localhost
# API: http://localhost/api/
```

### Environment Configuration

1. **Update secrets**:
   ```bash
   # Generate new secret key
   openssl rand -hex 32
   
   # Update docker-compose.yml
   SECRET_KEY=your-generated-secret-key
   ```

2. **Configure SSL**:
   ```bash
   # Place SSL certificates
   mkdir ssl
   cp your-cert.pem ssl/cert.pem
   cp your-key.pem ssl/key.pem
   ```

3. **Set production environment**:
   ```bash
   # Update environment variables
   DEBUG=False
   NODE_ENV=production
   ```

### Scaling

```bash
# Scale backend services
docker-compose up -d --scale backend=3

# Scale with load balancer
docker-compose --profile production up -d
```

## Maintenance

### Database Backup

```bash
# Backup database
docker-compose exec postgres pg_dump -U postgres certificate_verify > backup.sql

# Restore database
docker-compose exec -T postgres psql -U postgres certificate_verify < backup.sql
```

### Log Management

```bash
# View log files
docker-compose exec backend ls -la /app/logs

# Clean old logs
docker-compose exec backend find /app/logs -name "*.log" -mtime +7 -delete
```

### Updates

```bash
# Pull latest images
docker-compose pull

# Rebuild and restart
docker-compose up -d --build

# Update specific service
docker-compose up -d --build backend
```

## Troubleshooting

### Common Issues

1. **Port conflicts**:
   ```bash
   # Check port usage
   netstat -tulpn | grep :8000
   netstat -tulpn | grep :3000
   netstat -tulpn | grep :5432
   ```

2. **Database connection issues**:
   ```bash
   # Check database status
   docker-compose exec postgres pg_isready -U postgres
   
   # Check database logs
   docker-compose logs postgres
   ```

3. **File upload issues**:
   ```bash
   # Check upload directory permissions
   docker-compose exec backend ls -la /app/uploads
   
   # Check disk space
   docker-compose exec backend df -h
   ```

4. **Memory issues**:
   ```bash
   # Check container resource usage
   docker stats
   
   # Increase memory limits in docker-compose.yml
   ```

### Health Checks

```bash
# Check service health
docker-compose ps

# Test API health
curl http://localhost:8000/health

# Test frontend
curl http://localhost:3000
```

### Cleanup

```bash
# Remove all containers and volumes
docker-compose down -v

# Remove all images
docker-compose down --rmi all

# Clean up unused resources
docker system prune -a
```

## Security Considerations

1. **Change default passwords**
2. **Use strong secret keys**
3. **Enable SSL in production**
4. **Configure firewall rules**
5. **Regular security updates**
6. **Monitor logs for suspicious activity**

## Monitoring

### Health Checks

All services include health checks:
- Database: `pg_isready`
- Backend: HTTP health endpoint
- Frontend: HTTP response check
- Redis: `redis-cli ping`

### Logging

- Application logs: `/app/logs`
- Nginx logs: `/var/log/nginx/`
- Container logs: `docker-compose logs`

### Metrics

- Container resource usage: `docker stats`
- Database performance: PostgreSQL logs
- API performance: FastAPI logs
- Frontend performance: Browser dev tools
