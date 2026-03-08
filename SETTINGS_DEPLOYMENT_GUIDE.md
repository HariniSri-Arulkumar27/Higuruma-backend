# Settings & Configuration Deployment Guide

This guide explains how to configure the Higuruma backend for local development and AWS production deployment.

## Overview

The application uses **pydantic-settings** to manage configuration from environment variables. This approach:
- ✅ Keeps secrets out of version control
- ✅ Works seamlessly locally with `.env` files
- ✅ Works in AWS using environment variables or IAM roles
- ✅ Uses IAM roles for AWS credentials (no hardcoded keys)

## Configuration File

**Location:** `backend/app/config/settings.py`

Defines all configuration fields with proper type hints and documentation. The `Settings` class loaded from environment variables automatically.

## Local Development Setup

### 1. Create `.env` file

Copy the template:
```bash
cd backend
cp .env.example .env
```

### 2. Edit `.env` for your local setup

Minimal configuration for local development:

```env
# Application
ENVIRONMENT=development
DEBUG=true

# AWS (use DynamoDB Local)
AWS_REGION=us-east-1
DYNAMODB_ENDPOINT_URL=http://localhost:8000

# Optional: Real AWS credentials if testing against real DynamoDB
# AWS_ACCESS_KEY_ID=your-key
# AWS_SECRET_ACCESS_KEY=your-secret
```

### 3. Load settings in application

```python
from app.config.settings import settings

# Use settings directly
print(settings.app_name)          # Output: Higuruma
print(settings.debug)              # Output: true
print(settings.cors_origins)       # Output: ['http://localhost:5173', ...]
```

### 4. Use in FastAPI routes

Import the dependency function:

```python
from fastapi import Depends
from app.config.settings import Settings
from app.main import get_settings_dependency

@router.get("/config")
async def get_app_config(settings: Settings = Depends(get_settings_dependency)):
    """Access settings in route handlers"""
    return {
        "environment": settings.environment,
        "version": settings.app_version,
    }
```

## AWS Production Deployment

### Key Differences from Local Development

| Aspect | Local Dev | AWS Production |
|--------|-----------|----------------|
| **Config Source** | `.env` file | Environment variables |
| **AWS Credentials** | Optional (for local testing) | ✅ Required: IAM Roles |
| **DynamoDB** | Local emulator or real AWS | Real DynamoDB service |
| **Debug** | `true` | `false` |

### AWS Credential Management

**❌ DO NOT:**
```env
# Never store credentials in production
AWS_ACCESS_KEY_ID=AKIA2XXXXX
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/...
```

**✅ DO:**
Use **IAM Roles** - The AWS SDK (boto3) automatically detects and uses them:

1. **ECS Fargate/EC2:** Assign IAM role to task/instance
2. **AWS Lambda:** Execution role is automatic
3. **Application Code:** Leave credentials empty

When `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are not set, boto3 will:
1. Check AWS credential chain (environment, instance profile, etc.)
2. Use IAM role from the ECS task/Lambda execution context
3. Automatic credential rotation without code changes

### AWS Deployment Steps

#### 1. Update environment in your Docker container/Lambda/ECS

Use AWS SAM template or ECS task definition:

```yaml
# Example: SAM template environment variables
Environment:
  Variables:
    ENVIRONMENT: production
    DEBUG: false
    AWS_REGION: us-east-1
    DYNAMODB_TABLE_CHATS: higuruma-chats
    DYNAMODB_TABLE_USERS: higuruma-users
    # Leave AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY empty - use IAM role instead
```

#### 2. Configure IAM Role

Ensure your ECS task/Lambda execution role has DynamoDB permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:Query",
        "dynamodb:UpdateItem"
      ],
      "Resource": [
        "arn:aws:dynamodb:REGION:ACCOUNT:table/higuruma-chats",
        "arn:aws:dynamodb:REGION:ACCOUNT:table/higuruma-users"
      ]
    }
  ]
}
```

#### 3. No Code Changes Needed

The application automatically:
- Detects AWS environment
- Uses IAM role for DynamoDB access
- Loads settings from environment variables
- Works with ECS, Lambda, EC2, etc.

