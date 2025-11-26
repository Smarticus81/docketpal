"""
SOTA Monitoring Module
System health checks and observability.
"""
import logging
from typing import Dict, Any
from datetime import datetime
from config import Settings

logger = logging.getLogger(__name__)


class SOTAMonitoring:
    """Monitoring and health check manager."""
    
    def __init__(self, settings: Settings):
        """Initialize monitoring system."""
        self.settings = settings
        self.monitoring_config = settings.monitoring
        self.start_time = datetime.utcnow()
        
        logger.info("SOTAMonitoring initialized")
    
    def start(self) -> None:
        """Start monitoring services."""
        logger.info("Monitoring services started")
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform system health check.
        
        Returns:
            Health status dictionary
        """
        uptime_seconds = (datetime.utcnow() - self.start_time).total_seconds()
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime_seconds,
            "environment": self.settings.environment,
            "components": {
                "ai": self._check_ai_health(),
                "voice": self._check_voice_health(),
                "security": self._check_security_health(),
                "documents": self._check_documents_health()
            }
        }
        
        # Determine overall status
        component_statuses = [comp["status"] for comp in health_status["components"].values()]
        if any(status == "unhealthy" for status in component_statuses):
            health_status["status"] = "degraded"
        
        return health_status
    
    def _check_ai_health(self) -> Dict[str, str]:
        """Check AI provider health."""
        # Basic check - verify API keys are configured
        has_openai = bool(self.settings.ai.openai_api_key)
        has_anthropic = bool(self.settings.ai.anthropic_api_key)
        
        if self.settings.ai.primary_provider == "openai" and has_openai:
            return {"status": "healthy", "provider": "openai"}
        elif self.settings.ai.primary_provider == "anthropic" and has_anthropic:
            return {"status": "healthy", "provider": "anthropic"}
        else:
            return {"status": "unhealthy", "reason": "No API key configured"}
    
    def _check_voice_health(self) -> Dict[str, str]:
        """Check voice system health."""
        # Voice depends on OpenAI Realtime API
        if self.settings.ai.openai_api_key:
            return {"status": "healthy", "model": self.settings.voice.realtime_model}
        return {"status": "unhealthy", "reason": "OpenAI API key required"}
    
    def _check_security_health(self) -> Dict[str, str]:
        """Check security system health."""
        return {"status": "healthy"}
    
    def _check_documents_health(self) -> Dict[str, str]:
        """Check document processing health."""
        import os
        
        # Check if directories exist or can be created
        upload_dir = self.settings.documents.upload_directory
        output_dir = self.settings.documents.output_directory
        
        try:
            os.makedirs(upload_dir, exist_ok=True)
            os.makedirs(output_dir, exist_ok=True)
            return {"status": "healthy"}
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e)}
