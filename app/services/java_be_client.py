"""
Service để gọi API Java BE thay vì truy cập database trực tiếp
"""
import os
import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

# URL của Java BE API - có thể cấu hình qua environment variable
JAVA_BE_BASE_URL = os.getenv("JAVA_BE_BASE_URL", "http://localhost:8080/api")

class JavaBEClient:
    """Client để gọi API Java BE"""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or JAVA_BE_BASE_URL
        self.timeout = 30.0  # Timeout 30 giây

    async def get_session_messages(
        self,
        conversation_id: str,
    ) -> List[Dict[str, Any]]:
        """
        Lấy danh sách message của một conversation từ Java BE API
        Endpoint: /api/chat/sessions/{conversationId}/messages

        Hàm này chỉ dùng để lấy ngữ cảnh hội thoại, không lưu database ở Python BE.
        """
        try:
            url = f"{self.base_url}/chat/sessions/{conversation_id}/messages"

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                # Giả sử API trả về list message hoặc dict có field "messages"
                if isinstance(data, dict) and "messages" in data:
                    return data["messages"]
                elif isinstance(data, list):
                    return data
                else:
                    logger.warning(f"Unexpected session messages format from Java BE: {data}")
                    return []

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.info(f"No session messages found for conversation {conversation_id}")
                return []
            logger.error(f"HTTP error getting session messages: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting session messages from Java BE: {e}")
            return []
    
    async def get_user_chat_history(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Lấy lịch sử chat của user từ Java BE API
        """
        try:
            url = f"{self.base_url}/chat-history/user/{user_id}"
            params = {
                "limit": limit,
                "offset": offset
            }
            
            if start_date:
                params["start_date"] = start_date.strftime("%Y-%m-%d")
            if end_date:
                params["end_date"] = end_date.strftime("%Y-%m-%d")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Trả về danh sách chat history từ API
                # Giả sử API trả về format: {"history": [...], ...}
                if isinstance(data, dict) and "history" in data:
                    return data["history"]
                elif isinstance(data, list):
                    return data
                else:
                    logger.warning(f"Unexpected response format from Java BE: {data}")
                    return []
                    
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.info(f"No chat history found for user {user_id}")
                return []
            logger.error(f"HTTP error getting user chat history: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting user chat history from Java BE: {e}")
            return []
    
    async def get_conversation_history(self, conversation_id: str) -> List[Dict[str, Any]]:
        """
        Lấy lịch sử chat theo conversation_id từ Java BE API
        """
        try:
            url = f"{self.base_url}/chat-history/conversation/{conversation_id}"
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                # Trả về danh sách chat history từ API
                if isinstance(data, dict) and "history" in data:
                    return data["history"]
                elif isinstance(data, list):
                    return data
                else:
                    logger.warning(f"Unexpected response format from Java BE: {data}")
                    return []
                    
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.info(f"No chat history found for conversation {conversation_id}")
                return []
            logger.error(f"HTTP error getting conversation history: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting conversation history from Java BE: {e}")
            return []
    
    async def get_user_statistics(self, user_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Lấy thống kê chat của user từ Java BE API
        """
        try:
            url = f"{self.base_url}/chat-history/user/{user_id}/statistics"
            params = {"days": days}
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                return data if isinstance(data, dict) else {}
                    
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.info(f"No statistics found for user {user_id}")
                return {}
            logger.error(f"HTTP error getting user statistics: {e}")
            return {}
        except Exception as e:
            logger.error(f"Error getting user statistics from Java BE: {e}")
            return {}
    
    async def search_chat_history(
        self,
        user_id: str,
        search_term: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Tìm kiếm trong lịch sử chat của user từ Java BE API
        """
        try:
            url = f"{self.base_url}/chat-history/user/{user_id}/search"
            params = {
                "q": search_term,
                "limit": limit,
                "offset": offset
            }
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Trả về kết quả tìm kiếm từ API
                if isinstance(data, dict) and "results" in data:
                    return data["results"]
                elif isinstance(data, list):
                    return data
                else:
                    logger.warning(f"Unexpected response format from Java BE: {data}")
                    return []
                    
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.info(f"No search results found for user {user_id}")
                return []
            logger.error(f"HTTP error searching chat history: {e}")
            return []
        except Exception as e:
            logger.error(f"Error searching chat history from Java BE: {e}")
            return []

# Singleton instance
java_be_client = JavaBEClient()

