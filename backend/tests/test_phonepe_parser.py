import pytest

from decimal import Decimal

from backend.app.services.statement_processing.phonepe_parser import (
    parse_phonepe_statement,
    PhonePeParsingError,
)


def test_parse_actual_phonepe_debit_format():

    text = """
    Oct 30, 2026
    05:18 PM
    DEBIT
    ₹60
    Paid to AGAIN EAT
    Transaction ID T2610301718211390553171
    UTR No. 468486861480
    Paid by
    XXXXXX6969
    """

    result = parse_phonepe_statement(text)

    assert len(result) == 1

    transaction = result[0]

    assert transaction.description == "AGAIN EAT"
    assert transaction.amount == Decimal("60")
    assert transaction.direction == "DEBIT"
    assert transaction.provider == "PHONEPE"
    assert transaction.bank_transaction_id == (
        "T2610301718211390553171"
    )
    assert transaction.utr_number == "468486861480"


def test_parse_actual_phonepe_credit_format():

    text = """
    Oct 28, 2026
    02:46 PM
    CREDIT
    ₹300
    Received from Dady
    Transaction ID T2610281446471681953102
    UTR No. 489012710223
    Credited to
    XXXXXX6969
    """

    result = parse_phonepe_statement(text)

    transaction = result[0]

    assert transaction.description == "Dady"
    assert transaction.amount == Decimal("300")
    assert transaction.direction == "CREDIT"


def test_parse_payment_to_format():

    text = """
    Oct 14, 2026
    09:52 PM
    DEBIT
    ₹130
    Payment to Google Play
    Transaction ID OLEX2610142152120839213658
    UTR No. 327541592876
    Paid by
    XXXXXX6969
    """

    result = parse_phonepe_statement(text)

    assert result[0].description == "Google Play"
    assert result[0].bank_transaction_id.startswith("OLEX")


def test_parse_decimal_amount():

    text = """
    Oct 19, 2026
    07:48 PM
    DEBIT
    ₹1,516.21
    Paid to KFC
    Transaction ID T2610191948289495679244
    UTR No. 068139216722
    Paid by
    XXXXXX6969
    """

    result = parse_phonepe_statement(text)

    assert result[0].amount == Decimal("1516.21")


def test_parse_emoji_description():

    text = """
    Oct 29, 2026
    05:52 PM
    DEBIT
    ₹50
    Paid to Swaroop 💛🫂
    Transaction ID T2610291752214798721894
    UTR No. 175287877261
    Paid by
    XXXXXX6969
    """

    result = parse_phonepe_statement(text)

    assert result[0].description == "Swaroop 💛🫂"


def test_parse_multiple_transactions():

    text = """
    Oct 30, 2026
    05:18 PM
    DEBIT
    ₹60
    Paid to AGAIN EAT
    Transaction ID T2610301718211390553171
    UTR No. 468486861480

    Oct 28, 2026
    02:46 PM
    CREDIT
    ₹300
    Received from Dady
    Transaction ID T2610281446471681953102
    UTR No. 489012710223
    """

    result = parse_phonepe_statement(text)

    assert len(result) == 2
    assert result[0].direction == "DEBIT"
    assert result[1].direction == "CREDIT"


def test_missing_transaction_id():

    text = """
    Oct 30, 2026
    05:18 PM
    DEBIT
    ₹60
    Paid to AGAIN EAT
    UTR No. 468486861480
    """

    with pytest.raises(PhonePeParsingError):
        parse_phonepe_statement(text)


def test_missing_utr():

    text = """
    Oct 30, 2026
    05:18 PM
    DEBIT
    ₹60
    Paid to AGAIN EAT
    Transaction ID T2610301718211390553171
    """

    with pytest.raises(PhonePeParsingError):
        parse_phonepe_statement(text)


def test_empty_statement():

    with pytest.raises(PhonePeParsingError):
        parse_phonepe_statement("")


def test_page_headers_are_ignored():

    text = """
    Date
    Transaction Details
    Type
    Amount

    Oct 30, 2026
    05:18 PM
    DEBIT
    ₹60
    Paid to AGAIN EAT
    Transaction ID T2610301718211390553171
    UTR No. 468486861480
    Paid by
    XXXXXX6969

    Page 1 of 21
    """

    result = parse_phonepe_statement(text)

    assert len(result) == 1