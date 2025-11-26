"""
SOTA Agent Production Module
Multi-agent orchestration for Chapter 13 bankruptcy consultation.
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from config import Settings
from sota_ai import SOTA_AI
from sota_voice import SOTA_Voice
from sota_monitoring import SOTAMonitoring
from sota_security import SOTASecurity
from sota_document_processor import SOTADocumentProcessor
from sota_pdf_generator import SOTAPDFGenerator
from sota_forms_complete import CompleteBankruptcyCase, FilingType
from sota_questions import QuestionCategory, CATEGORY_FIELDS, get_question_for_field, QUESTION_BANK
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)


class SOTABankruptcyAgentProduction:
    """
    Multi-agent bankruptcy consultation orchestrator.
    Manages the complete Chapter 13 workflow using SOTA modules only.
    """
    
    def __init__(
        self,
        settings: Settings,
        ai: SOTA_AI,
        voice: SOTA_Voice,
        monitoring: SOTAMonitoring,
        security: SOTASecurity
    ):
        """Initialize bankruptcy agent system."""
        self.settings = settings
        self.ai = ai
        self.voice = voice
        self.monitoring = monitoring
        self.security = security
        
        # Initialize document processor and PDF generator
        self.document_processor = SOTADocumentProcessor(settings, ai)
        self.pdf_generator = SOTAPDFGenerator(settings)
        
        # Initialize case
        self.bankruptcy_case = CompleteBankruptcyCase(
            case_id=str(uuid.uuid4()),
            created_at=datetime.utcnow().isoformat()
        )
        
        # Conversation state
        self.conversation_history: List[Dict[str, str]] = []
        self.current_question_category: Optional[QuestionCategory] = None
        
        logger.info(f"SOTABankruptcyAgentProduction initialized, case_id: {self.bankruptcy_case.case_id}")
    
    async def start_complete_consultation(self) -> Dict[str, Any]:
        """
        Run complete Chapter 13 consultation workflow.
        
        Returns:
            Consultation result with generated documents
        """
        logger.info("Starting complete Chapter 13 consultation")
        
        # Step 1: Welcome and context
        await self._welcome_and_set_context()
        
        # Step 2: Determine filing type
        await self._determine_filing_type()
        
        # Step 3: Process any uploaded documents
        await self.process_uploaded_documents()
        
        # Step 4: Run interview loop
        await self.run_interview_loop()
        
        # Step 5: Final review
        await self._conduct_final_review()
        
        # Step 6: Generate documents
        result = await self.generate_all_documents()
        
        # Step 7: Generate summary
        await self.generate_consultation_summary()
        
        logger.info("Consultation complete")
        
        return result
    
    async def _welcome_and_set_context(self) -> None:
        """Welcome user and set context. No empathy language."""
        message = """DocketVoice SOTA Chapter 13 system initialized.
