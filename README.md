# LinkedIn Search API

Simple REST API for searching LinkedIn profiles by name and company.

## Features

- Search LinkedIn profiles by name and company
- Categorize results: perfect matches, partial matches, no matches
- REST API with FastAPI
- Automatic interactive documentation
- Comprehensive logging for monitoring and debugging
- Health check endpoint for monitoring
- CORS support for browser access
- Dependency injection for better testability
- Environment validation on startup
- Detailed error handling with appropriate HTTP status codes

## Setup

### Docker Deployment (Recommended for Production)

Use docker-compose for easy deployment.

Quick start:
```bash
docker-compose up -d
```

### Local Development

#### 1. Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Key

Create `.env` file:

```
SERPER_API_KEY=your_serper_api_key_here
```

Get your free API key from https://serper.dev/ (2,500 searches/month free)

## Run

```bash
python src/api.py
```

API will be available at: http://localhost:${API_PORT} (default: 8000)

## Usage

### Interactive Documentation

Open in browser: http://localhost:${API_PORT}/docs

### API Endpoints

#### 0. Health Check

**GET** `/health`

Response:
```json
{
  "status": "healthy",
  "service": "LinkedIn Search API",
  "version": "1.0.0"
}
```

#### 1. Search LinkedIn Profile

**POST** `/search/linkedin`

Request:
```json
{
  "name": "John Doe",
  "company": "Example Corp"
}
```

Response:
```json
{
  "name": "John Doe",
  "company": "Example Corp",
  "job_title": "CEO",
  "linkedin_profiles": [
    {
      "link": "https://linkedin.com/in/johndoe",
      "title": "John Doe - CEO at Example Corp",
      "snippet": "...",
      "source": "organic",
      "position": 1
    }
  ],
  "perfect_matches": [...],
  "partial_matches": [...],
  "no_matches": [...],
  "total_found": 3
}
```

## Python Usage

You can also use the classes directly in your Python code:

```python
from dotenv import load_dotenv
import os
from src.linkedin_search import LinkedInFinder

load_dotenv()
api_key = os.getenv('SERPER_API_KEY')

# Search LinkedIn
finder = LinkedInFinder(api_key)
result = finder.search_person(
    account_name="Example Corp",
    representative="John Doe"
)

# Show perfect matches
for match in result['analysis']['perfect_matches']:
    print(f"LinkedIn: {match['link']}")
    print(f"Title: {match['title']}")
```

## Project Structure

```
LN_finder_by_name_and_company/
├── src/
│   ├── __init__.py              # Package init
│   ├── linkedin_search.py       # LinkedInFinder class
│   └── api.py                   # FastAPI endpoints
├── requirements.txt             # Dependencies
├── ENV_TEMPLATE.txt             # Environment variables template
├── .gitignore                   # Git ignore file
├── Dockerfile                   # Docker image configuration
├── docker-compose.yml           # Docker Compose configuration
├── .dockerignore                # Docker ignore rules
├── README.md                    # This file
├── START_HERE.txt               # Quick start instructions
├── PROJECT_SUMMARY.md           # Project overview
├── run_api.py                   # Main entry point
└── tests/                       # Test suite
```

## Classes

### LinkedInFinder

**Main Method**: `search_person(account_name, representative, job_title=None)`

- Searches Google for LinkedIn profiles
- Extracts and normalizes LinkedIn URLs
- Categorizes results by match quality
- Returns perfect matches (name + company), partial matches (name only), and no matches

## Rate Limiting

- Serper API free plan: 2,500 searches/month
- Consider implementing caching for production use
- Consider implementing rate limiting for API endpoints

## Error Handling

All API endpoints return appropriate HTTP status codes:
- 200: Success
- 400: Bad Request (validation error, invalid input)
- 500: Server error (search failed, API key invalid, network error)

All errors include detailed error messages in the response body.

## Dependencies

- **requests**: HTTP requests to Serper API
- **python-dotenv**: Environment variables management
- **fastapi**: REST API framework
- **uvicorn**: ASGI server with standard extras
- **pydantic**: Data validation

## Logging

The API includes comprehensive logging:
- **INFO level**: Main operations (search requests, results)
- **DEBUG level**: Detailed search queries and intermediate steps
- **ERROR level**: Errors and exceptions with stack traces

Logs are output to console with timestamps and log levels.

## Monitoring

Use the `/health` endpoint to monitor API availability:
- Returns `healthy` when all systems operational
- Returns `unhealthy` with reason if issues detected
- Checks API key configuration
- Can be used with monitoring tools like Prometheus, DataDog, etc.

## CORS Support

CORS is enabled for all origins, allowing browser-based clients to access the API.
Configure CORS settings in `src/api.py` if you need to restrict access.

## License

This project is provided as-is for personal or commercial use.

## Credits

Uses Serper API (https://serper.dev/) for Google search results.

