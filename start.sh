#!/bin/bash

# Certificate Verification System - Docker Startup Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_success "Docker is running"
}

# Function to check if Docker Compose is available
check_docker_compose() {
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose and try again."
        exit 1
    fi
    print_success "Docker Compose is available"
}

# Function to create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    mkdir -p uploads logs ssl
    print_success "Directories created"
}

# Function to start services
start_services() {
    local mode=$1
    
    if [ "$mode" = "dev" ]; then
        print_status "Starting development environment..."
        docker-compose -f docker-compose.dev.yml up -d
    else
        print_status "Starting production environment..."
        docker-compose up -d
    fi
    
    print_success "Services started"
}

# Function to wait for services to be ready
wait_for_services() {
    print_status "Waiting for services to be ready..."
    
    # Wait for database
    print_status "Waiting for database..."
    timeout=60
    while ! docker-compose exec postgres pg_isready -U postgres > /dev/null 2>&1; do
        sleep 2
        timeout=$((timeout - 2))
        if [ $timeout -le 0 ]; then
            print_error "Database failed to start within 60 seconds"
            exit 1
        fi
    done
    print_success "Database is ready"
    
    # Wait for backend
    print_status "Waiting for backend..."
    timeout=60
    while ! curl -f http://localhost:8000/health > /dev/null 2>&1; do
        sleep 2
        timeout=$((timeout - 2))
        if [ $timeout -le 0 ]; then
            print_error "Backend failed to start within 60 seconds"
            exit 1
        fi
    done
    print_success "Backend is ready"
    
    # Wait for frontend
    print_status "Waiting for frontend..."
    timeout=60
    while ! curl -f http://localhost:3000 > /dev/null 2>&1; do
        sleep 2
        timeout=$((timeout - 2))
        if [ $timeout -le 0 ]; then
            print_error "Frontend failed to start within 60 seconds"
            exit 1
        fi
    done
    print_success "Frontend is ready"
}

# Function to show service information
show_info() {
    echo ""
    print_success "Certificate Verification System is running!"
    echo ""
    echo "🌐 Frontend: http://localhost:3000"
    echo "🔧 Backend API: http://localhost:8000"
    echo "📚 API Documentation: http://localhost:8000/docs"
    echo "🗄️  Database: localhost:5432"
    echo ""
    echo "👤 Default Admin Credentials:"
    echo "   Username: admin"
    echo "   Email: admin@example.com"
    echo "   Password: admin123"
    echo ""
    echo "👤 Default Test User:"
    echo "   Username: testuser"
    echo "   Email: test@example.com"
    echo "   Password: test123"
    echo ""
    echo "📋 Useful Commands:"
    echo "   View logs: docker-compose logs -f"
    echo "   Stop services: docker-compose down"
    echo "   Restart services: docker-compose restart"
    echo ""
}

# Function to show help
show_help() {
    echo "Certificate Verification System - Docker Startup Script"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  dev, development    Start in development mode"
    echo "  prod, production    Start in production mode (default)"
    echo "  stop                Stop all services"
    echo "  restart             Restart all services"
    echo "  logs                Show logs"
    echo "  status              Show service status"
    echo "  clean               Clean up containers and volumes"
    echo "  help, -h, --help    Show this help message"
    echo ""
}

# Main script logic
main() {
    case "${1:-prod}" in
        "dev"|"development")
            print_status "Starting in development mode..."
            check_docker
            check_docker_compose
            create_directories
            start_services "dev"
            wait_for_services
            show_info
            ;;
        "prod"|"production")
            print_status "Starting in production mode..."
            check_docker
            check_docker_compose
            create_directories
            start_services "prod"
            wait_for_services
            show_info
            ;;
        "stop")
            print_status "Stopping services..."
            docker-compose down
            docker-compose -f docker-compose.dev.yml down
            print_success "Services stopped"
            ;;
        "restart")
            print_status "Restarting services..."
            docker-compose restart
            print_success "Services restarted"
            ;;
        "logs")
            docker-compose logs -f
            ;;
        "status")
            docker-compose ps
            ;;
        "clean")
            print_warning "This will remove all containers, volumes, and data. Are you sure? (y/N)"
            read -r response
            if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
                print_status "Cleaning up..."
                docker-compose down -v --rmi all
                docker-compose -f docker-compose.dev.yml down -v --rmi all
                docker system prune -f
                print_success "Cleanup completed"
            else
                print_status "Cleanup cancelled"
            fi
            ;;
        "help"|"-h"|"--help")
            show_help
            ;;
        *)
            print_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"
