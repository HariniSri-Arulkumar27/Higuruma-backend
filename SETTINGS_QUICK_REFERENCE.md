# Production-Ready Settings - Quick Reference

## For Developers

### Local Development Setup

```bash
# 1. Copy environment template
cd backend
cp .env.example .env

# 2. Edit .env if needed (in most cases, defaults work fine)
# ENVIRONMENT=development
# DEBUG=true

# 3. Start dev server
uvicorn app.main:app --reload
```

### Use Settings in Routes

```python
from fastapi import Depends
from app.config.settings import Settings
from app.main import get_settings_dependency

@router.get("/status")
async def check_status(settings: Settings = Depends(get_settings_dependency)):
    """Access settings via dependency injection"""
    return {
        "app": settings.app_name,
        "environment": settings.environment,
        "version": settings.app_version
    }
```

### Direct Access (Simple Cases)

```python
from app.config.settings import settings

print(settings.app_name)           # "Higuruma"
print(settings.debug)               # true/false
print(settings.cors_origins)       # ['http://localhost:5173', ...]
print(settings.dynamodb_table_chats)  # "higuruma-chats"
```

---

## For AWS Deployment

### ECS Task Definition Example

```json
{
  "containerDefinitions": [
    {
      "name": "higuruma-backend",
      "image": "your-repo/higuruma:latest",
      "environment": [
        {"name": "ENVIRONMENT", "value": "production"},
        {"name": "DEBUG", "value": "false"},
        {"name": "AWS_REGION", "value": "us-east-1"},
        {"name": "DYNAMODB_TABLE_CHATS", "value": "higuruma-chats"},
        {"name": "DYNAMODB_TABLE_USERS", "value": "higuruma-users"}
      ],
      "taskRoleArn": "arn:aws:iam::ACCOUNT:role/higuruma-task-role"
    }
  ]
}
```

### IAM Role Policy (DynamoDB Access)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:Query",
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:BatchGetItem",
        "dynamodb:BatchWriteItem"
      ],
      "Resource": [
        "arn:aws:dynamodb:us-east-1:ACCOUNT:table/higuruma-chats",
        "arn:aws:dynamodb:us-east-1:ACCOUNT:table/higuruma-users"
      ]
    }
  ]
}
```

### Lambda Environment Variables

```
ENVIRONMENT=production
DEBUG=false
AWS_REGION=us-east-1
DYNAMODB_TABLE_CHATS=higuruma-chats
DYNAMODB_TABLE_USERS=higuruma-users
```

---

## Configuration Reference

| Variable | Local Dev | Production | Example |
|----------|-----------|------------|---------|
| `ENVIRONMENT` | development | production | production |
| `DEBUG` | true | false | false |
| `AWS_REGION` | us-east-1 | us-east-1 | us-east-1 |
| `AWS_ACCESS_KEY_ID` | your-key | ❌ Use IAM role | (empty) |
| `AWS_SECRET_ACCESS_KEY` | your-secret | ❌ Use IAM role | (empty) |
| `DYNAMODB_ENDPOINT_URL` | http://localhost:8000 | (empty) | (empty) |
| `CORS_ORIGINS` | localhost dev | production domain | ["https://app.example.com"] |

---

## Testing Configuration

### Verify Settings Load

```bash
cd backend
python -c "from app.config.settings import settings; print(f'Environment: {settings.environment}')"
```

### Check DynamoDB Connection

```bash
cd backend
python -c "from app.db.dynamodb import DynamoDBManager; db = DynamoDBManager(); print(f'DynamoDB: {\"Ready\" if db.enabled else \"Not Ready\"}')"
```

### Test FastAPI Setup

```bash
cd backend
python -c "from app.main import app; print(f'FastAPI: {app.title} v{app.version}')"
```

---

## Key Differences: Local vs Production

### Local Development
- ✓ Uses `.env` file
- ✓ Can use AWS credentials from `.env`
- ✓ Can use DynamoDB Local emulator
- ✓ `DEBUG=true` for hot reload

### AWS Production
- ✓ Uses environment variables from ECS/Lambda
- ✓ Uses IAM role for AWS credentials (automatic)
- ✓ Connects to real DynamoDB service
- ✓ `DEBUG=false` for performance
- ✓ **No secrets in code or config files**

---

## Security Best Practices

1. ✅ Never commit `.env` file to Git
   ```bash
   echo ".env" >> .gitignore
   ```

2. ✅ Use `.env.example` as template (no secrets)
   - Commit `.env.example` to Git
   - Others copy it to `.env`

3. ✅ Use IAM roles in AWS (never hardcoded keys)
   - Define IAM role with DynamoDB permissions
   - Attach role to ECS task / Lambda

4. ✅ Rotate credentials regularly
   - Local dev: Update `.env` as needed
   - AWS: Rotate IAM role credentials

5. ✅ Restrict CORS origins in production
   ```env
   CORS_ORIGINS=["https://app.yourdomain.com"]
   ```

---

## Troubleshooting

### "DynamoDB initialization failed"

**Local Development:**
```bash
# Check .env file exists
ls -la backend/.env

# Check credentials are set
grep AWS_ACCESS_KEY backend/.env
```

**AWS Production:**
```bash
# Verify IAM role is attached to task
aws ecs describe-task-definition --task-definition higuruma --query 'taskDefinition.taskRoleArn'

# Verify IAM policy has DynamoDB permissions
aws iam get-role-policy --role-name higuruma-task-role --policy-name DynamoDBAccess
```

### "CORS origin not allowed"

**Solution:** Update `CORS_ORIGINS` to include your domain

Local:
```env
CORS_ORIGINS=["http://localhost:5173"]
```

Production:
```env
CORS_ORIGINS=["https://app.yourdomain.com"]
```

### Settings not loading from `.env`

**Check:**
1. `.env` file exists in `backend/` directory
2. Variables are in correct format: `KEY=value`
3. No trailing whitespace in variable names
4. Restart the application after editing `.env`

---

## Files Reference

| File | Purpose |
|------|---------|
| `backend/app/config/settings.py` | Settings class definition |
| `backend/app/main.py` | FastAPI app initialization, `get_settings_dependency()` |
| `backend/app/db/dynamodb.py` | DynamoDB client, uses settings for config |
| `backend/.env.example` | Template for local development |
| `backend/SETTINGS_DEPLOYMENT_GUIDE.md` | Comprehensive deployment guide |
| `backend/REFACTORING_SUMMARY.md` | Complete refactoring documentation |

---

## Next Steps

1. **Local Testing:** Start with `.env.example` → `.env`
2. **Update Routes:** Add `Depends(get_settings_dependency)` where needed
3. **Test DynamoDB:** Verify table connections work
4. **Deploy to AWS:** Use IAM roles instead of credentials
5. **Monitor:** Check logs for any configuration issues

---

## Get Help

- Settings details: See `backend/app/config/settings.py`
- Deployment guide: Read `backend/SETTINGS_DEPLOYMENT_GUIDE.md`
- Example usage: Check `backend/REFACTORING_SUMMARY.md`
