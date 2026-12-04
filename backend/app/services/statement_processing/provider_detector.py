from dataclasses import dataclass
from typing import Literal


Provider = Literal[
    "PHONEPE",
    "SBI",
    "HDFC",
    "CANARA",
    "ICICI",
    "UNKNOWN",
]


@dataclass
class ProviderDetectionResult:
    provider: Provider
    is_confident: bool
    matched_markers: list[str]


def detect_statement_provider(text: str) -> ProviderDetectionResult:
    """
    Identify the provider using document-level markers.

    Merchant names and transaction descriptions are not
    sufficient evidence to identify a statement provider.
    """

    if not text or not text.strip():
        return ProviderDetectionResult(
            provider="UNKNOWN",
            is_confident=False,
            matched_markers=[]
        )

    normalized_text = text.casefold()

    phonepe_markers = [
        "support.phonepe.com/statement",
        "phonepe.com/terms-conditions",
    ]

    matched_markers = [
        marker
        for marker in phonepe_markers
        if marker in normalized_text
    ]

    # Require at least one provider-specific document marker.
    if matched_markers:
        return ProviderDetectionResult(
            provider="PHONEPE",
            is_confident=True,
            matched_markers=matched_markers
        )

    return ProviderDetectionResult(
        provider="UNKNOWN",
        is_confident=False,
        matched_markers=[]
    )