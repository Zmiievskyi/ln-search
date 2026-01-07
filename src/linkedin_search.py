"""LinkedIn profile search using Serper API"""

import logging
import re
from typing import List, Dict, Optional
from urllib.parse import unquote

import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class SerperAPIError(Exception):
    """Base exception for Serper API errors"""
    pass


class SerperAuthenticationError(SerperAPIError):
    """Raised when API key is invalid or expired"""
    pass


class SerperRateLimitError(SerperAPIError):
    """Raised when rate limit or credits are exceeded"""
    pass


class LinkedInFinder:
    """Search LinkedIn profiles by name and company"""
    
    def __init__(self, api_key: str):
        """
        Initialize LinkedInFinder with Serper API key
        
        Args:
            api_key: Your Serper API key
        """
        self.api_key = api_key
        self.base_url = "https://google.serper.dev/search"
        self.headers = {
            'X-API-KEY': api_key,
            'Content-Type': 'application/json'
        }
    
    def search_google(self, query: str, num_results: int = 10) -> Dict:
        """
        Search Google using Serper API
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            Search results as dictionary
        """
        payload = {
            'q': query,
            'num': num_results
        }
        
        try:
            logger.debug(f"Searching Google: {query}")
            response = requests.post(self.base_url, headers=self.headers, json=payload)

            if response.status_code == 401:
                logger.error("Serper API authentication failed - invalid API key")
                raise SerperAuthenticationError(
                    "Invalid API key. Please check your SERPER_API_KEY."
                )

            if response.status_code == 403:
                logger.error("Serper API authentication failed - API key expired or disabled")
                raise SerperAuthenticationError(
                    "API key expired or disabled. Please renew at https://serper.dev/"
                )

            if response.status_code == 429:
                logger.error("Serper API rate limit exceeded")
                raise SerperRateLimitError(
                    "Rate limit exceeded or no credits remaining. "
                    "Check your account at https://serper.dev/dashboard"
                )

            if response.status_code != 200:
                logger.error(f"Serper API error - Status: {response.status_code}")
                logger.error(f"Response body: {response.text}")
                response.raise_for_status()

            logger.debug(f"Search successful for query: {query}")
            return response.json()
        except (SerperAuthenticationError, SerperRateLimitError):
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Error searching for '{query}': {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise SerperAPIError(f"Search request failed: {e}")
    
    def extract_username_from_url(self, url: str) -> Optional[str]:
        """
        Extract LinkedIn username from various URL formats.
        
        Args:
            url: LinkedIn URL
            
        Returns:
            Username if found, None otherwise
        """
        url = unquote(url)
        
        patterns = [
            r'linkedin\.com/in/([a-zA-Z0-9\-éèêëàâäôöùûüçñí]+)',
            r'linkedin\.com/posts/([a-zA-Z0-9\-éèêëàâäôöùûüçñí]+)',
            r'linkedin\.com/pulse/[^/]+/([a-zA-Z0-9\-éèêëàâäôöùûüçñí]+)-',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                username = match.group(1)
                if '_' in username:
                    username = username.split('_')[0]
                
                if len(username) < 3:
                    continue
                    
                if len(username) == 2:
                    continue
                
                if username in ['dir', 'pub', 'company', 'companies', 'jobs', 'feed']:
                    continue
                
                if username.endswith(('-gie', '-sa', '-inc', '-llc', '-ltd', '-gmbh', '-bv', '-corp', '-group')):
                    continue
                
                return username
        
        return None
    
    def build_profile_url(self, username: str) -> str:
        """
        Build standard LinkedIn profile URL from username.
        
        Args:
            username: LinkedIn username
            
        Returns:
            Full profile URL
        """
        return f"https://www.linkedin.com/in/{username}"
    
    def extract_linkedin_profiles(self, search_results: Dict) -> List[Dict]:
        """
        Extract LinkedIn profile links and snippets from search results
        
        Args:
            search_results: Search results from Serper API
            
        Returns:
            List of LinkedIn profiles with links and snippets
        """
        profiles_by_username = {}
        
        organic_results = search_results.get('organic', [])
        for result in organic_results:
            link = result.get('link', '')
            position = result.get('position', 999)
            
            if 'linkedin.com/company/' in link:
                continue
            
            if 'linkedin.com' in link:
                username = self.extract_username_from_url(link)
                
                if username:
                    if username not in profiles_by_username:
                        profiles_by_username[username] = {
                            'link': self.build_profile_url(username),
                            'titles': [],
                            'snippets': [],
                            'source': 'organic',
                            'original_urls': [],
                            'min_position': position
                        }
                    else:
                        profiles_by_username[username]['min_position'] = min(
                            profiles_by_username[username]['min_position'], 
                            position
                        )
                    
                    profiles_by_username[username]['titles'].append(result.get('title', ''))
                    profiles_by_username[username]['snippets'].append(result.get('snippet', ''))
                    profiles_by_username[username]['original_urls'].append(link)
        
        knowledge_graph = search_results.get('knowledgeGraph', {})
        if knowledge_graph:
            profiles_list = knowledge_graph.get('profiles', [])
            for profile in profiles_list:
                link = profile.get('link', '')
                if 'linkedin' in link.lower():
                    username = self.extract_username_from_url(link)
                    
                    if username and username not in profiles_by_username:
                        profiles_by_username[username] = {
                            'link': self.build_profile_url(username),
                            'titles': [profile.get('title', '')],
                            'snippets': [''],
                            'source': 'knowledge_graph',
                            'original_urls': [link],
                            'min_position': 0
                        }
        
        linkedin_profiles = []
        for username, data in sorted(profiles_by_username.items(), key=lambda x: x[1]['min_position']):
            linkedin_profiles.append({
                'link': data['link'],
                'title': data['titles'][0] if data['titles'] else '',
                'snippet': ' '.join(filter(None, data['snippets'])),
                'source': data['source'],
                'original_url': data['original_urls'][0] if data['original_urls'] else '',
                'position': data['min_position']
            })
        
        return linkedin_profiles
    
    def check_account_name_match(self, linkedin_profiles: List[Dict], account_name: str, representative: str) -> Dict:
        """
        Check if account name is mentioned in LinkedIn profiles
        
        Args:
            linkedin_profiles: List of LinkedIn profiles
            account_name: Company name to search for
            representative: Person name
            
        Returns:
            Analysis results
        """
        account_name_lower = account_name.lower()
        representative_lower = representative.lower()
        
        results = {
            'perfect_matches': [],
            'partial_matches': [],
            'no_matches': [],
            'analysis': ''
        }
        
        for profile in linkedin_profiles:
            full_text = f"{profile['title']} {profile['snippet']}".lower()
            
            account_words = [w for w in re.split(r'[\s\-]+', account_name_lower) if len(w) > 2]
            representative_words = [w for w in re.split(r'[\s\-]+', representative_lower) if len(w) > 2]
            
            account_mentioned = any(word in full_text for word in account_words)
            representative_mentioned = any(word in full_text for word in representative_words)
            
            if account_mentioned and representative_mentioned:
                results['perfect_matches'].append(profile)
            elif representative_mentioned:
                results['partial_matches'].append(profile)
            else:
                results['no_matches'].append(profile)
        
        if results['perfect_matches']:
            results['analysis'] = f"Found {len(results['perfect_matches'])} profile(s) mentioning both {account_name} and {representative}"
        elif results['partial_matches']:
            results['analysis'] = f"Found {len(results['partial_matches'])} profile(s) with {representative} but no clear {account_name} mention"
        elif results['no_matches']:
            results['analysis'] = f"Found {len(results['no_matches'])} LinkedIn profile(s) but no clear connection to {account_name}"
        else:
            results['analysis'] = f"No LinkedIn profiles found for {representative}"
        
        return results
    
    def search_person(self, account_name: str, representative: str, job_title: str = None) -> Dict:
        """
        Search for a person's LinkedIn profile
        
        Args:
            account_name: Company name
            representative: Person name
            job_title: Job title (for reference, not used in search)
            
        Returns:
            Search results and analysis
        """
        logger.info(f"Searching LinkedIn profile for {representative} at {account_name}")
        query = f'{representative} {account_name} LinkedIn'
        search_results = self.search_google(query)
        linkedin_profiles = self.extract_linkedin_profiles(search_results)
        logger.info(f"Found {len(linkedin_profiles)} LinkedIn profiles")
        analysis = self.check_account_name_match(linkedin_profiles, account_name, representative)
        logger.debug(f"Analysis: {analysis['analysis']}")
        
        return {
            'account_name': account_name,
            'representative': representative,
            'job_title': job_title,
            'search_query': query,
            'linkedin_profiles': linkedin_profiles,
            'analysis': analysis,
            'total_profiles_found': len(linkedin_profiles)
        }

