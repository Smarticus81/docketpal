"""
SOTA Configuration Module
Single source of truth for all system configuration.
"""
import os
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Environment(str, Enum):
    """Deployment environment."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class AIProvider(str, Enum):
    """Supported AI providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class AIConfig(BaseModel):
    """AI provider configuration."""
    primary_provider: AIProvider = Field(default=AIProvider.OPENAI)
    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    anthropic_api_key: str = Field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    
    # Model configurations
    openai_model: str = Field(default="gpt-4-turbo-preview")
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022")
    
    # Generation parameters
    temperature: float = Field(default=0.1)  # Low temperature for legal accuracy
    max_tokens: int = Field(default=4096)
    
    # Realtime model for voice
    realtime_model: str = Field(default="gpt-realtime")


class VoiceConfig(BaseModel):
    """Voice system configuration."""
    default_voice: str = Field(default="alloy")
    language: str = Field(default="en-US")
    realtime_model: str = Field(default="gpt-4o-realtime-preview-2024-12-17")
    
    # Audio settings
    sample_rate: int = Field(default=24000)
    channels: int = Field(default=1)
    
    # Session settings
    session_timeout_seconds: int = Field(default=1800)  # 30 minutes


class SecurityConfig(BaseModel):
    """Security and privacy configuration."""
    enable_encryption: bool = Field(default=True)
    enable_pii_detection: bool = Field(default=True)
    enable_audit_logging: bool = Field(default=True)
    
    # Session security
    session_secret_key: str = Field(default_factory=lambda: os.getenv("SESSION_SECRET_KEY", "dev-secret-key-change-in-production"))
    
    # File upload limits
    max_upload_size_mb: int = Field(default=10)
    allowed_extensions: list[str] = Field(default_factory=lambda: ["pdf", "png", "jpg", "jpeg", "tiff"])


class MonitoringConfig(BaseModel):
    """Monitoring and observability configuration."""
    enable_health_checks: bool = Field(default=True)
    enable_metrics: bool = Field(default=True)
    enable_tracing: bool = Field(default=False)
    
    # Health check interval
    health_check_interval_seconds: int = Field(default=60)


class DocumentConfig(BaseModel):
    """Document processing configuration."""
    upload_directory: str = Field(default="uploaded_documents")
    output_directory: str = Field(default="generated_documents")
    
    # OCR settings
    enable_ocr: bool = Field(default=True)
    ocr_language: str = Field(default="eng")


class Settings(BaseModel):
    """Master settings object."""
    environment: Environment = Field(default_factory=lambda: Environment(os.getenv("ENVIRONMENT", "development")))
    
    # Component configs
    ai: AIConfig = Field(default_factory=AIConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    documents: DocumentConfig = Field(default_factory=DocumentConfig)
    
    # Flask settings
    flask_host: str = Field(default="0.0.0.0")
    flask_port: int = Field(default=5000)
    flask_debug: bool = Field(default_factory=lambda: os.getenv("FLASK_DEBUG", "false").lower() == "true")
    
    class Config:
        """Pydantic config."""
        use_enum_values = True


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