### DynamoDB Configuration in AWS

Use the DynamoDB service directly (no endpoint URL needed):

```python
# Local development
DYNAMODB_ENDPOINT_URL=http://localhost:8000

# AWS Production (use real DynamoDB)
DYNAMODB_ENDPOINT_URL=   # Leave empty
```

## Testing Configuration

### Test Local Settings

```python
from app.config.settings import settings

def test_settings():
    assert settings.app_name == "Higuruma"
    assert settings.api_prefix == "/api/v1"
    assert settings.environment in ["development", "production"]
```

### Test DynamoDB Connection

```python
from app.db.dynamodb import DynamoDBManager

def test_dynamodb():
    db = DynamoDBManager()
    assert db.enabled == True
    assert db.chats_table is not None
    assert db.users_table is not None
```

## Environment Variable Reference

### Application (Local & Production)
- `APP_NAME` (default: "Higuruma")
- `APP_VERSION` (default: "1.0.0")
- `ENVIRONMENT` (default: "development") - Set to "production" on AWS
- `DEBUG` (default: false)
- `API_PREFIX` (default: "/api/v1")

### ML Configuration (Local & Production)
- `ML_MODEL_DIR` (default: "models")
- `ML_DATASET_DIR` (default: "ml_dataset")

### AI Integration (Optional)
- `OPENAI_API_KEY` (optional)
- `OPENAI_MODEL` (optional)

### AWS (Local & Production)
- `AWS_REGION` (default: "us-east-1")

### AWS Credentials (Local Only)
- `AWS_ACCESS_KEY_ID` (optional - local development only)
- `AWS_SECRET_ACCESS_KEY` (optional - local development only)
- **Do NOT set these in AWS production - use IAM roles**

### DynamoDB (Local & Production)
- `DYNAMODB_TABLE_CHATS` (default: "higuruma-chats")
- `DYNAMODB_TABLE_USERS` (default: "higuruma-users")
- `DYNAMODB_ENDPOINT_URL` (optional - local DynamoDB only)

### CORS (Local & Production)
- `CORS_ORIGINS` (JSON list of allowed origins)
- `CORS_ALLOW_CREDENTIALS` (default: true)
- `CORS_ALLOW_METHODS` (default: ["*"])
- `CORS_ALLOW_HEADERS` (default: ["*"])

### Rate Limiting (Local & Production)
- `RATE_LIMIT_REQUESTS` (default: 100)
- `RATE_LIMIT_WINDOW_SECONDS` (default: 60)

## Common Issues & Solutions

### Issue: "DynamoDB initialization failed"

**Cause:** Invalid credentials or missing IAM role in AWS

**Solutions:**
- Local: Check `.env` credentials
- AWS: Verify IAM role is attached to ECS task/Lambda
- AWS: Check DynamoDB table permissions in IAM policy

### Issue: "CORS origin not allowed"

**Cause:** Frontend origin not in `CORS_ORIGINS`

**Solution:** Update `CORS_ORIGINS` in `.env` or ECS environment:
```env
CORS_ORIGINS=["http://localhost:5173","http://your-production-domain.com"]
```

### Issue: "Settings from .env not loading"

**Cause:** `.env` file doesn't exist or incorrect format

**Solution:**
```bash
# Verify .env exists
ls -la backend/.env

# Check for syntax errors in .env
cd backend && python -c "from app.config.settings import settings; print(settings)"
```

## Security Checklist

- [ ] `.env` file is in `.gitignore` (never commit secrets)
- [ ] AWS credentials only in `.env` for local development
- [ ] Production deployment uses IAM roles (no hardcoded credentials)
- [ ] `DEBUG=false` in production
- [ ] `ENVIRONMENT=production` in production
- [ ] CORS origins are restricted to your frontend domain
- [ ] DynamoDB table names match your infrastructure
- [ ] All environment variables set in ECS/Lambda before deployment

## References

- [Pydantic Settings Documentation](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [boto3 Credential Configuration](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html)
- [AWS IAM Roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
- [ECS Task Execution Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
