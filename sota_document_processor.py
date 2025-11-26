"""
SOTA Document Processor Module
OCR, classification, and data extraction from uploaded documents.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from sota_ai import SOTA_AI
from sota_forms_complete import CompleteBankruptcyCase, Property, Debt, PropertyType, DebtType
from config import Settings

logger = logging.getLogger(__name__)


class DocumentType:
    """Document type classifications."""
    PAY_STUB = "pay_stub"
    BANK_STATEMENT = "bank_statement"
    TAX_RETURN = "tax_return"
    MORTGAGE_STATEMENT = "mortgage_statement"
    CREDIT_CARD_STATEMENT = "credit_card_statement"
    UTILITY_BILL = "utility_bill"
    VEHICLE_TITLE = "vehicle_title"
    OTHER = "other"


class SOTADocumentProcessor:
    """Document processing with OCR and AI extraction."""
    
    def __init__(self, settings: Settings, ai: SOTA_AI):
        """Initialize document processor."""
        self.settings = settings
        self.ai = ai
        self.doc_config = settings.documents
        
        logger.info("SOTADocumentProcessor initialized")
    
    async def process_document(
        self,
        file_path: Path,
        bankruptcy_case: CompleteBankruptcyCase
    ) -> Dict[str, Any]:
        """
        Process uploaded document and update bankruptcy case.
        
        Args:
            file_path: Path to uploaded document
            bankruptcy_case: Case to update
            
        Returns:
            Processing result with extracted data
        """
        logger.info(f"Processing document: {file_path}")
        
        # Step 1: Extract text (OCR if needed)
        text = await self._extract_text(file_path)
        
        # Step 2: Classify document type
        doc_type = await self._classify_document(text)
        logger.info(f"Classified as: {doc_type}")
        
        # Step 3: Extract structured data
        extracted_data = await self._extract_data(text, doc_type)
        
        # Step 4: Update bankruptcy case
        self._apply_to_case(extracted_data, doc_type, bankruptcy_case)
        
        return {
            "file_path": str(file_path),
            "document_type": doc_type,
            "extracted_data": extracted_data,
            "status": "processed"
        }
    
    async def _extract_text(self, file_path: Path) -> str:
        """
        Extract text from document.
        
        Args:
            file_path: Path to document
            
        Returns:
            Extracted text
        """
        # For PDF files, use PyPDF2 or similar
        # For images, use OCR (pytesseract)
        # Simplified implementation
        
        extension = file_path.suffix.lower()
        
        if extension == '.pdf':
            return await self._extract_pdf_text(file_path)
        elif extension in ['.png', '.jpg', '.jpeg', '.tiff']:
            return await self._extract_image_text(file_path)
        else:
            logger.warning(f"Unsupported file type: {extension}")
            return ""
    
    async def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF."""
        try:
            import PyPDF2
            
            text = ""
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            
            return text
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return ""
    
    async def _extract_image_text(self, file_path: Path) -> str:
        """Extract text from image using OCR."""
        if not self.doc_config.enable_ocr:
            logger.warning("OCR disabled")
            return ""
        
        try:
            import pytesseract
            from PIL import Image
            
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image, lang=self.doc_config.ocr_language)
            return text
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return ""
    
    async def _classify_document(self, text: str) -> str:
        """
        Classify document type using AI.
        
        Args:
            text: Document text
            
        Returns:
            Document type
        """
        prompt = f"""Classify this document into one of these types:
- pay_stub
- bank_statement
- tax_return
- mortgage_statement
- credit_card_statement
- utility_bill
- vehicle_title
- other

Document text (first 500 chars):
{text[:500]}

Return only the document type."""

        messages = [
            {"role": "system", "content": "You are a document classifier. Return only the document type."},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.ai.chat_completion(messages, temperature=0.0)
        doc_type = response.strip().lower()
        
        # Validate
        valid_types = [
            DocumentType.PAY_STUB,
            DocumentType.BANK_STATEMENT,
            DocumentType.TAX_RETURN,
            DocumentType.MORTGAGE_STATEMENT,
            DocumentType.CREDIT_CARD_STATEMENT,
            DocumentType.UTILITY_BILL,
            DocumentType.VEHICLE_TITLE,
            DocumentType.OTHER
        ]
        
        if doc_type not in valid_types:
            doc_type = DocumentType.OTHER
        
        return doc_type
    
    async def _extract_data(self, text: str, doc_type: str) -> Dict[str, Any]:
        """
        Extract structured data from document.
        
        Args:
            text: Document text
            doc_type: Document type
            
        Returns:
            Extracted structured data
        """
        # Define schema based on document type
        schemas = {
            DocumentType.PAY_STUB: "gross_pay (float), net_pay (float), pay_period_start (string), pay_period_end (string), employer_name (string)",
            DocumentType.BANK_STATEMENT: "account_number (string), balance (float), statement_date (string), bank_name (string)",
            DocumentType.TAX_RETURN: "total_income (float), tax_year (string), filing_status (string)",
            DocumentType.MORTGAGE_STATEMENT: "property_address (string), principal_balance (float), monthly_payment (float), lender_name (string)",
            DocumentType.CREDIT_CARD_STATEMENT: "creditor_name (string), balance (float), minimum_payment (float), account_number (string)",
            DocumentType.UTILITY_BILL: "utility_type (string), amount (float), due_date (string)",
            DocumentType.VEHICLE_TITLE: "make (string), model (string), year (string), vin (string), owner_name (string)",
        }
        
        schema = schemas.get(doc_type, "Extract any relevant financial information")
        
        extracted = await self.ai.extract_structured_data(
            text=text,
            schema_description=schema
        )
        
        return extracted
    
    def _apply_to_case(
        self,
        extracted_data: Dict[str, Any],
        doc_type: str,
        bankruptcy_case: CompleteBankruptcyCase
    ) -> None:
        """
        Apply extracted data to bankruptcy case.
        
        Args:
            extracted_data: Extracted data
            doc_type: Document type
            bankruptcy_case: Case to update
        """
        try:
            if doc_type == DocumentType.PAY_STUB:
                # Update income
                if "gross_pay" in extracted_data:
                    bankruptcy_case.form_b121.gross_wages_debtor = float(extracted_data["gross_pay"])
                if "employer_name" in extracted_data:
                    bankruptcy_case.form_b107.current_employer = extracted_data["employer_name"]
            
            elif doc_type == DocumentType.BANK_STATEMENT:
                # Add to property
                if "balance" in extracted_data and "bank_name" in extracted_data:
                    prop = Property(
                        description=f"Bank account at {extracted_data.get('bank_name', 'Unknown')}",
                        property_type=PropertyType.BANK_ACCOUNT,
                        current_value=float(extracted_data["balance"])
                    )
                    bankruptcy_case.form_b106.personal_property.append(prop)
            
            elif doc_type == DocumentType.TAX_RETURN:
                # Update income history
                if "total_income" in extracted_data:
                    bankruptcy_case.form_b107.income_last_year = float(extracted_data["total_income"])
            
            elif doc_type == DocumentType.MORTGAGE_STATEMENT:
                # Add secured debt
                if "principal_balance" in extracted_data:
                    debt = Debt(
                        creditor_name=extracted_data.get("lender_name", "Mortgage lender"),
                        debt_type=DebtType.SECURED,
                        amount=float(extracted_data["principal_balance"]),
                        monthly_payment=float(extracted_data.get("monthly_payment", 0))
                    )
                    bankruptcy_case.form_b106.secured_debts.append(debt)
            
            elif doc_type == DocumentType.CREDIT_CARD_STATEMENT:
                # Add unsecured debt
                if "balance" in extracted_data:
                    debt = Debt(
                        creditor_name=extracted_data.get("creditor_name", "Credit card"),
                        debt_type=DebtType.UNSECURED_NONPRIORITY,
                        amount=float(extracted_data["balance"]),
                        account_number=extracted_data.get("account_number")
                    )
                    bankruptcy_case.form_b106.nonpriority_unsecured_debts.append(debt)
            
            logger.info(f"Applied {doc_type} data to case")
        
        except Exception as e:
            logger.error(f"Failed to apply data to case: {e}")
