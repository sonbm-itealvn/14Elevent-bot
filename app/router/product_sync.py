"""
Router để sync sản phẩm từ API lên vector store
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional
import logging
from app.services.product_sync_service import ProductSyncService
from app.services.vector_store_service import VectorStoreService
from app.services.env_updater import EnvUpdater

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/product-sync", tags=["Product Sync"])

product_sync_service = ProductSyncService()
vector_store_service = VectorStoreService()
env_updater = EnvUpdater()

@router.post("/sync")
async def sync_products(
    replace_existing: bool = True,
    background: BackgroundTasks = None
):
    """
    Sync sản phẩm từ API lên vector store
    
    Args:
        replace_existing: Nếu True, sẽ xóa vector store cũ và tạo mới
    
    Returns:
        Kết quả sync
    """
    try:
        # Lấy vector store ID hiện tại từ .env
        existing_store_ids = env_updater.get_vector_store_ids("VECTOR_STORE_PRODUCT_INFO")
        old_vector_store_id = existing_store_ids[0] if existing_store_ids else None
        
        # Sync sản phẩm
        result = product_sync_service.sync_products_to_vector_store(
            vector_store_id=old_vector_store_id if not replace_existing else None,
            replace_existing=replace_existing
        )
        
        if result["success"]:
            return {
                "success": True,
                "data": result,
                "message": "Sync sản phẩm thành công"
            }
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Lỗi không xác định"))
            
    except Exception as e:
        logger.exception(f"Lỗi khi sync sản phẩm: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi khi sync sản phẩm: {str(e)}")

@router.get("/status")
async def get_sync_status():
    """
    Lấy trạng thái sync và thông tin vector stores
    """
    try:
        # Lấy danh sách vector stores
        vector_stores = vector_store_service.list_vector_stores()
        
        # Lấy vector store IDs từ .env
        env_store_ids = env_updater.get_vector_store_ids("VECTOR_STORE_PRODUCT_INFO")
        
        return {
            "success": True,
            "vector_stores": vector_stores,
            "env_config": {
                "VECTOR_STORE_PRODUCT_INFO": env_store_ids
            }
        }
    except Exception as e:
        logger.exception(f"Lỗi khi lấy trạng thái: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi khi lấy trạng thái: {str(e)}")

@router.delete("/vector-store/{vector_store_id}")
async def delete_vector_store(vector_store_id: str):
    """
    Xóa vector store
    """
    try:
        success = vector_store_service.delete_vector_store(vector_store_id)
        if success:
            return {
                "success": True,
                "message": f"Đã xóa vector store {vector_store_id}"
            }
    except Exception as e:
        logger.exception(f"Lỗi khi xóa vector store: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi khi xóa vector store: {str(e)}")

