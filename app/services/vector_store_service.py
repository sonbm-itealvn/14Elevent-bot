"""
Service để upload files lên OpenAI Vector Store
"""
import os
import json
import tempfile
import requests
from typing import List, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv
import logging

load_dotenv()
logger = logging.getLogger(__name__)

class VectorStoreService:
    """Service để quản lý OpenAI Vector Store"""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY chưa được cấu hình trong .env")
        self.client = OpenAI(api_key=api_key)
    
    def create_vector_store(self, name: str = "Product Info Store") -> str:
        """
        Tạo vector store mới trên OpenAI
        Returns: vector_store_id
        """
        try:
            # Thử cách 1: Sử dụng trực tiếp từ beta.vector_stores (nếu có)
            if hasattr(self.client.beta, 'vector_stores'):
                vector_store = self.client.beta.vector_stores.create(name=name)
                logger.info(f"✅ Đã tạo vector store: {vector_store.id}")
                return vector_store.id
            # Thử cách 2: Sử dụng REST API trực tiếp
            else:
                api_key = os.getenv("OPENAI_API_KEY")
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "OpenAI-Beta": "assistants=v2",
                    "Content-Type": "application/json"
                }
                response = requests.post(
                    "https://api.openai.com/v1/vector_stores",
                    headers=headers,
                    json={"name": name}
                )
                response.raise_for_status()
                vector_store_data = response.json()
                vector_store_id = vector_store_data["id"]
                logger.info(f"✅ Đã tạo vector store: {vector_store_id}")
                return vector_store_id
                
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Lỗi khi gọi API tạo vector store: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"❌ Response status: {e.response.status_code}")
                logger.error(f"❌ Response body: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"❌ Lỗi khi tạo vector store: {e}")
            logger.error(f"❌ Loại lỗi: {type(e).__name__}")
            raise
    
    def upload_file_to_openai(self, file_path: str, purpose: str = "assistants") -> str:
        """
        Upload file lên OpenAI Files API
        Returns: file_id
        """
        try:
            with open(file_path, "rb") as file:
                uploaded_file = self.client.files.create(
                    file=file,
                    purpose=purpose
                )
            logger.info(f"✅ Đã upload file: {uploaded_file.id}")
            return uploaded_file.id
        except Exception as e:
            logger.error(f"❌ Lỗi khi upload file: {e}")
            raise
    
    def add_file_to_vector_store(self, vector_store_id: str, file_id: str) -> bool:
        """
        Thêm file vào vector store
        """
        try:
            if hasattr(self.client.beta, 'vector_stores'):
                self.client.beta.vector_stores.files.create(
                    vector_store_id=vector_store_id,
                    file_id=file_id
                )
            else:
                # Sử dụng API trực tiếp
                import requests
                headers = {
                    "Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}",
                    "OpenAI-Beta": "assistants=v2"
                }
                response = requests.post(
                    f"https://api.openai.com/v1/vector_stores/{vector_store_id}/files",
                    headers=headers,
                    json={"file_id": file_id}
                )
                response.raise_for_status()
            
            logger.info(f"✅ Đã thêm file {file_id} vào vector store {vector_store_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Lỗi khi thêm file vào vector store: {e}")
            logger.error(f"❌ Loại lỗi: {type(e).__name__}")
            raise
    
    def upload_json_to_vector_store(
        self, 
        documents: List[Dict], 
        vector_store_id: Optional[str] = None,
        store_name: str = "Product Info Store"
    ) -> str:
        """
        Upload danh sách documents (JSON) lên vector store
        Nếu không có vector_store_id, sẽ tạo mới
        
        Returns: vector_store_id
        """
        try:
            # Tạo vector store mới nếu chưa có
            if not vector_store_id:
                vector_store_id = self.create_vector_store(name=store_name)
            
            # Tạo file JSON tạm
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as tmp_file:
                json.dump(documents, tmp_file, ensure_ascii=False, indent=2)
                tmp_file_path = tmp_file.name
            
            try:
                # Upload file lên OpenAI
                file_id = self.upload_file_to_openai(tmp_file_path)
                
                # Thêm file vào vector store
                self.add_file_to_vector_store(vector_store_id, file_id)
                
                logger.info(f"✅ Đã upload {len(documents)} documents lên vector store {vector_store_id}")
                return vector_store_id
            finally:
                # Xóa file tạm
                if os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)
                    
        except Exception as e:
            logger.error(f"❌ Lỗi khi upload JSON lên vector store: {e}")
            raise
    
    def delete_vector_store(self, vector_store_id: str) -> bool:
        """
        Xóa vector store
        """
        try:
            if hasattr(self.client.beta, 'vector_stores'):
                self.client.beta.vector_stores.delete(vector_store_id)
            else:
                # Sử dụng API trực tiếp
                headers = {
                    "Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}",
                    "OpenAI-Beta": "assistants=v2"
                }
                response = requests.delete(
                    f"https://api.openai.com/v1/vector_stores/{vector_store_id}",
                    headers=headers
                )
                response.raise_for_status()
            
            logger.info(f"✅ Đã xóa vector store: {vector_store_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Lỗi khi xóa vector store: {e}")
            raise
    
    def list_vector_stores(self) -> List[Dict]:
        """
        Lấy danh sách vector stores
        """
        try:
            if hasattr(self.client.beta, 'vector_stores'):
                vector_stores = self.client.beta.vector_stores.list()
                return [
                    {
                        "id": vs.id,
                        "name": vs.name,
                        "created_at": vs.created_at,
                        "file_counts": getattr(vs, 'file_counts', {})
                    }
                    for vs in vector_stores.data
                ]
            else:
                # Sử dụng API trực tiếp
                headers = {
                    "Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}",
                    "OpenAI-Beta": "assistants=v2"
                }
                response = requests.get(
                    "https://api.openai.com/v1/vector_stores",
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                return [
                    {
                        "id": vs["id"],
                        "name": vs.get("name", ""),
                        "created_at": vs.get("created_at", 0),
                        "file_counts": vs.get("file_counts", {})
                    }
                    for vs in data.get("data", [])
                ]
        except Exception as e:
            logger.error(f"❌ Lỗi khi lấy danh sách vector stores: {e}")
            logger.error(f"❌ Loại lỗi: {type(e).__name__}")
            return []

