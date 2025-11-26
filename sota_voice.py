"""
SOTA Voice Module
OpenAI Realtime API integration with bankruptcy-specific tools.

Mirrors @openai/agents/realtime SDK patterns for Python.
"""
import logging
from typing import List, Dict, Any, Optional, Callable, Awaitable
from dataclasses import dataclass, field

from openai import AsyncOpenAI
from config import Settings

logger = logging.getLogger(__name__)


def create_realtime_tool(
    name: str,
    description: str,
    parameters: Dict[str, Any],
    execute: Optional[Callable[[Dict[str, Any]], Awaitable[Any]]] = None
) -> Dict[str, Any]:
    """
    Create a Realtime tool definition, mirroring the SDK's tool() function.
    
    Example:
        get_weather = create_realtime_tool(
            name='get_weather',
            description='Return the weather for a city.',
            parameters={
                'type': 'object',
                'properties': {
                    'city': {'type': 'string', 'description': 'City name'}
                },
                'required': ['city']
            }
        )
    
    Args:
        name: Tool name
        description: Tool description
        parameters: JSON Schema parameters definition
        execute: Optional async function to execute the tool (for server-side execution)
        
    Returns:
        Tool definition dictionary
    """
    tool = {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": parameters
    }
    
    # Store execute function if provided (for server-side tool execution)
    if execute:
        tool["_execute"] = execute
    
    return tool


