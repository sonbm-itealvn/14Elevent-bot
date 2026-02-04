"""
Cấu hình Vector Store IDs từ environment variables
Để thay đổi vector store ID, chỉ cần cập nhật trong file .env
"""
import os
from dotenv import load_dotenv
from typing import List

load_dotenv()

class VectorStoreConfig:
    """Quản lý cấu hình vector store IDs"""
    
    # Vector Store cho thông tin sản phẩm
    PRODUCT_INFO_STORE_IDS: List[str] = [
        store_id.strip() 
        for store_id in os.getenv(
            "VECTOR_STORE_PRODUCT_INFO", 
            ""
        ).split(",") 
        if store_id.strip()
    ]
    
    # Vector Store cho chính sách hoàn trả, đổi trả
    PRODUCT_POLICY_STORE_IDS: List[str] = [
        store_id.strip() 
        for store_id in os.getenv(
            "VECTOR_STORE_PRODUCT_POLICY", 
            ""
        ).split(",") 
        if store_id.strip()
    ]
    
    @classmethod
    def get_product_info_stores(cls) -> List[str]:
        """
        Lấy danh sách vector store IDs cho thông tin sản phẩm
        OpenAI chỉ cho phép tối đa 2 vector stores, nên chỉ lấy 2 đầu tiên
        """
        if not cls.PRODUCT_INFO_STORE_IDS:
            raise ValueError(
                "VECTOR_STORE_PRODUCT_INFO chưa được cấu hình trong .env file. "
                "Vui lòng thêm: VECTOR_STORE_PRODUCT_INFO=vs_xxx,vs_yyy"
            )
        # OpenAI chỉ cho phép tối đa 2 vector stores, chỉ lấy 2 đầu tiên
        return cls.PRODUCT_INFO_STORE_IDS[:2]
    
    @classmethod
    def get_product_policy_stores(cls) -> List[str]:
        """
        Lấy danh sách vector store IDs cho chính sách sản phẩm
        OpenAI chỉ cho phép tối đa 2 vector stores, nên chỉ lấy 2 đầu tiên
        """
        if not cls.PRODUCT_POLICY_STORE_IDS:
            raise ValueError(
                "VECTOR_STORE_PRODUCT_POLICY chưa được cấu hình trong .env file. "
                "Vui lòng thêm: VECTOR_STORE_PRODUCT_POLICY=vs_xxx,vs_yyy"
            )
        # OpenAI chỉ cho phép tối đa 2 vector stores, chỉ lấy 2 đầu tiên
        return cls.PRODUCT_POLICY_STORE_IDS[:2]

