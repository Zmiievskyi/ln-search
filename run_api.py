"""
Main entry point for LinkedIn Search API

This script starts the FastAPI server with proper configuration.
Use this for production deployment.
"""

import os
import sys
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_environment():
    """Check if environment is properly configured"""
    api_key = os.getenv('SERPER_API_KEY')
    if not api_key:
        logger.error("SERPER_API_KEY not found in environment variables")
        logger.error("Please create .env file with SERPER_API_KEY=your_key_here")
        logger.error("Get your API key from: https://serper.dev/")
        return False
    
    logger.info("Environment check passed")
    return True


def main():
    """Main entry point"""
    logger.info("Starting LinkedIn Search API...")
    
    if not check_environment():
        logger.error("Environment check failed. Exiting.")
        sys.exit(1)
    
    try:
        import uvicorn
        from src.api import app, API_HOST, API_PORT
        
        logger.info(f"Starting Uvicorn server on {API_HOST}:{API_PORT}")
        logger.info("API documentation will be available at:")
        logger.info(f"  - http://localhost:{API_PORT}/docs (Swagger UI)")
        logger.info(f"  - http://localhost:{API_PORT}/redoc (ReDoc)")
        logger.info(f"  - http://localhost:{API_PORT}/health (Health Check)")
        
        uvicorn.run(
            app,
            host=API_HOST,
            port=API_PORT,
            log_level="info"
        )
    except ImportError as e:
        logger.error(f"Import error: {e}")
        logger.error("Please install dependencies: pip install -r requirements.txt")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Shutting down API server...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error starting API: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