@dataclass
class RealtimeAgent:
    """
    Realtime Agent configuration mirroring @openai/agents/realtime RealtimeAgent.
    
    Example:
        agent = RealtimeAgent(
            name='Greeter',
            instructions='Greet the user with cheer and answer questions.',
            tools=[get_weather_tool]
        )
    """
    name: str
    instructions: str
    tools: List[Dict[str, Any]] = field(default_factory=list)
    handoffs: List['RealtimeAgent'] = field(default_factory=list)
    handoff_description: Optional[str] = None
    
    def get_session_config(
        self,
        model: Optional[str] = None,
        voice: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Get session configuration for this agent.
        
        Args:
            model: Realtime model to use (defaults to gpt-realtime)
            voice: Voice to use (defaults to alloy)
            overrides: Additional config overrides
            
        Returns:
            Complete session configuration dictionary
        """
        config: Dict[str, Any] = {
            "type": "realtime",
            "model": model or "gpt-realtime",
            "instructions": self.instructions,
        }
        
        if voice:
            config["audio"] = {
                "output": {
                    "voice": voice
                }
            }
        
        if self.tools:
            config["tools"] = self.tools
        
        # Add handoff agents as metadata if present
        if self.handoffs:
            config["metadata"] = {
                "handoffs": [
                    {
                        "name": agent.name,
                        "description": agent.handoff_description or f"Handoff to {agent.name}",
                        "instructions": agent.instructions,
                        "tools": agent.tools
                    }
                    for agent in self.handoffs
                ]
            }
        
        if overrides:
            def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
                result = base.copy()
                for key, value in override.items():
                    if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                        result[key] = deep_merge(result[key], value)
                    else:
                        result[key] = value
                return result
            config = deep_merge(config, overrides)
        
        return config


@dataclass
class RealtimeSession:
    """
    Realtime Session configuration mirroring @openai/agents/realtime RealtimeSession.
    
    Example:
        session = RealtimeSession(
            agent=agent,
            model='gpt-realtime',
            config={
                'inputAudioFormat': 'pcm16',
                'outputAudioFormat': 'pcm16',
            }
        )
    """
    agent: RealtimeAgent
    model: Optional[str] = None
    voice: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    provider_data: Optional[Dict[str, Any]] = None
    
    def get_initial_session_config(
        self,
        overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute the initial session config that the current session will use when connecting.
        
        This mirrors getInitialSessionConfig() from the OpenAI Realtime SDK.
        
        Args:
            overrides: Additional config overrides applied on top of the session options.
            
        Returns:
            Complete session configuration dictionary ready for ephemeral token creation or session.update
        """
        # Start with agent's session config
        session_config = self.agent.get_session_config(
            model=self.model,
            voice=self.voice
        )
        
        # Apply session-level config
        if self.config:
            def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
                result = base.copy()
                for key, value in override.items():
                    if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                        result[key] = deep_merge(result[key], value)
                    else:
                        result[key] = value
                return result
            session_config = deep_merge(session_config, self.config)
        
        # Add provider data (parameters that don't have matching RealtimeSessionConfig)
        if self.provider_data:
            if "metadata" not in session_config:
                session_config["metadata"] = {}
            session_config["metadata"].update(self.provider_data)
        
        # Apply final overrides
        if overrides:
            def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
                result = base.copy()
                for key, value in override.items():
                    if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                        result[key] = deep_merge(result[key], value)
                    else:
                        result[key] = value
                return result
            session_config = deep_merge(session_config, overrides)
        
        return session_config


class ModernRealtimeVoiceSystem:
    """Modern Realtime Voice System using OpenAI Realtime API."""

    def __init__(
        self, 
        settings: Settings,
        agent: Optional[RealtimeAgent] = None,
        instructions: Optional[str] = None
    ):
        """
        Initialize Realtime voice system.
        
        Args:
            settings: Application settings
            agent: Optional RealtimeAgent. If None, creates default bankruptcy agent.
            instructions: Optional instructions. Used if agent is None.
        """
        self.settings = settings
        self.voice_config = settings.voice
        self.ai_config = settings.ai

        if not self.ai_config.openai_api_key:
            raise ValueError("OpenAI API key required for Realtime voice")

        # Async client (used for other realtime / chat calls if needed)
        self.client = AsyncOpenAI(api_key=self.ai_config.openai_api_key)

        # Store API key for direct HTTP calls (ephemeral token creation)
        self.api_key = self.ai_config.openai_api_key

        # Define tools exposed to the Realtime model
        self.tools = self._define_bankruptcy_tools()
        
        # Create or use provided agent
        if agent is None:
            # Create default bankruptcy agent
            self.agent = RealtimeAgent(
                name="DocketVoice SOTA",
                instructions=instructions or "You are DocketVoice SOTA, a professional bankruptcy intake system for Chapter 13.",
                tools=self.tools
            )
        else:
            self.agent = agent

        logger.info(
            "ModernRealtimeVoiceSystem initialized with model: %s",
            self.voice_config.realtime_model or "gpt-realtime",
        )
        logger.info("Defined %d bankruptcy tools", len(self.tools))
        logger.info("Agent: %s", self.agent.name)

    def _define_bankruptcy_tools(self) -> List[Dict[str, Any]]:
        """
        Define function tools for bankruptcy consultation.

        Returns:
            List of tool definitions for Realtime API
        """
        tools = [
            {
                "type": "function",
                "name": "collect_client_information",
                "description": "Collect and store basic client identification information",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "full_name": {
                            "type": "string",
                            "description": "Client's full legal name",
                        },
                        "ssn": {
                            "type": "string",
                            "description": "Social Security Number",
                        },
                        "date_of_birth": {
                            "type": "string",
                            "description": "Date of birth in YYYY-MM-DD format",
                        },
                        "phone": {
                            "type": "string",
                            "description": "Primary phone number",
                        },
                        "email": {
                            "type": "string",
                            "description": "Email address",
                        },
                    },
                    "required": ["full_name"],
                },
            },
            {
                "type": "function",
                "name": "collect_financial_data",
                "description": "Collect financial information including income, expenses, assets, or debts",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "category": {
                            "type": "string",
                            "enum": ["income", "expenses", "assets", "debts"],
                            "description": "Category of financial data",
                        },
                        "data": {
                            "type": "object",
                            "description": "Financial data as key-value pairs",
                        },
                    },
                    "required": ["category", "data"],
                },
            },
            {
                "type": "function",
                "name": "update_case_section",
                "description": "Update a specific section of the bankruptcy case",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "section": {
                            "type": "string",
                            "description": "Section identifier (e.g., 'personal_info', 'employment', 'property')",
                        },
                        "field": {
                            "type": "string",
                            "description": "Field name to update",
                        },
                        "value": {
                            "description": "Value to set",
                        },
                    },
                    "required": ["section", "field", "value"],
                },
            },
            {
                "type": "function",
                "name": "process_uploaded_document",
                "description": "Process and extract data from an uploaded document",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "document_id": {
                            "type": "string",
                            "description": "ID of uploaded document",
                        },
                        "document_type": {
                            "type": "string",
                            "enum": [
                                "pay_stub",
                                "bank_statement",
                                "tax_return",
                                "mortgage",
                                "other",
                            ],
                            "description": "Type of document",
                        },
                    },
                    "required": ["document_id"],
                },
            },
            {
                "type": "function",
                "name": "generate_bankruptcy_documents",
                "description": "Generate the complete Chapter 13 bankruptcy packet",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "include_summary": {
                            "type": "boolean",
                            "description": "Include attorney consultation summary",
                            "default": True,
                        }
                    },
                },
            },
            {
                "type": "function",
                "name": "get_case_status",
                "description": "Get current completion status of bankruptcy case forms",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
            {
                "type": "function",
                "name": "save_case_and_summary",
                "description": "Save current case state and generate consultation summary",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "notes": {
                            "type": "string",
                            "description": "Additional notes for attorney review",
                        }
                    },
                },
            },
        ]

        return tools

    def _resolve_realtime_model(self) -> str:
        """
        Resolve the realtime model to use.

        Preference:
        1. Explicit realtime model from settings.voice.realtime_model
        2. SOTA default: 'gpt-realtime'
        3. Fallback: 'gpt-4o-realtime-preview'
        """
        # Value from config, if present
        configured = (self.voice_config.realtime_model or "").strip()

        # If config explicitly sets a supported realtime model, keep it
        if configured in {
            "gpt-realtime",
            "gpt-realtime-mini",
            "gpt-4o-realtime-preview",
            "gpt-4o-mini-realtime-preview",
        }:
            return configured

        # Convert old preview model names to GA model names
        if configured.startswith("gpt-4o-realtime-preview-"):
            # Map old preview to GA model
            return "gpt-realtime"
        if configured.startswith("gpt-4o-mini-realtime-preview-"):
            # Map old mini preview to GA mini model
            return "gpt-realtime-mini"

        # Default to SOTA realtime model
        return "gpt-realtime"

    def _resolve_voice(self) -> str:
        """
        Resolve the default voice to use for audio output.
        """
        voice = (getattr(self.voice_config, "default_voice", "") or "").strip()
        # If config sets a voice, use it; otherwise choose a standard default.
        return voice or "alloy"

    def get_initial_session_config(
        self, 
        instructions: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute the initial session config that the current session will use when connecting.
        
        This mirrors the configuration payload we send during connect, including dynamic values
        such as the upstream agent instructions, tool definitions, and prompt content generated
        at runtime. Keeping this helper exposed allows transports or orchestration layers to
        precompute a CallAccept-compatible payload without opening a socket.
        
        Args:
            instructions: System instructions override. If None, uses agent's instructions.
            overrides: Additional config overrides applied on top of the session options.
            
        Returns:
            Complete session configuration dictionary ready for ephemeral token creation or session.update
        """
        model_name = self._resolve_realtime_model()
        voice_name = self._resolve_voice()
        
        # Use agent's session config as base
        session_config = self.agent.get_session_config(
            model=model_name,
            voice=voice_name
        )
        
        # Override instructions if provided
        if instructions:
            session_config["instructions"] = instructions
        
        # Apply overrides if provided
        if overrides:
            # Deep merge overrides into session_config
            def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
                result = base.copy()
                for key, value in override.items():
                    if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                        result[key] = deep_merge(result[key], value)
                    else:
                        result[key] = value
                return result
            
            session_config = deep_merge(session_config, overrides)
        
        return session_config

    def create_ephemeral_token_sync(
        self, 
        include_instructions: bool = False,
        instructions: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create ephemeral token for Realtime session (synchronous version).

        Args:
            include_instructions: If True, include instructions and tools in the session config.
            instructions: System instructions to include. If None and include_instructions is True,
                         must be provided via overrides or set separately.
            overrides: Additional config overrides applied on top of the session options.

        Returns:
            Token data including client_secret value and model/voice metadata
        """
        import requests

        # Resolve model and voice upfront for use in return value
        model_name = self._resolve_realtime_model()
        voice_name = self._resolve_voice()

        try:
            # Get initial session config (may include instructions/tools if requested)
            if include_instructions and instructions:
                session_config_dict = self.get_initial_session_config(
                    instructions=instructions,
                    overrides=overrides
                )
            else:
                # Minimal config without instructions/tools (frontend will send via session.update)
                session_config_dict = self.get_initial_session_config(overrides=overrides)
                # Remove instructions/tools if not requested
                session_config_dict.pop("instructions", None)
                session_config_dict.pop("tools", None)

            # Extract model and voice from session config if available, otherwise use defaults
            model_name = session_config_dict.get("model", model_name)
            audio_config = session_config_dict.get("audio", {})
            if audio_config and isinstance(audio_config, dict):
                output_config = audio_config.get("output", {})
                if output_config and isinstance(output_config, dict):
                    voice_name = output_config.get("voice", voice_name)

            # Session configuration used to mint the ephemeral client secret
            session_config: Dict[str, Any] = {
                "session": session_config_dict
            }

            response = requests.post(
                "https://api.openai.com/v1/realtime/client_secrets",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    # Required GA header for Realtime API
                    "OpenAI-Beta": "realtime=v1",
                },
                json=session_config,
                timeout=30.0,
            )

            response.raise_for_status()
            data = response.json()

            # Response typically: {"client_secret": {"value": "...", "expires_at": "..."}}
            client_secret = data.get("client_secret", {}) if isinstance(data, dict) else {}
            token_value = client_secret.get("value") or data.get("value")

            if not token_value:
                raise RuntimeError(
                    "Realtime client_secrets response did not contain a token value"
                )
            
            return {
                "value": token_value,
                "model": model_name,
                "voice": voice_name,
                "tools": self.tools,
            }

        except Exception as e:
            logger.error("Failed to create ephemeral token: %s", e)
            if hasattr(e, "response") and e.response is not None:
                try:
                    logger.error("Response status: %s", e.response.status_code)
                    logger.error("Response body: %s", e.response.text)
                except Exception:
                    pass
            raise

    async def create_ephemeral_token(self) -> Dict[str, Any]:
        """Async wrapper for create_ephemeral_token_sync."""
        return self.create_ephemeral_token_sync()

    def create_ephemeral_token_and_model(
        self,
        include_instructions: bool = False,
        instructions: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None
    ) -> tuple[str, str, Dict[str, Any]]:
        """
        Create ephemeral token and return (token, model, full_data) tuple.
        
        Args:
            include_instructions: If True, include instructions and tools in the session config.
            instructions: System instructions to include.
            overrides: Additional config overrides.
        
        Returns:
            Tuple of (token_value, model_name, full_token_data)
        """
        token_data = self.create_ephemeral_token_sync(
            include_instructions=include_instructions,
            instructions=instructions,
            overrides=overrides
        )
        return (token_data["value"], token_data["model"], token_data)

    def get_webrtc_config(self) -> Dict[str, Any]:
        """
        Get WebRTC configuration for client.
        
        Returns:
            WebRTC configuration dictionary
        """
        return {
            "iceServers": [
                {"urls": "stun:stun.l.google.com:19302"}
            ]
        }

    async def exchange_sdp(self, offer_sdp: str, token: str) -> str:
        """
        Exchange SDP for WebRTC session.

        Note:
            For GA Realtime API, the recommended approach is for the
            browser to POST the local SDP offer directly to:
            https://api.openai.com/v1/realtime/calls?model=<model>
            using the ephemeral key as Bearer, and then set the SDP answer.
            This method is kept as a stub for compatibility.
        """
        logger.info("SDP exchange requested - handled directly by browser in GA flow")

        # Minimal placeholder SDP answer to satisfy any legacy client expectations.
        return """v=0
o=- 0 0 IN IP4 127.0.0.1
s=-
t=0 0
a=group:BUNDLE 0
m=audio 9 UDP/TLS/RTP/SAVPF 111
c=IN IP4 0.0.0.0
a=rtcp:9 IN IP4 0.0.0.0
a=ice-ufrag:placeholder
a=ice-pwd:placeholder
a=fingerprint:sha-256 00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00
a=setup:active
a=mid:0
a=sendrecv
a=rtcp-mux
a=rtpmap:111 opus/48000/2
"""