This system will collect information required for Chapter 13 bankruptcy filing.
The process involves answering questions about your financial situation.
All information is confidential."""
        
        self.conversation_history.append({
            "role": "assistant",
            "content": message
        })
        
        logger.info("Context set")
    
    async def _determine_filing_type(self) -> None:
        """Determine filing type with preference for Chapter 13."""
        # For this system, we default to Chapter 13
        self.bankruptcy_case.filing_type = FilingType.CHAPTER_13
        
        message = "Filing type set to Chapter 13."
        self.conversation_history.append({
            "role": "assistant",
            "content": message
        })
        
        logger.info("Filing type: Chapter 13")
    
    async def _help_determine_filing_type(self) -> FilingType:
        """
        Rule-based filing type determination.
        
        Returns:
            Recommended filing type
        """
        # Simple rule: if has regular income, recommend Chapter 13
        # This is a simplified version
        
        if self.bankruptcy_case.form_b121.total_monthly_income:
            if self.bankruptcy_case.form_b121.total_monthly_income > 0:
                return FilingType.CHAPTER_13
        
        return FilingType.CHAPTER_13  # Default
    
    async def process_uploaded_documents(self) -> Dict[str, Any]:
        """
        Process all uploaded documents.
        
        Returns:
            Processing results
        """
        logger.info("Processing uploaded documents")
        
        upload_dir = Path(self.settings.documents.upload_directory)
        
        if not upload_dir.exists():
            logger.info("No upload directory found")
            return {"processed": 0, "files": []}
        
        results = []
        
        # Process all files in upload directory
        for file_path in upload_dir.glob("*"):
            if file_path.is_file():
                try:
                    result = await self.document_processor.process_document(
                        file_path,
                        self.bankruptcy_case
                    )
                    results.append(result)
                except Exception as e:
                    logger.error(f"Failed to process {file_path}: {e}")
        
        logger.info(f"Processed {len(results)} documents")
        
        return {
            "processed": len(results),
            "files": results
        }
    
    async def run_interview_loop(self) -> None:
        """Run category-by-category interview until complete."""
        logger.info("Starting interview loop")
        
        # Define category order
        categories = [
            QuestionCategory.PERSONAL_INFO,
            QuestionCategory.EMPLOYMENT,
            QuestionCategory.INCOME,
            QuestionCategory.EXPENSES,
            QuestionCategory.PROPERTY,
            QuestionCategory.DEBTS,
            QuestionCategory.FINANCIAL_HISTORY,
            QuestionCategory.LEGAL_HISTORY,
        ]
        
        for category in categories:
            self.current_question_category = category
            await self._interview_category(category)
            
            # Check if we can skip remaining categories based on completion
            status = self.bankruptcy_case.get_completion_status()
            if status["overall_percentage"] >= 90:
                logger.info("High completion reached, skipping remaining categories")
                break
        
        logger.info("Interview loop complete")
    
    async def _interview_category(self, category: QuestionCategory) -> None:
        """
        Interview for a specific category.
        
        Args:
            category: Question category
        """
        logger.info(f"Interviewing category: {category}")
        
        # Get fields for this category
        fields = CATEGORY_FIELDS.get(category, [])
        
        for field_key in fields:
            # Check if field is already filled
            if self._is_field_filled(field_key):
                logger.info(f"Field {field_key} already filled, skipping")
                continue
            
            # Ask question
            await self._ask_and_process_question(field_key)
    
    def _is_field_filled(self, field_key: str) -> bool:
        """
        Check if a field is already filled.
        
        Args:
            field_key: Field identifier
            
        Returns:
            True if field has value
        """
        # This is a simplified check
        # In production, would check actual form fields
        return False
    
    async def _ask_and_process_question(self, field_key: str) -> None:
        """
        Ask question, get response, parse, and apply to case.
        
        Args:
            field_key: Field to ask about
        """
        # Get question
        question = get_question_for_field(field_key)
        
        logger.info(f"Asking: {question}")
        
        # In a real implementation, this would:
        # 1. Send question via voice
        # 2. Wait for user response
        # 3. Use AI to parse and normalize response
        # 4. Apply to case
        
        # For now, log the question
        self.conversation_history.append({
            "role": "assistant",
            "content": question
        })
    
    async def _apply_response_to_case(self, field_key: str, value: Any) -> None:
        """
        Apply response to bankruptcy case.
        
        Args:
            field_key: Field identifier
            value: Value to set
        """
        # Map field_key to actual form field
        # This is a simplified version
        
        # Example mappings
        if field_key == "debtor_first_name":
            self.bankruptcy_case.form_b101.debtor_first_name = str(value)
        elif field_key == "debtor_last_name":
            self.bankruptcy_case.form_b101.debtor_last_name = str(value)
        elif field_key == "street_address":
            self.bankruptcy_case.form_b101.street_address = str(value)
        elif field_key == "gross_wages_debtor":
            self.bankruptcy_case.form_b121.gross_wages_debtor = float(value)
        
        # Update timestamp
        self.bankruptcy_case.updated_at = datetime.utcnow().isoformat()
        
        logger.info(f"Applied {field_key} = {value}")
    
    def _compute_completion_status(self) -> Dict[str, Any]:
        """Get current completion status."""
        return self.bankruptcy_case.get_completion_status()
    
    async def _conduct_final_review(self) -> None:
        """Conduct final review of collected information."""
        logger.info("Conducting final review")
        
        status = self._compute_completion_status()
        
        message = f"""Data collection complete.
Overall completion: {status['overall_percentage']}%

