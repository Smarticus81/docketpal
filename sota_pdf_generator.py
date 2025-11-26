"""
SOTA PDF Generator Module
Generate official bankruptcy forms as PDFs.
"""
import logging
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from sota_forms_complete import CompleteBankruptcyCase
from config import Settings

logger = logging.getLogger(__name__)


class SOTAPDFGenerator:
    """PDF generator for bankruptcy forms."""
    
    def __init__(self, settings: Settings):
        """Initialize PDF generator."""
        self.settings = settings
        self.output_dir = Path(settings.documents.output_directory)
        self.output_dir.mkdir(exist_ok=True)
        
        logger.info(f"SOTAPDFGenerator initialized, output: {self.output_dir}")
    
    def generate_chapter13_packet(self, bankruptcy_case: CompleteBankruptcyCase) -> Dict[str, Any]:
        """
        Generate complete Chapter 13 packet.
        
        Args:
            bankruptcy_case: Complete case data
            
        Returns:
            Dictionary with generated file paths
        """
        logger.info("Generating Chapter 13 packet")
        
        files = []
        
        # Generate each form
        files.append(self.generate_b101(bankruptcy_case))
        files.append(self.generate_b106(bankruptcy_case))
        files.append(self.generate_b107(bankruptcy_case))
        files.append(self.generate_b121(bankruptcy_case))
        files.append(self.generate_b122(bankruptcy_case))
        files.append(self.generate_case_summary(bankruptcy_case))
        
        logger.info(f"Generated {len(files)} documents")
        
        return {
            "files": files,
            "timestamp": datetime.utcnow().isoformat(),
            "case_id": bankruptcy_case.case_id
        }
    
    def generate_b101(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate Form B101 - Voluntary Petition."""
        filename = f"Form_B101_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,
            textColor=colors.black,
            spaceAfter=30,
            alignment=1  # Center
        )
        
        story.append(Paragraph("Form B101", title_style))
        story.append(Paragraph("Voluntary Petition for Individuals Filing for Bankruptcy", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Debtor information
        form = bankruptcy_case.form_b101
        
        data = [
            ["Field", "Value"],
            ["Debtor Name", f"{form.debtor_first_name or ''} {form.debtor_middle_name or ''} {form.debtor_last_name or ''}".strip()],
            ["Address", f"{form.street_address or ''}"],
            ["City, State, ZIP", f"{form.city or ''}, {form.state or ''} {form.zip_code or ''}"],
            ["County", form.county or ""],
            ["SSN (last 4)", form.ssn_last_4 or ""],
            ["Chapter", form.chapter],
            ["Joint Filing", "Yes" if form.joint_filing else "No"],
        ]
        
        if form.joint_filing and form.spouse_first_name:
            data.append(["Spouse Name", f"{form.spouse_first_name} {form.spouse_last_name or ''}"])
        
        table = Table(data, colWidths=[2.5*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        
        doc.build(story)
        logger.info(f"Generated B101: {filename}")
        return filename
    
    def generate_b106(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate Form B106 - Schedules."""
        filename = f"Form_B106_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("Form B106 - Schedules of Assets and Liabilities", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        form = bankruptcy_case.form_b106
        
        # Schedule A/B: Property
        story.append(Paragraph("Schedule A/B: Property", styles['Heading2']))
        
        if form.real_property or form.personal_property:
            property_data = [["Description", "Type", "Value", "Secured Claim"]]
            
            for prop in form.real_property:
                property_data.append([
                    prop.description,
                    prop.property_type,
                    f"${prop.current_value:,.2f}",
                    f"${prop.secured_claim_amount:,.2f}"
                ])
            
            for prop in form.personal_property:
                property_data.append([
                    prop.description,
                    prop.property_type,
                    f"${prop.current_value:,.2f}",
                    f"${prop.secured_claim_amount:,.2f}"
                ])
            
            prop_table = Table(property_data, colWidths=[2.5*inch, 1.5*inch, 1*inch, 1*inch])
            prop_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(prop_table)
        else:
            story.append(Paragraph("No property listed", styles['Normal']))
        
        story.append(Spacer(1, 0.2*inch))
        
        # Schedule D: Secured Debts
        story.append(Paragraph("Schedule D: Secured Debts", styles['Heading2']))
        
        if form.secured_debts:
            debt_data = [["Creditor", "Amount", "Monthly Payment"]]
            
            for debt in form.secured_debts:
                debt_data.append([
                    debt.creditor_name,
                    f"${debt.amount:,.2f}",
                    f"${debt.monthly_payment or 0:,.2f}"
                ])
            
            debt_table = Table(debt_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
            debt_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(debt_table)
        else:
            story.append(Paragraph("No secured debts listed", styles['Normal']))
        
        story.append(Spacer(1, 0.2*inch))
        
        # Schedule E/F: Unsecured Debts
        story.append(Paragraph("Schedule E/F: Unsecured Debts", styles['Heading2']))
        
        if form.nonpriority_unsecured_debts:
            unsec_data = [["Creditor", "Amount"]]
            
            for debt in form.nonpriority_unsecured_debts:
                unsec_data.append([debt.creditor_name, f"${debt.amount:,.2f}"])
            
            unsec_table = Table(unsec_data, colWidths=[4*inch, 2*inch])
            unsec_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(unsec_table)
        else:
            story.append(Paragraph("No unsecured debts listed", styles['Normal']))
        
        doc.build(story)
        logger.info(f"Generated B106: {filename}")
        return filename
    
    def generate_b107(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate Form B107 - Statement of Financial Affairs."""
        filename = f"Form_B107_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("Form B107 - Statement of Financial Affairs", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        form = bankruptcy_case.form_b107
        
        data = [
            ["Field", "Value"],
            ["Current Employer", form.current_employer or ""],
            ["Employment Status", form.employment_status or ""],
            ["Occupation", form.occupation or ""],
            ["Income Last Year", f"${form.income_last_year or 0:,.2f}"],
            ["Income Year Before", f"${form.income_year_before_last or 0:,.2f}"],
        ]
        
        table = Table(data, colWidths=[3*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        
        doc.build(story)
        logger.info(f"Generated B107: {filename}")
        return filename
    
    def generate_b121(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate Form B121 - Statement of Monthly Income."""
        filename = f"Form_B121_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("Form B121 - Statement of Your Current Monthly Income", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        form = bankruptcy_case.form_b121
        
        data = [
            ["Income Source", "Debtor", "Spouse"],
            ["Gross Wages", f"${form.gross_wages_debtor or 0:,.2f}", f"${form.gross_wages_spouse or 0:,.2f}"],
            ["Business Income", f"${form.business_income_debtor or 0:,.2f}", f"${form.business_income_spouse or 0:,.2f}"],
            ["Rental Income", f"${form.rental_income_debtor or 0:,.2f}", f"${form.rental_income_spouse or 0:,.2f}"],
            ["Interest/Dividends", f"${form.interest_dividends_debtor or 0:,.2f}", f"${form.interest_dividends_spouse or 0:,.2f}"],
            ["Other Income", f"${form.other_income_debtor or 0:,.2f}", f"${form.other_income_spouse or 0:,.2f}"],
            ["", "", ""],
            ["Total Monthly Income", f"${form.total_monthly_income or 0:,.2f}", ""],
        ]
        
        table = Table(data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),
            ('LINEABOVE', (0, -1), (-1, -1), 2, colors.black)
        ]))
        
        story.append(table)
        
        doc.build(story)
        logger.info(f"Generated B121: {filename}")
        return filename
    
    def generate_b122(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate Form B122 - Calculation of Disposable Income."""
        filename = f"Form_B122_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("Form B122 - Chapter 13 Calculation of Disposable Income", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        form = bankruptcy_case.form_b122
        
        data = [
            ["Item", "Amount"],
            ["Current Monthly Income", f"${form.current_monthly_income or 0:,.2f}"],
            ["", ""],
            ["Deductions:", ""],
            ["Food, Clothing, Household", f"${form.food_clothing_household or 0:,.2f}"],
            ["Health Care", f"${form.health_care or 0:,.2f}"],
            ["Housing & Utilities", f"${form.housing_utilities or 0:,.2f}"],
            ["Transportation", f"${(form.transportation_ownership or 0) + (form.transportation_operating or 0):,.2f}"],
            ["Taxes", f"${form.taxes or 0:,.2f}"],
            ["Child Care", f"${form.child_care or 0:,.2f}"],
            ["Telecom", f"${form.telecom or 0:,.2f}"],
            ["", ""],
            ["Monthly Disposable Income", f"${form.monthly_disposable_income or 0:,.2f}"],
            ["60-Month Total", f"${form.total_disposable_income_60_months or 0:,.2f}"],
        ]
        
        table = Table(data, colWidths=[4*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -2), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('LINEABOVE', (0, -2), (-1, -2), 2, colors.black)
        ]))
        
        story.append(table)
        
        doc.build(story)
        logger.info(f"Generated B122: {filename}")
        return filename
    
    def generate_case_summary(self, bankruptcy_case: CompleteBankruptcyCase) -> str:
        """Generate attorney consultation summary."""
        filename = f"Consultation_Summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.output_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("Chapter 13 Consultation Summary", styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        # Case completion status
        status = bankruptcy_case.get_completion_status()
        
        story.append(Paragraph(f"Overall Completion: {status['overall_percentage']}%", styles['Heading2']))
        story.append(Spacer(1, 0.1*inch))
        
        # Form status
        form_data = [["Form", "Completion"]]
        for form_id, form_info in status['forms'].items():
            form_data.append([f"{form_id}: {form_info['name']}", f"{form_info['percentage']}%"])
        
        form_table = Table(form_data, colWidths=[4*inch, 2*inch])
        form_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(form_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Ready for filing
        ready = bankruptcy_case.is_ready_for_filing()
        story.append(Paragraph(f"Ready for Filing: {'Yes' if ready else 'No'}", styles['Heading2']))
        
        if not ready:
            story.append(Paragraph("Additional information required before filing.", styles['Normal']))
        
        doc.build(story)
        logger.info(f"Generated summary: {filename}")
        return filename
