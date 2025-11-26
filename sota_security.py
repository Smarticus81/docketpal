"""
SOTA Security Module
Handles security, encryption, and PII detection.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from config import Settings

logger = logging.getLogger(__name__)


class SOTASecurity:
    """Security manager for SOTA system."""
    
    def __init__(self, settings: Settings):
        """Initialize security system."""
        self.settings = settings
        self.security_config = settings.security
        
        logger.info("SOTASecurity initialized")
        logger.info(f"Encryption enabled: {self.security_config.enable_encryption}")
        logger.info(f"PII detection enabled: {self.security_config.enable_pii_detection}")
        logger.info(f"Audit logging enabled: {self.security_config.enable_audit_logging}")
    
    def check_request(self, request: Any) -> bool:
        """
        Validate incoming request for security compliance.
        
        Args:
            request: Flask request object
            
        Returns:
            True if request passes security checks
        """
        # Basic validation - can be extended
        if not request:
            return False
        
        # Check file upload size if applicable
        if request.files:
            for file in request.files.values():
                if file and hasattr(file, 'content_length'):
                    max_size = self.security_config.max_upload_size_mb * 1024 * 1024
                    if file.content_length and file.content_length > max_size:
                        logger.warning(f"File upload exceeds size limit: {file.content_length} bytes")
                        return False
        
        return True
    
    def log_access(self, user_id: Optional[str], action: str, details: Optional[Dict[str, Any]] = None) -> None:
        """
        Log access event for audit trail.
        
        Args:
            user_id: User identifier
            action: Action performed
            details: Additional details
        """
        if not self.security_config.enable_audit_logging:
            return
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id or "anonymous",
            "action": action,
            "details": details or {}
        }
        
        logger.info(f"Access log: {log_entry}")
    
    def validate_file_extension(self, filename: str) -> bool:
        """
        Check if file extension is allowed.
        
        Args:
            filename: Name of file
            
        Returns:
            True if extension is allowed
        """
        if not filename or '.' not in filename:
            return False
        
        extension = filename.rsplit('.', 1)[1].lower()
        return extension in self.security_config.allowed_extensions
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path components
        filename = filename.split('/')[-1].split('\\')[-1]
        
        # Replace unsafe characters
        unsafe_chars = ['..', '<', '>', ':', '"', '|', '?', '*']
        for char in unsafe_chars:
            filename = filename.replace(char, '_')
        
        return filename