Form status:"""
        
        for form_id, form_info in status['forms'].items():
            message += f"\n{form_id}: {form_info['percentage']}%"
        
        self.conversation_history.append({
            "role": "assistant",
            "content": message
        })
        
        logger.info("Final review complete")
    
    async def generate_all_documents(self) -> Dict[str, Any]:
        """
        Generate all bankruptcy documents.
        
        Returns:
            Generated document information
        """
        logger.info("Generating all documents")
        
        result = self.pdf_generator.generate_chapter13_packet(self.bankruptcy_case)
        
        message = f"Generated {len(result['files'])} documents."
        self.conversation_history.append({
            "role": "assistant",
            "content": message
        })
        
        return result
    
    async def generate_consultation_summary(self) -> str:
        """
        Generate attorney consultation summary.
        
        Returns:
            Summary filename
        """
        logger.info("Generating consultation summary")
        
        filename = self.pdf_generator.generate_case_summary(self.bankruptcy_case)
        
        logger.info(f"Summary generated: {filename}")
        
        return filename
    
    def get_case_status(self) -> Dict[str, Any]:
        """
        Get current case status.
        
        Returns:
            Status dictionary
        """
        status = self._compute_completion_status()
        ready = self.bankruptcy_case.is_ready_for_filing()
        
        return {
            "case_id": self.bankruptcy_case.case_id,
            "filing_type": self.bankruptcy_case.filing_type,
            "completion": status,
            "is_ready_for_filing": ready,
            "updated_at": self.bankruptcy_case.updated_at
        }
    
    async def handle_tool_call(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle tool call from Realtime API.
        
        Args:
            tool_name: Name of tool called
            parameters: Tool parameters
            
        Returns:
            Tool result
        """
        logger.info(f"Tool call: {tool_name}")
        
        if tool_name == "collect_client_information":
            return await self._tool_collect_client_info(parameters)
        
        elif tool_name == "collect_financial_data":
            return await self._tool_collect_financial_data(parameters)
        
        elif tool_name == "update_case_section":
            return await self._tool_update_case_section(parameters)
        
        elif tool_name == "process_uploaded_document":
            return await self._tool_process_document(parameters)
        
        elif tool_name == "generate_bankruptcy_documents":
            return await self.generate_all_documents()
        
        elif tool_name == "get_case_status":
            return self.get_case_status()
        
        elif tool_name == "save_case_and_summary":
            summary = await self.generate_consultation_summary()
            return {"summary": summary, "case_id": self.bankruptcy_case.case_id}
        
        else:
            logger.warning(f"Unknown tool: {tool_name}")
            return {"error": f"Unknown tool: {tool_name}"}
    
    async def _tool_collect_client_info(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle collect_client_information tool."""
        if "full_name" in params:
            parts = params["full_name"].split()
            if len(parts) >= 2:
                self.bankruptcy_case.form_b101.debtor_first_name = parts[0]
                self.bankruptcy_case.form_b101.debtor_last_name = parts[-1]
                if len(parts) > 2:
                    self.bankruptcy_case.form_b101.debtor_middle_name = " ".join(parts[1:-1])
        
        if "ssn" in params:
            self.bankruptcy_case.form_b101.ssn_last_4 = params["ssn"][-4:]
        
        if "phone" in params:
            # Store in case metadata (not shown in this simplified version)
            pass
        
        if "email" in params:
            # Store in case metadata
            pass
        
        return {"status": "collected"}
    
    async def _tool_collect_financial_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle collect_financial_data tool."""
        category = params.get("category")
        data = params.get("data", {})
        
        if category == "income":
            if "gross_wages" in data:
                self.bankruptcy_case.form_b121.gross_wages_debtor = float(data["gross_wages"])
        
        elif category == "expenses":
            if "housing" in data:
                self.bankruptcy_case.form_b122.housing_utilities = float(data["housing"])
        
        return {"status": "collected", "category": category}
    
    async def _tool_update_case_section(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle update_case_section tool."""
        section = params.get("section")
        field = params.get("field")
        value = params.get("value")
        
        # Apply to case
        await self._apply_response_to_case(field, value)
        
        return {"status": "updated", "section": section, "field": field}
    
    async def _tool_process_document(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle process_uploaded_document tool."""
        doc_id = params.get("document_id")
        
        # Find document and process
        upload_dir = Path(self.settings.documents.upload_directory)
        doc_path = upload_dir / doc_id
        
        if doc_path.exists():
            result = await self.document_processor.process_document(
                doc_path,
                self.bankruptcy_case
            )
            return result
        else:
            return {"error": "Document not found"}
