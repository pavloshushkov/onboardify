from unittest.mock import MagicMock

from apps.onboarding.serializers import OnboardQuestionAnswerSerializer


def test_get_file_name_returns_none_when_document_has_no_file():
    q = MagicMock()
    q.id = 42
    ans = MagicMock()
    ans.document_id = 1
    doc = MagicMock()
    doc.file = None
    ans.document = doc
    ser = OnboardQuestionAnswerSerializer(context={"answers": {42: ans}})
    assert ser.get_file_name(q) is None
