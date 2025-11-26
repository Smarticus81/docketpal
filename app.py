#!/usr/bin/env python3
"""
DocketVoice SOTA - Integrated Chapter 13 Voice Platform
Flask app wiring SOTA AI, SOTA Voice (OpenAI Realtime), and the
production bankruptcy agent into a single web + voice service.
"""

import asyncio
import atexit
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, jsonify, request, send_from_directory, render_template
from flask_cors import CORS

from config import Settings
from sota_ai import SOTA_AI
from sota_voice import ModernRealtimeVoiceSystem, SOTA_Voice
from sota_agent_production import SOTABankruptcyAgentProduction
from sota_forms_complete import CompleteBankruptcyCase
from sota_monitoring import SOTAMonitoring
from sota_security import SOTASecurity

# -------------------------------------------------------------------
# Logging configuration
# -------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Flask app setup
# -------------------------------------------------------------------

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

# -------------------------------------------------------------------
# Global system instances
# -------------------------------------------------------------------

settings: Optional[Settings] = None
ai_provider: Optional[SOTA_AI] = None
voice_provider: Optional[SOTA_Voice] = None
voice_system: Optional[ModernRealtimeVoiceSystem] = None
monitoring: Optional[SOTAMonitoring] = None
security: Optional[SOTASecurity] = None
production_agent: Optional[SOTABankruptcyAgentProduction] = None
current_case: Optional[CompleteBankruptcyCase] = None

loop: Optional[asyncio.AbstractEventLoop] = None

# -------------------------------------------------------------------
# System instructions and function definitions for Realtime model
# -------------------------------------------------------------------

def get_bankruptcy_consultation_instructions() -> str:
    """
    System instructions for the Realtime model driving the voice agent.

    Tone: neutral, precise, professional.
    No empathy or emotional phrases; focus on accurate data collection
    and form completion for Chapter 13 filings.
    """
    return (
        "You are DocketVoice SOTA, a professional bankruptcy intake system for Chapter 13. "
        "You conduct a structured voice interview to collect all information needed to "
        "complete the official bankruptcy forms and draft a Chapter 13 packet. "
        "Ask one focused question at a time. Use clear, concise language. "
        "Avoid empathy or emotional statements. Do not say things such as "
        "'I understand', 'I am sorry', or similar phrases.\n\n"
        "Primary goals:\n"
        "1. Determine whether the filing is Chapter 7 or Chapter 13, and set filing type.\n"
        "2. Collect all data required for forms B101, B106, B107, B109 summary, B121, and B122.\n"
        "3. Use tools to record client information, financial data, and document processing.\n"
        "4. Re-check completion status until the case is ready for attorney review.\n"
        "5. Generate the full Chapter 13 packet and consultation summary.\n\n"
        "Conversation structure:\n"
        "1) Intake and filing type decision\n"
        "2) Personal and household information\n"
        "3) Employment and all income sources (including six-month lookback)\n"
        "4) Monthly expenses\n"
        "5) Assets and property\n"
        "6) Debts, creditors, arrears, and legal history\n"
        "7) Chapter 13 plan preferences (keep house/car, plan term, approximate payment)\n\n"
        "Function usage:\n"
        "- Use collect_client_information to record identity details.\n"
        "- Use collect_financial_data for income, expenses, assets, and debts.\n"
        "- Use update_case_section for precise case field updates.\n"
        "- Use process_uploaded_document when the client uploads documents.\n"
        "- Use get_case_status to decide what to ask next.\n"
        "- Use generate_bankruptcy_documents when the case is complete.\n"
        "- Use save_case_and_summary at the end of the consultation.\n"
    )


def get_bankruptcy_function_definitions() -> list[dict[str, Any]]:
    """
    Tools definition for the Realtime session.update payload.

    Prefer to reuse the tools defined on the ModernRealtimeVoiceSystem
    so there is a single source of truth.
    """
    global voice_system
    if voice_system is not None:
        try:
            return list(voice_system.tools)
        except Exception:
            pass

    # Fallback empty list if voice_system is not ready
    return []


# -------------------------------------------------------------------
# Initialization
# -------------------------------------------------------------------