class SOTA_Voice:
    """SOTA Voice wrapper providing high-level voice interface."""

    def __init__(
        self, settings: Settings, voice_system: Optional[ModernRealtimeVoiceSystem] = None
    ):
        """Initialize SOTA Voice."""
        self.settings = settings
        self.voice_system = voice_system or ModernRealtimeVoiceSystem(settings)

        logger.info("SOTA_Voice initialized")

    async def speak(self, text: str) -> None:
        """
        Speak text to user.

        In the Realtime API, speech is handled by the model directly.
        """
        logger.info("Speak: %s...", text[:100])

    async def get_user_input(self, prompt: str) -> str:
        """
        Get user input via voice.

        In the Realtime API, this is handled via the WebRTC session.
        """
        logger.info("Awaiting user input for: %s", prompt)
        return ""  # Placeholder for server-side only usage

    def get_tools(self) -> List[Dict[str, Any]]:
        """Get available tools for Realtime session."""
        return self.voice_system.tools

    async def create_session_token(self) -> Dict[str, Any]:
        """Create new Realtime session token."""
        return await self.voice_system.create_ephemeral_token()
    
    def get_initial_session_config(
        self,
        instructions: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Get initial session configuration.
        
        Compute the initial session config that the current session will use when connecting.
        This mirrors getInitialSessionConfig() from the OpenAI Realtime SDK.
        
        Args:
            instructions: System instructions for the agent. If None, must be provided via overrides.
            overrides: Additional config overrides applied on top of the session options.
            
        Returns:
            Complete session configuration dictionary ready for ephemeral token creation or session.update
        """
        return self.voice_system.get_initial_session_config(
            instructions=instructions,
            overrides=overrides
        )
