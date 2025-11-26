"""
SOTA Questions Module
Question bank for Chapter 13 bankruptcy interview.
"""
from enum import Enum
from typing import Dict, List


class QuestionCategory(str, Enum):
    """Question categories for structured interview."""
    PERSONAL_INFO = "personal_info"
    EMPLOYMENT = "employment"
    INCOME = "income"
    EXPENSES = "expenses"
    PROPERTY = "property"
    DEBTS = "debts"
    FINANCIAL_HISTORY = "financial_history"
    LEGAL_HISTORY = "legal_history"


# Question bank mapping field keys to natural language questions
QUESTION_BANK: Dict[str, List[str]] = {
    # Personal Information
    "debtor_first_name": ["What is your first name?"],
    "debtor_middle_name": ["What is your middle name?"],
    "debtor_last_name": ["What is your last name?"],
    "street_address": ["What is your current street address?"],
    "city": ["What city do you live in?"],
    "state": ["What state?"],
    "zip_code": ["What is your ZIP code?"],
    "county": ["What county?"],
    "ssn_last_4": ["What are the last 4 digits of your Social Security Number?"],
    
    # Marital and Household
    "marital_status": ["What is your marital status?"],
    "household_size": ["How many people are in your household?"],
    "joint_filing": ["Are you filing jointly with your spouse?"],
    "spouse_first_name": ["What is your spouse's first name?"],
    "spouse_last_name": ["What is your spouse's last name?"],
    
    # Employment
    "employment_status": ["What is your current employment status?"],
    "current_employer": ["Who is your current employer?"],
    "occupation": ["What is your occupation?"],
    
    # Income - Debtor
    "gross_wages_debtor": ["What is your gross monthly wage or salary?"],
    "business_income_debtor": ["Do you have any business income? If so, how much per month?"],
    "rental_income_debtor": ["Do you receive rental income? If so, how much per month?"],
    "interest_dividends_debtor": ["Do you receive interest or dividends? If so, how much per month?"],
    "other_income_debtor": ["Do you have any other income? If so, how much per month?"],
    
    # Income - Spouse (if applicable)
    "gross_wages_spouse": ["What is your spouse's gross monthly wage or salary?"],
    "business_income_spouse": ["Does your spouse have business income? If so, how much per month?"],
    
    # Expenses - National Standards
    "food_clothing_household": ["What do you spend monthly on food, clothing, and household supplies?"],
    "health_care": ["What do you spend monthly on health care?"],
    
    # Expenses - Local Standards
    "housing_utilities": ["What do you spend monthly on housing and utilities?"],
    "transportation_ownership": ["What do you spend monthly on vehicle ownership or lease payments?"],
    "transportation_operating": ["What do you spend monthly on vehicle operating costs?"],
    
    # Expenses - Other
    "taxes": ["What do you pay monthly in taxes?"],
    "child_care": ["What do you spend monthly on child care?"],
    "telecom": ["What do you spend monthly on phone and internet?"],
    
    # Property - Real Estate
    "real_property_description": ["Do you own any real estate? Describe the property."],
    "real_property_value": ["What is the current market value of your real estate?"],
    "real_property_mortgage": ["What is the outstanding mortgage balance?"],
    
    # Property - Vehicles
    "vehicle_description": ["Do you own any vehicles? Describe them."],
    "vehicle_value": ["What is the current value of your vehicle?"],
    "vehicle_loan": ["What is the outstanding loan balance on your vehicle?"],
    
    # Property - Bank Accounts
    "bank_accounts": ["What bank accounts do you have? List the bank names and approximate balances."],
    
    # Property - Retirement
    "retirement_accounts": ["Do you have any retirement accounts? What type and approximate value?"],
    
    # Debts - Secured
    "secured_creditor_name": ["Who is the secured creditor?"],
    "secured_debt_amount": ["What is the total amount owed?"],
    "secured_monthly_payment": ["What is the monthly payment?"],
    
    # Debts - Unsecured
    "unsecured_creditor_name": ["Who is the creditor?"],
    "unsecured_debt_amount": ["What is the total amount owed?"],
    
    # Financial History
    "income_last_year": ["What was your total income last year?"],
    "income_year_before_last": ["What was your total income the year before last?"],
    
    # Legal History
    "lawsuits_pending": ["Do you have any lawsuits pending against you?"],
    "foreclosures_repossessions": ["Have you had any foreclosures or repossessions in the past year?"],
}


# Category to field mapping
CATEGORY_FIELDS: Dict[QuestionCategory, List[str]] = {
    QuestionCategory.PERSONAL_INFO: [
        "debtor_first_name",
        "debtor_middle_name",
        "debtor_last_name",
        "street_address",
        "city",
        "state",
        "zip_code",
        "county",
        "ssn_last_4",
        "marital_status",
        "household_size",
        "joint_filing",
        "spouse_first_name",
        "spouse_last_name",
    ],
    QuestionCategory.EMPLOYMENT: [
        "employment_status",
        "current_employer",
        "occupation",
    ],
    QuestionCategory.INCOME: [
        "gross_wages_debtor",
        "business_income_debtor",
        "rental_income_debtor",
        "interest_dividends_debtor",
        "other_income_debtor",
        "gross_wages_spouse",
        "business_income_spouse",
    ],
    QuestionCategory.EXPENSES: [
        "food_clothing_household",
        "health_care",
        "housing_utilities",
        "transportation_ownership",
        "transportation_operating",
        "taxes",
        "child_care",
        "telecom",
    ],
    QuestionCategory.PROPERTY: [
        "real_property_description",
        "real_property_value",
        "real_property_mortgage",
        "vehicle_description",
        "vehicle_value",
        "vehicle_loan",
        "bank_accounts",
        "retirement_accounts",
    ],
    QuestionCategory.DEBTS: [
        "secured_creditor_name",
        "secured_debt_amount",
        "secured_monthly_payment",
        "unsecured_creditor_name",
        "unsecured_debt_amount",
    ],
    QuestionCategory.FINANCIAL_HISTORY: [
        "income_last_year",
        "income_year_before_last",
    ],
    QuestionCategory.LEGAL_HISTORY: [
        "lawsuits_pending",
        "foreclosures_repossessions",
    ],
}


def get_question_for_field(field_key: str) -> str:
    """
    Get natural language question for a field.
    
    Args:
        field_key: Field identifier
        
    Returns:
        Question text
    """
    questions = QUESTION_BANK.get(field_key, [f"Please provide {field_key.replace('_', ' ')}"])
    return questions[0]


def get_category_for_field(field_key: str) -> QuestionCategory:
    """
    Get category for a field.
    
    Args:
        field_key: Field identifier
        
    Returns:
        Question category
    """
    for category, fields in CATEGORY_FIELDS.items():
        if field_key in fields:
            return category
    
    return QuestionCategory.PERSONAL_INFO  # Default
