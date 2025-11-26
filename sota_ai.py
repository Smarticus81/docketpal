"""
SOTA AI Module
Direct AI provider integration (OpenAI and Anthropic).
"""
import logging
from typing import List, Dict, Any, Optional
import asyncio
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from config import Settings, AIProvider

logger = logging.getLogger(__name__)


class SOTA_AI:
    """SOTA AI provider wrapper."""
    
    def __init__(self, settings: Settings):
        """Initialize AI providers."""
        self.settings = settings
        self.ai_config = settings.ai
        
        # Initialize clients
        self.openai_client: Optional[AsyncOpenAI] = None
        self.anthropic_client: Optional[AsyncAnthropic] = None
        
        if self.ai_config.openai_api_key:
            self.openai_client = AsyncOpenAI(api_key=self.ai_config.openai_api_key)
            logger.info("OpenAI client initialized")
        
        if self.ai_config.anthropic_api_key:
            self.anthropic_client = AsyncAnthropic(api_key=self.ai_config.anthropic_api_key)
            logger.info("Anthropic client initialized")
        
        logger.info(f"SOTA_AI initialized with primary provider: {self.ai_config.primary_provider}")
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate chat completion using configured provider.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Override default temperature
            max_tokens: Override default max tokens
            model: Override default model
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Generated text response
        """
        temp = temperature if temperature is not None else self.ai_config.temperature
        max_tok = max_tokens if max_tokens is not None else self.ai_config.max_tokens
        
        if self.ai_config.primary_provider == AIProvider.OPENAI:
            return await self._openai_completion(messages, temp, max_tok, model, **kwargs)
        elif self.ai_config.primary_provider == AIProvider.ANTHROPIC:
            return await self._anthropic_completion(messages, temp, max_tok, model, **kwargs)
        else:
            raise ValueError(f"Unsupported AI provider: {self.ai_config.primary_provider}")
    
    async def _openai_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        model: Optional[str],
        **kwargs
    ) -> str:
        """OpenAI completion."""
        if not self.openai_client:
            raise RuntimeError("OpenAI client not initialized")
        
        model_name = model or self.ai_config.openai_model
        
        try:
            response = await self.openai_client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return response.choices[0].message.content or ""
        
        except Exception as e:
            logger.error(f"OpenAI completion failed: {e}")
            raise
    
    async def _anthropic_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        model: Optional[str],
        **kwargs
    ) -> str:
        """Anthropic completion."""
        if not self.anthropic_client:
            raise RuntimeError("Anthropic client not initialized")
        
        model_name = model or self.ai_config.anthropic_model
        
        # Convert messages format for Anthropic
        system_message = None
        anthropic_messages = []
        
        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                anthropic_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        try:
            response = await self.anthropic_client.messages.create(
                model=model_name,
                messages=anthropic_messages,
                system=system_message,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return response.content[0].text
        
        except Exception as e:
            logger.error(f"Anthropic completion failed: {e}")
            raise
    
    async def extract_structured_data(
        self,
        text: str,
        schema_description: str,
        examples: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract structured data from text using AI.
        
        Args:
            text: Input text to extract from
            schema_description: Description of desired output structure
            examples: Optional examples of expected output
            
        Returns:
            Extracted structured data as dictionary
        """
        prompt = f"""Extract structured data from the following text.

Output schema: {schema_description}

Text to extract from:
{text}

Return only valid JSON matching the schema."""

        if examples:
            prompt += f"\n\nExamples:\n" + "\n".join(examples)
        
        messages = [
            {"role": "system", "content": "You are a data extraction system. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.chat_completion(messages, temperature=0.0)
        
        # Parse JSON response
        import json
        try:
            # Try to extract JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from AI response: {e}")
            logger.error(f"Response was: {response}")
            return {}
