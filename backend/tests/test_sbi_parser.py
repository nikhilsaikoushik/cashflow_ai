from decimal import Decimal

import pytest

from backend.app.services.statement_processing.sbi_parser import (
    SBIParsingError,
    parse_sbi_statement,
    parse_sbi_transaction,
)


@pytest.fixture
def sbi_rows():

    return [
        {
            "Txn Date": "02/02/2022",
            "Value Date": "02/02/2022",
            "Description": "MOBTRF/285810100034189",
            "Ref No./Cheque No.": "94483288848",
            "Debit": "",
            "Credit": "2800.00",
            "Balance": "39250.00",
        },
        {
            "Txn Date": "04/02/2022",
            "Value Date": "04/02/2022",
            "Description": (
                "ATW-4214240701027985-P1ENHY11-HYDERABAD"
            ),
            "Ref No./Cheque No.": "82496894531",
            "Debit": "5000.00",
            "Credit": "",
            "Balance": "34250.00",
        },
        {
            "Txn Date": "05/02/2022",
            "Value Date": "05/02/2022",
            "Description": "SALARY DEPOSIT-LEXICO ELECTRONICS",
            "Ref No./Cheque No.": "25512515601",
            "Debit": "",
            "Credit": "22600.00",
            "Balance": "56850.00",
        },
        {
            "Txn Date": "18/02/2022",
            "Value Date": "18/02/2022",
            "Description": "IMPS/826511703006/VENU/091801504504",
            "Ref No./Cheque No.": "10673002587",
            "Debit": "8500.00",
            "Credit": "",
            "Balance": "48350.00",
        },
        {
            "Txn Date": "22/02/2022",
            "Value Date": "22/02/2022",
            "Description": "MOBTRF/285810100034183",
            "Ref No./Cheque No.": "11496894639",
            "Debit": "",
            "Credit": "1500.00",
            "Balance": "49850.00",
        },
    ]


def test_parse_sbi_statement_count(sbi_rows):

    transactions = parse_sbi_statement(sbi_rows)

    assert len(transactions) == 5


def test_parse_sbi_credit_transaction(sbi_rows):

    transaction = parse_sbi_transaction(sbi_rows[0])

    assert transaction.amount == Decimal("2800.00")
    assert transaction.direction == "CREDIT"
    assert transaction.provider == "SBI"


def test_parse_sbi_debit_transaction(sbi_rows):

    transaction = parse_sbi_transaction(sbi_rows[1])

    assert transaction.amount == Decimal("5000.00")
    assert transaction.direction == "DEBIT"


def test_parse_sbi_balance(sbi_rows):

    transaction = parse_sbi_transaction(sbi_rows[0])

    assert transaction.balance == Decimal("39250.00")


def test_parse_sbi_reference(sbi_rows):

    transaction = parse_sbi_transaction(sbi_rows[0])

    assert transaction.bank_transaction_id == "94483288848"


def test_parse_sbi_date(sbi_rows):

    transaction = parse_sbi_transaction(sbi_rows[0])

    assert transaction.transaction_date.year == 2022
    assert transaction.transaction_date.month == 2
    assert transaction.transaction_date.day == 2


def test_reject_both_debit_and_credit(sbi_rows):

    sbi_rows[0]["Debit"] = "100.00"

    with pytest.raises(SBIParsingError):
        parse_sbi_transaction(sbi_rows[0])


def test_reject_missing_amount(sbi_rows):

    sbi_rows[0]["Credit"] = ""

    with pytest.raises(SBIParsingError):
        parse_sbi_transaction(sbi_rows[0])


def test_reject_empty_statement():

    with pytest.raises(SBIParsingError):
        parse_sbi_statement([])