"""
Service để sync sản phẩm từ API, xử lý và upload lên vector store
"""
import os
import requests
import logging
from typing import List, Dict, Optional
from dotenv import load_dotenv
from app.ingest.convert_products import convert_products
from app.services.vector_store_service import VectorStoreService
from app.services.env_updater import EnvUpdater

load_dotenv()
logger = logging.getLogger(__name__)

class ProductSyncService:
    """Service để sync sản phẩm từ API"""
    
    def __init__(self):
        self.vector_store_service = VectorStoreService()
        self.env_updater = EnvUpdater()
        self.products_api_url = os.getenv("PRODUCTS_API_URL")
        self.api_token = os.getenv("PRODUCTS_API_TOKEN", "")
    
    def fetch_products_from_api(self) -> List[Dict]:
        """
        Gọi API để lấy danh sách sản phẩm
        """
        try:
            headers = {}
            if self.api_token:
                headers["Authorization"] = f"Bearer {self.api_token}"
            
            if not self.products_api_url:
                raise ValueError("PRODUCTS_API_URL chưa được cấu hình trong .env")
            
            logger.info(f"🔄 Đang gọi API: {self.products_api_url}")
            response = requests.get(self.products_api_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            products = response.json()
            logger.info(f"✅ Đã lấy được {len(products)} sản phẩm từ API")
            return products
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Lỗi khi gọi API: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Lỗi không xác định: {e}")
            raise
    
    def sync_products_to_vector_store(
        self,
        vector_store_id: Optional[str] = None,
        replace_existing: bool = True
    ) -> Dict:
        """
        Sync sản phẩm từ API lên vector store
        
        Args:
            vector_store_id: ID của vector store (nếu None sẽ tạo mới)
            replace_existing: Nếu True, sẽ xóa vector store cũ và tạo mới
        
        Returns:
            Dict chứa vector_store_id và thông tin sync
        """
        try:
            # 1. Lấy sản phẩm từ API
            raw_products = self.fetch_products_from_api()
            
            # 2. Convert sản phẩm qua convert_products.py
            logger.info("🔄 Đang xử lý sản phẩm...")
            documents = convert_products(raw_products)
            logger.info(f"✅ Đã convert {len(documents)} documents")
            
            # 3. Nếu replace_existing và có vector_store_id cũ, xóa nó
            if replace_existing and vector_store_id:
                try:
                    self.vector_store_service.delete_vector_store(vector_store_id)
                    logger.info(f"✅ Đã xóa vector store cũ: {vector_store_id}")
                    vector_store_id = None  # Tạo mới
                except Exception as e:
                    logger.warning(f"⚠️ Không thể xóa vector store cũ: {e}")
            
            # 4. Upload lên vector store
            logger.info("🔄 Đang upload lên vector store...")
            new_vector_store_id = self.vector_store_service.upload_json_to_vector_store(
                documents=documents,
                vector_store_id=vector_store_id,
                store_name="Product Info Store"
            )
            
            # 5. Cập nhật .env với vector store ID mới
            try:
                self.env_updater.update_vector_store_id(
                    key="VECTOR_STORE_PRODUCT_INFO",
                    vector_store_id=new_vector_store_id,
                    append=False  # Thay thế hoàn toàn
                )
                logger.info(f"✅ Đã cập nhật VECTOR_STORE_PRODUCT_INFO trong .env")
            except Exception as e:
                logger.warning(f"⚠️ Không thể cập nhật .env: {e}")
            
            result = {
                "success": True,
                "vector_store_id": new_vector_store_id,
                "total_products": len(raw_products),
                "total_documents": len(documents),
                "message": f"Đã sync {len(documents)} documents lên vector store {new_vector_store_id} và cập nhật .env"
            }
            
            logger.info(f"✅ {result['message']}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Lỗi khi sync sản phẩm: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Lỗi khi sync sản phẩm: {e}"
            }

