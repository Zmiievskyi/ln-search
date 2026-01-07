"""Unit tests for LinkedInFinder class"""

import pytest
from unittest.mock import patch, MagicMock

from src.linkedin_search import LinkedInFinder


class TestExtractUsernameFromUrl:
    """Tests for extract_username_from_url method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    def test_standard_profile_url(self):
        url = "https://www.linkedin.com/in/johndoe"
        assert self.finder.extract_username_from_url(url) == "johndoe"

    def test_profile_url_with_trailing_slash(self):
        url = "https://www.linkedin.com/in/johndoe/"
        assert self.finder.extract_username_from_url(url) == "johndoe"

    def test_profile_url_with_query_params(self):
        url = "https://www.linkedin.com/in/johndoe?trk=public"
        assert self.finder.extract_username_from_url(url) == "johndoe"

    def test_posts_url(self):
        url = "https://www.linkedin.com/posts/johndoe_some-post-123"
        assert self.finder.extract_username_from_url(url) == "johndoe"

    def test_company_url_returns_none(self):
        url = "https://www.linkedin.com/company/acme-corp"
        assert self.finder.extract_username_from_url(url) is None

    def test_short_username_skipped(self):
        url = "https://www.linkedin.com/in/ab"
        assert self.finder.extract_username_from_url(url) is None

    def test_reserved_words_skipped(self):
        for reserved in ['dir', 'pub', 'company', 'companies', 'jobs', 'feed']:
            url = f"https://www.linkedin.com/in/{reserved}"
            assert self.finder.extract_username_from_url(url) is None

    def test_company_suffix_skipped(self):
        url = "https://www.linkedin.com/in/acme-inc"
        assert self.finder.extract_username_from_url(url) is None

    def test_encoded_url(self):
        url = "https://www.linkedin.com/in/john%20doe"
        result = self.finder.extract_username_from_url(url)
        assert result is not None


class TestBuildProfileUrl:
    """Tests for build_profile_url method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    def test_builds_standard_url(self):
        result = self.finder.build_profile_url("johndoe")
        assert result == "https://www.linkedin.com/in/johndoe"


class TestExtractLinkedInProfiles:
    """Tests for extract_linkedin_profiles method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    def test_extracts_profiles_from_organic_results(self):
        search_results = {
            "organic": [
                {
                    "link": "https://www.linkedin.com/in/johndoe",
                    "title": "John Doe - CEO",
                    "snippet": "Experienced leader...",
                    "position": 1
                },
                {
                    "link": "https://www.linkedin.com/in/janedoe",
                    "title": "Jane Doe - CTO",
                    "snippet": "Tech expert...",
                    "position": 2
                }
            ]
        }

        profiles = self.finder.extract_linkedin_profiles(search_results)

        assert len(profiles) == 2
        assert profiles[0]["link"] == "https://www.linkedin.com/in/johndoe"
        assert profiles[1]["link"] == "https://www.linkedin.com/in/janedoe"

    def test_skips_company_pages(self):
        search_results = {
            "organic": [
                {
                    "link": "https://www.linkedin.com/company/acme-corp",
                    "title": "Acme Corp",
                    "snippet": "Company page...",
                    "position": 1
                },
                {
                    "link": "https://www.linkedin.com/in/johndoe",
                    "title": "John Doe",
                    "snippet": "Profile...",
                    "position": 2
                }
            ]
        }

        profiles = self.finder.extract_linkedin_profiles(search_results)

        assert len(profiles) == 1
        assert profiles[0]["link"] == "https://www.linkedin.com/in/johndoe"

    def test_deduplicates_profiles(self):
        search_results = {
            "organic": [
                {
                    "link": "https://www.linkedin.com/in/johndoe",
                    "title": "John Doe - CEO",
                    "snippet": "First result...",
                    "position": 1
                },
                {
                    "link": "https://www.linkedin.com/posts/johndoe_some-post",
                    "title": "John Doe post",
                    "snippet": "Post content...",
                    "position": 2
                }
            ]
        }

        profiles = self.finder.extract_linkedin_profiles(search_results)

        assert len(profiles) == 1
        assert profiles[0]["link"] == "https://www.linkedin.com/in/johndoe"

    def test_handles_empty_results(self):
        search_results = {"organic": []}
        profiles = self.finder.extract_linkedin_profiles(search_results)
        assert profiles == []

    def test_extracts_from_knowledge_graph(self):
        search_results = {
            "organic": [],
            "knowledgeGraph": {
                "profiles": [
                    {
                        "link": "https://www.linkedin.com/in/johndoe",
                        "title": "John Doe on LinkedIn"
                    }
                ]
            }
        }

        profiles = self.finder.extract_linkedin_profiles(search_results)

        assert len(profiles) == 1
        assert profiles[0]["source"] == "knowledge_graph"


class TestCheckAccountNameMatch:
    """Tests for check_account_name_match method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    def test_perfect_match(self):
        profiles = [
            {
                "link": "https://www.linkedin.com/in/johndoe",
                "title": "John Doe - CEO at Acme Corp",
                "snippet": "Working at Acme Corp"
            }
        ]

        result = self.finder.check_account_name_match(profiles, "Acme Corp", "John Doe")

        assert len(result["perfect_matches"]) == 1
        assert len(result["partial_matches"]) == 0
        assert len(result["no_matches"]) == 0

    def test_partial_match(self):
        profiles = [
            {
                "link": "https://www.linkedin.com/in/johndoe",
                "title": "John Doe - CEO",
                "snippet": "Experienced executive"
            }
        ]

        result = self.finder.check_account_name_match(profiles, "Acme Corp", "John Doe")

        assert len(result["perfect_matches"]) == 0
        assert len(result["partial_matches"]) == 1
        assert len(result["no_matches"]) == 0

    def test_no_match(self):
        profiles = [
            {
                "link": "https://www.linkedin.com/in/someuser",
                "title": "Some User - Manager",
                "snippet": "At different company"
            }
        ]

        result = self.finder.check_account_name_match(profiles, "Acme Corp", "John Doe")

        assert len(result["perfect_matches"]) == 0
        assert len(result["partial_matches"]) == 0
        assert len(result["no_matches"]) == 1


