from backend.app.services.statement_processing.provider_detector import (
    detect_statement_provider
)


def test_detect_phonepe_statement():

    text = """
    Transaction Statement for XXXXXXXX
    support.phonepe.com/statement
    """

    result = detect_statement_provider(text)

    assert result.provider == "PHONEPE"
    assert result.is_confident is True


def test_detect_phonepe_case_insensitive():

    text = "SUPPORT.PHONEPE.COM/STATEMENT"

    result = detect_statement_provider(text)

    assert result.provider == "PHONEPE"


def test_merchant_name_is_not_provider_evidence():

    text = """
    Paid to PhonePe Merchant
    DEBIT ₹500
    """

    result = detect_statement_provider(text)

    assert result.provider == "UNKNOWN"
    assert result.is_confident is False


def test_unknown_provider():

    text = """
    Transaction Statement
    Paid to Amazon
    DEBIT ₹500
    """

    result = detect_statement_provider(text)

    assert result.provider == "UNKNOWN"


def test_empty_text():

    result = detect_statement_provider("")

    assert result.provider == "UNKNOWN"
    assert result.is_confident is False