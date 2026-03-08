# Higuruma Backend

Production-ready FastAPI backend for the Higuruma legal chatbot.

## Features

- 🚀 FastAPI with async/await
- 🗄️ AWS DynamoDB integration
- 🧠 OpenAI LLM integration
- 🌍 Multilingual support (Tamil & English)
- ⚖️ Legal reasoning with IPC references
- 🔒 Rate limiting and security
- 📊 Analytics and logging
- 🐳 Docker support

## Project Structure

```
app/
├── config/        # Configuration management
├── models/        # Pydantic schemas
├── db/           # Database operations
├── services/     # Business logic
├── routes/       # API endpoints
└── main.py       # Application entry point
```

## API Endpoints

### Chat
- `POST /api/v1/chat/query` - Send legal query
- `GET /api/v1/chat/history/{session_id}` - Get chat history
- `POST /api/v1/chat/clear/{session_id}` - Clear chat

### User Preferences
- `POST /api/v1/user/preferences` - Save preferences
- `GET /api/v1/user/preferences/{user_id}` - Get preferences

### Health
- `GET /api/v1/health` - Health check
- `GET /api/v1/health/deep` - Deep health check

## Setup

### Prerequisites

- Python 3.9+
- pip or poetry
- AWS Account (for deployment)
- OpenAI API key

### Local Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your settings
```

### Development

```bash
# Start development server
python -m uvicorn app.main:app --reload

# Server will be available at http://localhost:8000
# API docs available at http://localhost:8000/api/docs
```

### Environment Variables

```
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4-turbo-preview

AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret

DYNAMODB_TABLE_CHATS=higuruma-chats
DYNAMODB_TABLE_USERS=higuruma-users

CORS_ORIGINS=["http://localhost:5173"]
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW_SECONDS=60
```

## Deployment

### Docker

```bash
# Build image
docker build -t higuruma-backend .

# Run container
docker run -p 8000:8000 \
  -e OPENAI_API_KEY=your_key \
  -e AWS_REGION=us-east-1 \
  higuruma-backend
```

### AWS Lambda

See `infrastructure/` directory for SAM deployment.

## Sample Prompts

### Legal Query Example

**Request:**
```json
{
  "query": "Can I legally stop a fight? If I intervene, can police question me?",
  "language": "en",
  "user_id": "user123"
}
```

**Response:**
```json
{
  "response": "Under Indian law, you have the legal right to intervene to stop a fight...",
  "legal_references": [
    {
      "section": "34",
      "title": "Act of several persons in furtherance of common intention",
      "description": "..."
    }
  ],
  "disclaimer": "This is not professional legal advice..."
}
```

## Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=app
```

## Monitoring

- Application logs available at `/var/log/higuruma/`
- API metrics available at `/api/v1/health/deep`
- DynamoDB metrics in AWS CloudWatch

## Security

- API key protection for OpenAI
- Rate limiting to prevent abuse
- CORS configuration for frontend
- DynamoDB encryption at rest
- Input validation via Pydantic

## Performance Tips

- Enable DynamoDB auto-scaling for production
- Use CloudFront caching for repeated queries
- Implement response caching with Redis
- Monitor Lambda cold starts
- Set appropriate timeout values

## Troubleshooting

### DynamoDB Connection Error
- Verify AWS credentials
- Check AWS_REGION setting
- Ensure DynamoDB tables exist

### LLM Response Error
- Verify OpenAI API key
- Check API rate limits
- Review OpenAI documentation

### Rate Limiting Issues
- Adjust RATE_LIMIT_REQUESTS
- Implement client-side backoff
- Use caching for repeated queries