async def initialize_production_platform() -> bool:
    """
    Initialize the complete production platform:
    - Settings
    - AI (SOTA_AI)
    - Voice (SOTA_Voice + ModernRealtimeVoiceSystem)
    - Monitoring & Security
    - Bankruptcy production agent
    - Initial case object
    """
    global settings, ai_provider, voice_provider, voice_system
    global monitoring, security, production_agent, current_case

    try:
        settings = Settings()
        logger.info("Settings loaded")

        # AI provider
        ai_provider = SOTA_AI(settings)
        logger.info("AI provider initialized")

        # Voice wrapper (high-level)
        voice_provider = SOTA_Voice(settings)
        logger.info("SOTA_Voice provider created")

        # Realtime voice system (ephemeral token + tools)
        # Create with bankruptcy agent using system instructions
        instructions = get_bankruptcy_consultation_instructions()
        voice_system = ModernRealtimeVoiceSystem(settings, instructions=instructions)
        logger.info("ModernRealtimeVoiceSystem initialized")

        # Monitoring & security
        monitoring = SOTAMonitoring(settings)
        logger.info("SOTAMonitoring initialized")
        security = SOTASecurity(settings)
        logger.info("SOTASecurity initialized")

        # Production bankruptcy agent (multi-agent orchestrator)
        production_agent = SOTABankruptcyAgentProduction(
            settings=settings,
            ai_provider=ai_provider,
            voice_provider=voice_provider,
            monitoring=monitoring,
            security=security,
        )
        logger.info("SOTABankruptcyAgentProduction initialized")

        # Case object used for quick status endpoints
        current_case = production_agent.bankruptcy_case
        logger.info("Bankruptcy case initialized")

        # Required directories
        Path("generated_documents").mkdir(exist_ok=True)
        Path("uploaded_documents").mkdir(exist_ok=True)
        Path("case_files").mkdir(exist_ok=True)

        logger.info("Production platform fully initialized")
        return True

    except Exception as exc:
        logger.error("Failed to initialize production platform: %s", exc, exc_info=True)
        return False


def _startup() -> None:
    """Create event loop and run async initialization once."""
    global loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    init_ok = loop.run_until_complete(initialize_production_platform())
    if not init_ok:
        logger.error("DocketVoice SOTA initialization failed")


def _cleanup() -> None:
    """Close event loop cleanly on process exit."""
    global loop
    try:
        if loop and loop.is_running():
            # In debug reload case, loop may already be running; skip
            return
        if loop and not loop.is_closed():
            loop.close()
    except Exception:
        # Best-effort cleanup
        pass


# Run initialization at import time
_startup()
atexit.register(_cleanup)


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------

@app.route("/")
def index() -> Any:
    """
    Serve the main UI.

    If templates/index.html exists, use render_template.
    Otherwise fall back to static/index.html.
    """
    template_path = Path("templates/index.html")
    if template_path.exists():
        return render_template("index.html")

    # Fallback to static/index.html
    return send_from_directory("static", "index.html")


@app.route("/static/<path:filename>")
def static_files(filename: str) -> Any:
    """Serve static assets."""
    return send_from_directory(app.static_folder, filename)


@app.route("/api/token", methods=["GET", "POST"])
def api_token() -> Any:
    """
    Generate an ephemeral token and model name for a Realtime session.

    The client will:
    - Use ephemeral_token as Bearer auth in the Realtime WebSocket
    - Use realtime_model in the wss:// URL
    - Send session_config via a session.update event (or use precomputed config)
    
    Query params:
    - include_instructions: If true, include instructions/tools in ephemeral token session config
    """
    global voice_system

    try:
        if voice_system is None:
            logger.error("Voice system not initialized")
            return jsonify({"success": False, "error": "Voice system not initialized"}), 500

        # Check if client wants instructions included in token session config
        from flask import request
        include_instructions = request.args.get("include_instructions", "false").lower() == "true"
        
        instructions = get_bankruptcy_consultation_instructions() if include_instructions else None

        # Mint ephemeral token and model from ModernRealtimeVoiceSystem
        token, model, token_data = voice_system.create_ephemeral_token_and_model(
            include_instructions=include_instructions,
            instructions=instructions
        )

        if not token or not model:
            logger.error("Failed to create ephemeral token or model")
            return jsonify({"success": False, "error": "Failed to create token"}), 500

        # Get voice from token data
        voice_name = token_data.get("voice", "alloy")
        
        # Get initial session config for client reference
        initial_config = voice_system.get_initial_session_config(
            instructions=get_bankruptcy_consultation_instructions()
        )

        return jsonify(
            {
                "value": token,
                "model": model,
                "instructions": get_bankruptcy_consultation_instructions(),
                "tools": get_bankruptcy_function_definitions(),
                "context": None,
                "voice": voice_name,
                "session_config": initial_config,
            }
        )

    except Exception as exc:
        logger.error("Error creating ephemeral token: %s", exc, exc_info=True)
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/session-config", methods=["GET", "POST"])
def api_session_config() -> Any:
    """
    Get initial session configuration without creating a token.
    
    This mirrors getInitialSessionConfig() from the OpenAI Realtime SDK.
    Allows precomputing the session config payload without opening a socket.
    
    Query params:
    - overrides: JSON string of config overrides to apply
    """
    global voice_system
    
    try:
        if voice_system is None:
            logger.error("Voice system not initialized")
            return jsonify({"success": False, "error": "Voice system not initialized"}), 500
        
        from flask import request
        overrides = None
        if request.args.get("overrides"):
            import json
            overrides = json.loads(request.args.get("overrides"))
        
        instructions = get_bankruptcy_consultation_instructions()
        session_config = voice_system.get_initial_session_config(
            instructions=instructions,
            overrides=overrides
        )
        
        return jsonify({
            "success": True,
            "session_config": session_config,
            "agent": {
                "name": voice_system.agent.name,
                "instructions": voice_system.agent.instructions,
                "tools_count": len(voice_system.agent.tools),
                "handoffs_count": len(voice_system.agent.handoffs)
            }
        })
    
    except Exception as exc:
        logger.error("Error getting session config: %s", exc, exc_info=True)
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/webrtc-session", methods=["POST"])
def api_webrtc_session() -> Any:
    """
    Unified interface endpoint for WebRTC session creation.
    
    This endpoint implements the unified interface approach where:
    1. Browser sends SDP to this server
    2. Server combines SDP with session config and sends to OpenAI
    3. Server returns OpenAI's SDP answer to browser
    
    This puts the application server in the critical path but simplifies
    client-side code and allows server-side session configuration.
    """
    global voice_system
    
    try:
        if voice_system is None:
            logger.error("Voice system not initialized")
            return jsonify({"error": "Voice system not initialized"}), 500
        
        # Get SDP from request body
        sdp_offer = request.get_data(as_text=True)
        if not sdp_offer:
            return jsonify({"error": "No SDP offer provided"}), 400
        
        # Get session config from voice system
        instructions = get_bankruptcy_consultation_instructions()
        session_config = voice_system.get_initial_session_config(
            instructions=instructions
        )
        
        # Create FormData equivalent using requests
        import requests
        import json
        
        # Build multipart form data as per OpenAI documentation
        files = {
            'sdp': (None, sdp_offer, 'application/sdp'),
            'session': (None, json.dumps(session_config), 'application/json')
        }
        
        # Post to OpenAI Realtime API
        response = requests.post(
            "https://api.openai.com/v1/realtime/calls",
            files=files,
            headers={
                "Authorization": f"Bearer {voice_system.api_key}",
            },
            timeout=30.0
        )
        
        response.raise_for_status()
        
        # Return SDP answer to client
        answer_sdp = response.text
        return answer_sdp, 200, {'Content-Type': 'application/sdp'}
    
    except Exception as exc:
        logger.error("Error in unified interface session creation: %s", exc, exc_info=True)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/case-status", methods=["GET"])
