# CuddlyNest LYP API - Deployment Guide

## 🚀 Quick Deployment

### Prerequisites
- Docker and Docker Compose installed
- Git installed
- At least 1GB RAM available
- Ports 8000 and 6379 available
- External MySQL database access (for staging/production)

### One-Command Deployment

```bash
# Clone and start the application
git clone <repository-url>
cd lyp2.0
docker-compose up --build -d
```

That's it! The command will:
1. ✅ Build and start all services
2. ✅ Run in detached mode

### Verify Deployment
```bash
# Check service status
docker-compose ps

# Test API health
curl http://localhost:8000/health

# View logs if needed
docker-compose logs -f property-api
```

## 🔧 Manual Deployment

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd lyp2.0
```

### Step 2: Start Services
```bash
docker-compose up -d
```

### Step 3: Verify Deployment
```bash
# Check service status
docker-compose ps

# Test API health
curl http://localhost:8000/health

# View logs
docker-compose logs -f property-api
```

## 🌐 Access Points

Once deployed, access the following:

- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Metrics**: http://localhost:8000/metrics
- **Bootstrap Data**: http://localhost:8000/property_bootstrap

## 🔑 Authentication

All API calls require these headers:
```http
x-api-key: QfTjWnZr4u7x!A%D*G-KaNdRgUkXp2s5
Idempotency-Key: <unique-request-id>
```

## 🧪 Testing

### Run Test Suite
```bash
docker-compose exec property-api python -m pytest tests/ -v
```

### Test Individual Components
```bash
# Test specific test file
docker-compose exec property-api python -m pytest tests/test_final.py::TestFinalAPI::test_health_check -v

# Test with coverage
docker-compose exec property-api python -m pytest tests/ --cov=app --cov-report=html
```

## 📊 Monitoring

### Health Checks
```bash
# API health
curl http://localhost:8000/health

# Redis health
docker-compose exec redis redis-cli ping

# Database health (external)
# Check your external MySQL database connectivity
```

### Logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs property-api
docker-compose logs redis

# Follow logs in real-time
docker-compose logs -f property-api
```

### Metrics
```bash
curl http://localhost:8000/metrics | jq
```

## 🛠️ Configuration

### Environment Variables
The application uses these environment variables (set in docker-compose.yml):

```yaml
# Database Environment
DB_ENV=local  # or staging/production

# Database (auto-configured based on DB_ENV)
MYSQL_DB_HOST=localhost
MYSQL_DB_PORT=3306
MYSQL_DB_NAME=lyp_test_db
MYSQL_DB_USERNAME=root
MYSQL_DB_PASSWORD=

# Redis
REDIS_URL=redis://redis:6379/0

# API Keys
DEV_API_KEY=QfTjWnZr4u7x!A%D*G-KaNdRgUkXp2s5
STAGING_API_KEY=your-staging-api-key
PRODUCTION_API_KEY=your-production-api-key

# Repository
USE_FAKE_REPO=false
```

### Custom Configuration
To modify configuration:

1. **Edit docker-compose.yml** - Change environment variables
2. **Restart services** - `docker-compose restart property-api`

## 🔄 Updates

### Update Application
```bash
# Pull latest changes
git pull origin main

# Rebuild and restart
docker-compose up --build -d
```

### Update Dependencies
```bash
# Edit requirements.txt
# Then rebuild
docker-compose up --build -d
```

## 🗑️ Cleanup

### Stop Services
```bash
docker-compose down
```

### Remove All Data (WARNING: Deletes all data)
```bash
docker-compose down -v
```

### Complete Cleanup
```bash
# Stop and remove everything
docker-compose down -v --rmi all

# Remove volumes
docker volume prune
```

## 🐛 Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Check what's using the port
lsof -i :8000
lsof -i :3306
lsof -i :6379

# Kill the process or change ports in docker-compose.yml
```

#### 2. Docker Not Running
```bash
# Start Docker Desktop or Docker daemon
# On macOS: Open Docker Desktop
# On Linux: sudo systemctl start docker
```

#### 3. Database Connection Issues
```bash
# Check external database connectivity
# Verify DB_ENV, MYSQL_DB_HOST, MYSQL_DB_USERNAME, MYSQL_DB_PASSWORD in .env file
# Test connection to your external MySQL database
```

#### 4. Redis Connection Issues
```bash
# Check Redis logs
docker-compose logs redis

# Test Redis connection
docker-compose exec redis redis-cli ping
```

#### 5. API Not Responding
```bash
# Check API logs
docker-compose logs property-api

# Check if API is healthy
curl http://localhost:8000/health
```

### Debug Mode
```bash
# Run in debug mode with logs
docker-compose up

# Or run specific service in debug mode
docker-compose up property-api
```

## 🔒 Security Considerations

### Production Deployment
1. **Change default passwords** in docker-compose.yml
2. **Use strong JWT secret** - Generate a secure random string
3. **Use environment files** - Don't commit secrets to git
4. **Enable HTTPS** - Use reverse proxy (nginx/traefik)
5. **Restrict network access** - Use Docker networks
6. **Regular updates** - Keep dependencies updated

### Environment File Example
Create `.env` file:
```bash
# Database Environment
DB_ENV=local  # or staging/production

# Database Configuration
MYSQL_DB_HOST=localhost
MYSQL_DB_PORT=3306
MYSQL_DB_NAME=lyp_test_db
MYSQL_DB_USERNAME=root
MYSQL_DB_PASSWORD=

# API Keys
DEV_API_KEY=QfTjWnZr4u7x!A%D*G-KaNdRgUkXp2s5
STAGING_API_KEY=your-staging-api-key
PRODUCTION_API_KEY=your-production-api-key

# Repository
USE_FAKE_REPO=false
```

## 📈 Scaling

### Horizontal Scaling
```yaml
# Scale API instances
docker-compose up --scale property-api=3

# Use load balancer (nginx/traefik)
# Configure sticky sessions if needed
```

### Database Scaling
- Use external MySQL cluster for high availability
- Implement read replicas for read-heavy workloads
- Use Redis cluster for distributed caching

## 📞 Support

If you encounter issues:
1. Check the logs: `docker-compose logs`
2. Verify all services are running: `docker-compose ps`
3. Test individual components: `curl http://localhost:8000/health`
4. Review the documentation: `API_DOCUMENTATION.md` and `TECHNICAL_DOCUMENTATION.md`

---

**Deployment completed successfully! 🎉**