class TestSearchGoogle:
    """Tests for search_google method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    @patch("src.linkedin_search.requests.post")
    def test_successful_search(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"organic": []}
        mock_post.return_value = mock_response

        result = self.finder.search_google("test query")

        assert result == {"organic": []}
        mock_post.assert_called_once()

    @patch("src.linkedin_search.requests.post")
    def test_api_error_401_invalid_key(self, mock_post):
        from src.linkedin_search import SerperAuthenticationError
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_post.return_value = mock_response

        with pytest.raises(SerperAuthenticationError) as exc_info:
            self.finder.search_google("test query")

        assert "Invalid API key" in str(exc_info.value)

    @patch("src.linkedin_search.requests.post")
    def test_api_error_403_expired_key(self, mock_post):
        from src.linkedin_search import SerperAuthenticationError
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_post.return_value = mock_response

        with pytest.raises(SerperAuthenticationError) as exc_info:
            self.finder.search_google("test query")

        assert "expired" in str(exc_info.value)

    @patch("src.linkedin_search.requests.post")
    def test_api_error_429_rate_limit(self, mock_post):
        from src.linkedin_search import SerperRateLimitError
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_post.return_value = mock_response

        with pytest.raises(SerperRateLimitError) as exc_info:
            self.finder.search_google("test query")

        assert "Rate limit" in str(exc_info.value)

    @patch("src.linkedin_search.requests.post")
    def test_api_error_network_failure(self, mock_post):
        from src.linkedin_search import SerperAPIError
        from requests.exceptions import ConnectionError
        mock_post.side_effect = ConnectionError("Network error")

        with pytest.raises(SerperAPIError) as exc_info:
            self.finder.search_google("test query")

        assert "Search request failed" in str(exc_info.value)


class TestSearchPerson:
    """Tests for search_person method"""

    def setup_method(self):
        self.finder = LinkedInFinder("test_api_key")

    @patch.object(LinkedInFinder, "search_google")
    def test_search_person_returns_complete_result(self, mock_search):
        mock_search.return_value = {
            "organic": [
                {
                    "link": "https://www.linkedin.com/in/johndoe",
                    "title": "John Doe - CEO at Acme Corp",
                    "snippet": "Working at Acme Corp",
                    "position": 1
                }
            ]
        }

        result = self.finder.search_person("Acme Corp", "John Doe", "CEO")

        assert result["account_name"] == "Acme Corp"
        assert result["representative"] == "John Doe"
        assert result["job_title"] == "CEO"
        assert result["total_profiles_found"] == 1
        assert len(result["analysis"]["perfect_matches"]) == 1
