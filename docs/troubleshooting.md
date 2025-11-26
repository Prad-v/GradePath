# Troubleshooting Guide

## Common Issues and Solutions

### Backend Issues

#### 1. OpenAI API Key Error
**Problem**: `Invalid API key` error

**Solution**:
- Check that `OPENAI_API_KEY` is set in `.env` file
- Verify the API key is valid and has credits
- Ensure no extra spaces or quotes around the key

#### 2. Port Already in Use
**Problem**: `Address already in use` error

**Solution**:
```bash
# Find process using port 8000
lsof -i :8000
# Kill the process or change port in .env
```

#### 3. Import Errors
**Problem**: `ModuleNotFoundError`

**Solution**:
```bash
cd backend
pip install -r requirements.txt
```

### Frontend Issues

#### 1. API Connection Failed
**Problem**: Cannot connect to backend

**Solution**:
- Verify backend is running on port 8000
- Check `VITE_API_URL` in `.env` matches backend URL
- Check CORS settings in backend

#### 2. Build Errors
**Problem**: TypeScript or build errors

**Solution**:
```bash
cd frontend
npm install
npm run build
```

### Docker Issues

#### 1. Container Won't Start
**Problem**: Container exits immediately

**Solution**:
```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Rebuild containers
docker-compose build --no-cache
docker-compose up
```

#### 2. Permission Denied
**Problem**: Permission errors in containers

**Solution**:
- Ensure Dockerfiles use non-root users (already configured)
- Check file permissions on mounted volumes

### Kubernetes/Helm Issues

#### 1. Helm Install Fails
**Problem**: Helm chart installation errors

**Solution**:
```bash
# Validate chart
helm lint ./helm

# Dry run
helm install gradepath ./helm --dry-run --debug

# Check namespace
kubectl get namespaces
```

#### 2. Pods Not Starting
**Problem**: Pods in CrashLoopBackOff

**Solution**:
```bash
# Check pod logs
kubectl logs -n gradepath <pod-name>

# Check pod events
kubectl describe pod -n gradepath <pod-name>

# Verify secrets
kubectl get secrets -n gradepath
```

### PDF Generation Issues

#### 1. PDF Generation Fails
**Problem**: PDF export returns error

**Solution**:
- Check WeasyPrint dependencies are installed
- Verify content is valid HTML
- Check backend logs for specific errors

### Performance Issues

#### 1. Slow API Responses
**Problem**: API takes too long to respond

**Solution**:
- Check OpenAI API rate limits
- Enable caching for syllabus/content
- Consider using faster OpenAI models (gpt-3.5-turbo)
- Scale backend replicas in Kubernetes

#### 2. High Memory Usage
**Problem**: Containers using too much memory

**Solution**:
- Adjust resource limits in Helm values
- Enable horizontal pod autoscaling
- Optimize PDF generation (smaller batches)

## Getting Help

1. Check logs:
   ```bash
   # Docker Compose
   docker-compose logs -f
   
   # Kubernetes
   kubectl logs -n gradepath -f <pod-name>
   ```

2. Verify environment variables:
   ```bash
   # Backend
   docker-compose exec backend env | grep OPENAI
   
   # Kubernetes
   kubectl get configmap -n gradepath
   kubectl get secrets -n gradepath
   ```

3. Test API directly:
   ```bash
   curl http://localhost:8000/health
   curl http://localhost:8000/api/syllabus?board=CBSE&grade=8&subject=Physics
   ```

4. Check network connectivity:
   ```bash
   # From frontend container
   docker-compose exec frontend ping backend
   
   # From backend container
   docker-compose exec backend curl http://localhost:8000/health
   ```

## Debug Mode

Enable debug logging:

```bash
# Backend
LOG_LEVEL=DEBUG docker-compose up backend

# Or in .env
LOG_LEVEL=DEBUG
```

## Reset Everything

If all else fails:

```bash
# Stop and remove containers
docker-compose down -v

# Remove images
docker-compose rm -f

# Clean build
make clean
make build-local
make deploy-local
```

