from typing import Dict, Any, List, Optional
from datetime import datetime
from app.services.java_be_client import java_be_client
import logging

logger = logging.getLogger(__name__)

class ChatHistoryService:
    """
    Service để lấy chat history từ Java BE API
    Lưu ý: Việc lưu chat history sẽ được Java BE xử lý, không cần lưu ở đây nữa
    """
    
    @staticmethod
    async def get_user_history(
        user_id: str, 
        limit: int = 50, 
        offset: int = 0,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Lấy lịch sử chat của user từ Java BE API
        """
        return await java_be_client.get_user_chat_history(
            user_id=user_id,
            limit=limit,
            offset=offset,
            start_date=start_date,
            end_date=end_date
        )

    @staticmethod
    async def get_conversation_history(conversation_id: str) -> List[Dict[str, Any]]:
        """
        Lấy toàn bộ lịch sử của một conversation từ Java BE API
        """
        return await java_be_client.get_conversation_history(conversation_id)

    @staticmethod
    async def get_user_statistics(user_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Lấy thống kê chat của user từ Java BE API
        """
        return await java_be_client.get_user_statistics(user_id, days)

    @staticmethod
    async def search_chat_history(
        user_id: str,
        search_term: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Tìm kiếm trong lịch sử chat của user từ Java BE API
        """
        return await java_be_client.search_chat_history(
            user_id=user_id,
            search_term=search_term,
            limit=limit,
            offset=offset
        ) 