"""
SOTA Forms Complete Module
Complete Chapter 13 bankruptcy form models.
"""
from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import date
from pydantic import BaseModel, Field


class FilingType(str, Enum):
    """Bankruptcy filing type."""
    CHAPTER_7 = "chapter_7"
    CHAPTER_13 = "chapter_13"


class MaritalStatus(str, Enum):
    """Marital status options."""
    SINGLE = "single"
    MARRIED = "married"
    SEPARATED = "separated"
    DIVORCED = "divorced"
    WIDOWED = "widowed"


class EmploymentStatus(str, Enum):
    """Employment status options."""
    EMPLOYED = "employed"
    SELF_EMPLOYED = "self_employed"
    UNEMPLOYED = "unemployed"
    RETIRED = "retired"
    DISABLED = "disabled"


class PropertyType(str, Enum):
    """Property type classification."""
    REAL_ESTATE = "real_estate"
    VEHICLE = "vehicle"
    BANK_ACCOUNT = "bank_account"
    RETIREMENT = "retirement"
    PERSONAL_PROPERTY = "personal_property"
    OTHER = "other"


class DebtType(str, Enum):
    """Debt classification."""
    SECURED = "secured"
    UNSECURED_PRIORITY = "unsecured_priority"
    UNSECURED_NONPRIORITY = "unsecured_nonpriority"


# Form B101: Voluntary Petition
class FormB101(BaseModel):
    """Form B101 - Voluntary Petition for Individuals Filing for Bankruptcy."""
    
    # Debtor information
    debtor_first_name: Optional[str] = None
    debtor_middle_name: Optional[str] = None
    debtor_last_name: Optional[str] = None
    debtor_suffix: Optional[str] = None
    
    # Spouse information (if joint filing)
    spouse_first_name: Optional[str] = None
    spouse_middle_name: Optional[str] = None
    spouse_last_name: Optional[str] = None
    spouse_suffix: Optional[str] = None
    
    # Contact information
    street_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    county: Optional[str] = None
    
    mailing_address_different: bool = False
    mailing_street: Optional[str] = None
    mailing_city: Optional[str] = None
    mailing_state: Optional[str] = None
    mailing_zip: Optional[str] = None
    
    # Identification
    ssn_last_4: Optional[str] = None
    spouse_ssn_last_4: Optional[str] = None
    
    # Filing details
    chapter: str = "13"
    joint_filing: bool = False
    
    # Venue
    district: Optional[str] = None
    division: Optional[str] = None


# Form B106: Schedules of Assets and Liabilities
class Property(BaseModel):
    """Property item."""
    description: str
    property_type: PropertyType
    current_value: float
    secured_claim_amount: float = 0.0
    
    class Config:
        use_enum_values = True


class Debt(BaseModel):
    """Debt item."""
    creditor_name: str
    debt_type: DebtType
    amount: float
    monthly_payment: Optional[float] = None
    account_number: Optional[str] = None
    
    class Config:
        use_enum_values = True


class FormB106(BaseModel):
    """Form B106 - Schedules of Assets and Liabilities."""
    
    # Schedule A/B: Property
    real_property: List[Property] = Field(default_factory=list)
    personal_property: List[Property] = Field(default_factory=list)
    
    # Schedule C: Property Claimed as Exempt
    exemptions: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Schedule D: Creditors Who Have Claims Secured by Property
    secured_debts: List[Debt] = Field(default_factory=list)
    
    # Schedule E/F: Creditors Who Have Unsecured Claims
    priority_unsecured_debts: List[Debt] = Field(default_factory=list)
    nonpriority_unsecured_debts: List[Debt] = Field(default_factory=list)
    
    # Schedule G: Executory Contracts and Unexpired Leases
    contracts_and_leases: List[str] = Field(default_factory=list)
    
    # Schedule H: Codebtors
    codebtors: List[str] = Field(default_factory=list)


# Form B107: Statement of Financial Affairs
class FormB107(BaseModel):
    """Form B107 - Statement of Financial Affairs for Individuals."""
    
    # Income
    income_last_year: Optional[float] = None
    income_year_before_last: Optional[float] = None
    income_current_year: Optional[float] = None
    
    # Employment
    current_employer: Optional[str] = None
    employment_status: Optional[EmploymentStatus] = None
    occupation: Optional[str] = None
    
    # Legal actions
    lawsuits_pending: List[str] = Field(default_factory=list)
    foreclosures_repossessions: List[str] = Field(default_factory=list)
    
    # Transfers
    property_transfers_last_year: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Financial accounts
    closed_accounts: List[str] = Field(default_factory=list)
    safe_deposit_boxes: List[str] = Field(default_factory=list)


# Form B121: Statement of Your Current Monthly Income
class FormB121(BaseModel):
    """Form B121 - Statement of Your Current Monthly Income."""
    
    # Marital and household status
    marital_status: Optional[MaritalStatus] = None
    household_size: Optional[int] = None
    
    # Debtor income
    gross_wages_debtor: Optional[float] = None
    business_income_debtor: Optional[float] = None
    rental_income_debtor: Optional[float] = None
    interest_dividends_debtor: Optional[float] = None
    other_income_debtor: Optional[float] = None
    
    # Spouse income (if applicable)
    gross_wages_spouse: Optional[float] = None
    business_income_spouse: Optional[float] = None
    rental_income_spouse: Optional[float] = None
    interest_dividends_spouse: Optional[float] = None
    other_income_spouse: Optional[float] = None
    
    # Calculated fields
    total_monthly_income: Optional[float] = None
    annualized_income: Optional[float] = None
    applicable_median_income: Optional[float] = None


