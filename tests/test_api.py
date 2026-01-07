"""Integration tests for FastAPI endpoints"""

import os
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def mock_env():
    """Set up environment variables for testing"""
    with patch.dict(os.environ, {"SERPER_API_KEY": "test_api_key"}):
        yield


@pytest.fixture
def client(mock_env):
    """Create test client with mocked environment"""
    from src.api import app
    with TestClient(app) as client:
        yield client


class TestRootEndpoint:
    """Tests for / endpoint"""

    def test_root_returns_api_info(self, client):
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "LinkedIn Search API"
        assert data["version"] == "1.0.0"
        assert data["status"] == "operational"
        assert "endpoints" in data


class TestHealthEndpoint:
    """Tests for /health endpoint"""

    def test_health_check_healthy(self, client):
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "LinkedIn Search API"

    @patch("src.api.SERPER_API_KEY", None)
    def test_health_check_without_api_key(self, client):
        """Test health check returns unhealthy when API key is missing"""
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "unhealthy"
        assert "SERPER_API_KEY" in data["reason"]


class TestLinkedInSearchEndpoint:
    """Tests for /search/linkedin endpoint"""

    @patch("src.api.LinkedInFinder")
    def test_search_linkedin_success(self, mock_finder_class, client):
        mock_finder = MagicMock()
        mock_finder.search_person.return_value = {
            "account_name": "Acme Corp",
            "representative": "John Doe",
            "job_title": "CEO",
            "search_query": "John Doe Acme Corp LinkedIn",
            "linkedin_profiles": [
                {
                    "link": "https://www.linkedin.com/in/johndoe",
                    "title": "John Doe - CEO at Acme Corp",
                    "snippet": "Experienced leader",
                    "source": "organic",
                    "original_url": "https://www.linkedin.com/in/johndoe",
                    "position": 1
                }
            ],
            "analysis": {
                "perfect_matches": [
                    {
                        "link": "https://www.linkedin.com/in/johndoe",
                        "title": "John Doe - CEO at Acme Corp",
                        "snippet": "Experienced leader"
                    }
                ],
                "partial_matches": [],
                "no_matches": [],
                "analysis": "Found 1 profile(s) mentioning both Acme Corp and John Doe"
            },
            "total_profiles_found": 1
        }
        mock_finder_class.return_value = mock_finder

        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe", "company": "Acme Corp"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "John Doe"
        assert data["company"] == "Acme Corp"
        assert data["total_found"] == 1
        assert len(data["perfect_matches"]) == 1

    @patch("src.api.LinkedInFinder")
    def test_search_linkedin_with_job_title(self, mock_finder_class, client):
        mock_finder = MagicMock()
        mock_finder.search_person.return_value = {
            "account_name": "Acme Corp",
            "representative": "John Doe",
            "job_title": "CEO",
            "search_query": "John Doe Acme Corp LinkedIn",
            "linkedin_profiles": [],
            "analysis": {
                "perfect_matches": [],
                "partial_matches": [],
                "no_matches": [],
                "analysis": "No profiles found"
            },
            "total_profiles_found": 0
        }
        mock_finder_class.return_value = mock_finder

        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe", "company": "Acme Corp", "job_title": "CEO"}
        )

        assert response.status_code == 200
        mock_finder.search_person.assert_called_once_with(
            account_name="Acme Corp",
            representative="John Doe",
            job_title="CEO"
        )

    def test_search_linkedin_missing_name(self, client):
        response = client.post(
            "/search/linkedin",
            json={"company": "Acme Corp"}
        )

        assert response.status_code == 422  # Validation error

    def test_search_linkedin_missing_company(self, client):
        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe"}
        )

        assert response.status_code == 422  # Validation error

    @patch("src.api.LinkedInFinder")
    def test_search_linkedin_api_error(self, mock_finder_class, client):
        mock_finder = MagicMock()
        mock_finder.search_person.side_effect = Exception("API Error")
        mock_finder_class.return_value = mock_finder

        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe", "company": "Acme Corp"}
        )

        assert response.status_code == 500
        data = response.json()
        assert "Search failed" in data["detail"]

    @patch("src.api.LinkedInFinder")
    def test_search_linkedin_auth_error(self, mock_finder_class, client):
        from src.linkedin_search import SerperAuthenticationError
        mock_finder = MagicMock()
        mock_finder.search_person.side_effect = SerperAuthenticationError("Invalid API key")
        mock_finder_class.return_value = mock_finder

        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe", "company": "Acme Corp"}
        )

        assert response.status_code == 503
        data = response.json()
        assert data["detail"]["error"] == "api_key_invalid"

    @patch("src.api.LinkedInFinder")
    def test_search_linkedin_rate_limit_error(self, mock_finder_class, client):
        from src.linkedin_search import SerperRateLimitError
        mock_finder = MagicMock()
        mock_finder.search_person.side_effect = SerperRateLimitError("Rate limit exceeded")
        mock_finder_class.return_value = mock_finder

        response = client.post(
            "/search/linkedin",
            json={"name": "John Doe", "company": "Acme Corp"}
        )

        assert response.status_code == 429
        data = response.json()
        assert data["detail"]["error"] == "rate_limit_exceeded"