def api_case_status() -> Any:
    """Return current case completion status and readiness flag."""
    global production_agent, current_case

    try:
        if production_agent is None or current_case is None:
            return jsonify(
                {
                    "completion": {
                        "overall_percentage": 0,
                        "forms": {},
                    },
                    "is_ready_for_filing": False,
                }
            )

        # Use the CompleteBankruptcyCase helper methods
        completion = current_case.get_completion_status()
        ready = current_case.is_ready_for_filing()

        return jsonify(
            {
                "completion": {
                    "overall_percentage": completion.get("overall", 0),
                    "forms": completion.get("forms", {}),
                },
                "is_ready_for_filing": ready,
            }
        )

    except Exception as exc:
        logger.error("Error in /api/case-status: %s", exc, exc_info=True)
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/upload-document", methods=["POST"])
def api_upload_document() -> Any:
    """
    Upload endpoint for client documents.

    For now this endpoint:
    - Saves the file into uploaded_documents/
    - Returns success + filename

    Document parsing and case mapping are handled by the production agent
    or document processor in a separate step.
    """
    try:
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file part in request"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"success": False, "error": "No selected file"}), 400

        upload_dir = Path("uploaded_documents")
        upload_dir.mkdir(exist_ok=True)

        save_path = upload_dir / file.filename
        file.save(save_path)

        logger.info("Uploaded document saved at: %s", save_path)

        return jsonify(
            {
                "success": True,
                "filename": file.filename,
                "path": str(save_path),
            }
        )

    except Exception as exc:
        logger.error("Error in /api/upload-document: %s", exc, exc_info=True)
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/health", methods=["GET"])
def health() -> Any:
    """Simple health endpoint for monitoring."""
    global settings, ai_provider, voice_system, production_agent

    status: Dict[str, Any] = {
        "status": "ok",
        "ai_initialized": ai_provider is not None,
        "voice_system_initialized": voice_system is not None,
        "production_agent_initialized": production_agent is not None,
        "api_key_configured": bool(settings and settings.ai.openai_api_key),
        "version": "2.0.0-integrated",
    }
    return jsonify(status)


# -------------------------------------------------------------------
# Main entry point
# -------------------------------------------------------------------

if __name__ == "__main__":
    # Ensure basic directories exist for templates and static files
    Path("templates").mkdir(exist_ok=True)
    Path("static").mkdir(exist_ok=True)

    logger.info("Starting Flask app on 0.0.0.0:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