# Form B122: Chapter 13 Calculation of Your Disposable Income
class FormB122(BaseModel):
    """Form B122 - Chapter 13 Calculation of Your Disposable Income."""
    
    # Current monthly income (from B121)
    current_monthly_income: Optional[float] = None
    
    # Deductions
    # National standards
    food_clothing_household: Optional[float] = None
    health_care: Optional[float] = None
    
    # Local standards
    housing_utilities: Optional[float] = None
    transportation_ownership: Optional[float] = None
    transportation_operating: Optional[float] = None
    
    # Other deductions
    taxes: Optional[float] = None
    involuntary_deductions: Optional[float] = None
    life_insurance: Optional[float] = None
    court_ordered_payments: Optional[float] = None
    child_care: Optional[float] = None
    health_care_actual: Optional[float] = None
    telecom: Optional[float] = None
    
    # Secured debt payments
    average_monthly_secured_debt: Optional[float] = None
    
    # Priority debt payments
    average_monthly_priority_debt: Optional[float] = None
    
    # Calculated disposable income
    monthly_disposable_income: Optional[float] = None
    total_disposable_income_60_months: Optional[float] = None


# Form B109: Summary of Schedules
class FormB109Summary(BaseModel):
    """Form B109 - Summary of Schedules."""
    
    total_assets: float = 0.0
    total_liabilities: float = 0.0
    
    # Asset breakdown
    real_property_value: float = 0.0
    personal_property_value: float = 0.0
    
    # Liability breakdown
    secured_debt_total: float = 0.0
    priority_unsecured_total: float = 0.0
    nonpriority_unsecured_total: float = 0.0


# Complete Bankruptcy Case
class CompleteBankruptcyCase(BaseModel):
    """Complete Chapter 13 bankruptcy case data."""
    
    # Case metadata
    case_id: Optional[str] = None
    filing_type: FilingType = FilingType.CHAPTER_13
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    # Forms
    form_b101: FormB101 = Field(default_factory=FormB101)
    form_b106: FormB106 = Field(default_factory=FormB106)
    form_b107: FormB107 = Field(default_factory=FormB107)
    form_b121: FormB121 = Field(default_factory=FormB121)
    form_b122: FormB122 = Field(default_factory=FormB122)
    form_b109: FormB109Summary = Field(default_factory=FormB109Summary)
    
    def get_completion_status(self) -> Dict[str, Any]:
        """
        Calculate completion status for all forms.
        
        Returns:
            Dictionary with per-form completion percentages
        """
        def count_filled_fields(obj: BaseModel) -> tuple[int, int]:
            """Count filled vs total fields."""
            total = 0
            filled = 0
            
            for field_name, field_value in obj:
                total += 1
                
                # Check if field has meaningful value
                if field_value is not None:
                    if isinstance(field_value, (str, list, dict)):
                        if field_value:  # Non-empty
                            filled += 1
                    else:
                        filled += 1
            
            return filled, total
        
        # Calculate per-form completion
        b101_filled, b101_total = count_filled_fields(self.form_b101)
        b106_filled, b106_total = count_filled_fields(self.form_b106)
        b107_filled, b107_total = count_filled_fields(self.form_b107)
        b121_filled, b121_total = count_filled_fields(self.form_b121)
        b122_filled, b122_total = count_filled_fields(self.form_b122)
        
        # Overall completion
        total_filled = b101_filled + b106_filled + b107_filled + b121_filled + b122_filled
        total_fields = b101_total + b106_total + b107_total + b121_total + b122_total
        
        overall_pct = (total_filled / total_fields * 100) if total_fields > 0 else 0
        
        return {
            "overall_percentage": round(overall_pct, 1),
            "forms": {
                "B101": {
                    "name": "Voluntary Petition",
                    "filled": b101_filled,
                    "total": b101_total,
                    "percentage": round(b101_filled / b101_total * 100, 1) if b101_total > 0 else 0
                },
                "B106": {
                    "name": "Schedules",
                    "filled": b106_filled,
                    "total": b106_total,
                    "percentage": round(b106_filled / b106_total * 100, 1) if b106_total > 0 else 0
                },
                "B107": {
                    "name": "Financial Affairs",
                    "filled": b107_filled,
                    "total": b107_total,
                    "percentage": round(b107_filled / b107_total * 100, 1) if b107_total > 0 else 0
                },
                "B121": {
                    "name": "Monthly Income",
                    "filled": b121_filled,
                    "total": b121_total,
                    "percentage": round(b121_filled / b121_total * 100, 1) if b121_total > 0 else 0
                },
                "B122": {
                    "name": "Disposable Income",
                    "filled": b122_filled,
                    "total": b122_total,
                    "percentage": round(b122_filled / b122_total * 100, 1) if b122_total > 0 else 0
                }
            }
        }
    
    def is_ready_for_filing(self) -> bool:
        """
        Check if case has minimum required data for Chapter 13 filing.
        
        Returns:
            True if ready for filing
        """
        # Check critical fields
        b101 = self.form_b101
        b121 = self.form_b121
        
        # Must have debtor name and address
        if not (b101.debtor_first_name and b101.debtor_last_name):
            return False
        if not (b101.street_address and b101.city and b101.state and b101.zip_code):
            return False
        
        # Must have income information
        if b121.total_monthly_income is None:
            return False
        
        # Must have at least some debts listed
        if len(self.form_b106.secured_debts) == 0 and len(self.form_b106.nonpriority_unsecured_debts) == 0:
            return False
        
        # Overall completion should be at least 70%
        status = self.get_completion_status()
        if status["overall_percentage"] < 70:
            return False
        
        return True
