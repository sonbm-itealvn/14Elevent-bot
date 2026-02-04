"""
Service để cập nhật file .env với vector store ID mới
"""
import os
import re
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class EnvUpdater:
    """Service để cập nhật file .env"""
    
    def __init__(self, env_file_path: str = ".env"):
        self.env_file_path = env_file_path
    
    def update_vector_store_id(
        self, 
        key: str, 
        vector_store_id: str,
        append: bool = False
    ) -> bool:
        """
        Cập nhật vector store ID trong file .env
        
        Args:
            key: Tên biến môi trường (ví dụ: VECTOR_STORE_PRODUCT_INFO)
            vector_store_id: Vector store ID mới
            append: Nếu True, sẽ thêm vào danh sách hiện có (phân cách bằng dấu phẩy)
                   Nếu False, sẽ thay thế hoàn toàn
        
        Returns:
            True nếu thành công
        """
        try:
            # Đọc file .env hiện tại
            if os.path.exists(self.env_file_path):
                with open(self.env_file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            else:
                content = ""
            
            # Pattern để tìm dòng có key
            pattern = rf'^{re.escape(key)}=.*$'
            
            if re.search(pattern, content, re.MULTILINE):
                # Key đã tồn tại, cập nhật
                if append:
                    # Lấy giá trị hiện tại và thêm mới vào
                    match = re.search(pattern, content, re.MULTILINE)
                    if match:
                        existing_value = match.group(0).split('=', 1)[1].strip()
                        if existing_value and vector_store_id not in existing_value:
                            new_value = f"{existing_value},{vector_store_id}"
                        else:
                            new_value = existing_value if vector_store_id in existing_value else f"{existing_value},{vector_store_id}"
                    else:
                        new_value = vector_store_id
                else:
                    # Thay thế hoàn toàn
                    new_value = vector_store_id
                
                # Thay thế dòng
                new_content = re.sub(
                    pattern,
                    f"{key}={new_value}",
                    content,
                    flags=re.MULTILINE
                )
            else:
                # Key chưa tồn tại, thêm mới
                if content and not content.endswith('\n'):
                    content += '\n'
                new_content = content + f"{key}={vector_store_id}\n"
            
            # Ghi lại file
            with open(self.env_file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            logger.info(f"✅ Đã cập nhật {key}={vector_store_id} trong {self.env_file_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Lỗi khi cập nhật .env: {e}")
            raise
    
    def get_vector_store_ids(self, key: str) -> list:
        """
        Lấy danh sách vector store IDs từ .env
        """
        try:
            if not os.path.exists(self.env_file_path):
                return []
            
            with open(self.env_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            pattern = rf'^{re.escape(key)}=(.+)$'
            match = re.search(pattern, content, re.MULTILINE)
            
            if match:
                value = match.group(1).strip()
                return [v.strip() for v in value.split(',') if v.strip()]
            
            return []
            
        except Exception as e:
            logger.error(f"❌ Lỗi khi đọc .env: {e}")
            return []

