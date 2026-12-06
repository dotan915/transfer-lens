"""A small CPU text classifier with explicit retrieval evidence."""

from functools import lru_cache
from time import perf_counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from .rag_retriever import PatternLibrary, STRONG_SIMILARITY
from .schemas import LocalSLMResult, ScamPattern


# Training patterns are kept separate from the evaluation set.
CLEAN_TRAINING_MESSAGES = (
    "Tiền ăn tối chia theo hóa đơn đã kiểm tra",
    "Đóng học phí kỳ mới theo thông báo chính thức của trường",
    "Hoàn lại tiền đã mượn tháng trước", "Tiền nhà theo hợp đồng đã ký",
    "Quà sinh nhật gửi cho bạn", "Chuyển phần tiền điện trong tháng này",
    "Tiền mua sách đã nhận", "Tiền vé xem phim cuối tuần",
    "Hoàn cọc thuê bàn đã đặt", "Thanh toán cửa hàng sau khi nhận hóa đơn",
    "Tiền trà sữa cho buổi gặp mặt", "Tự chuyển vào tài khoản tiết kiệm",
)
SCAM_TRAINING_MESSAGES = (
    "Người lạ tự nhận là công an, đòi chuyển tiền xác minh hồ sơ",
    "Đơn hàng chưa đặt nhưng shipper đòi đóng phí kích hoạt",
    "Làm nhiệm vụ phải nạp tiền để mở khóa hoa hồng",
    "Một số mới nói người thân cấp cứu và đòi chuyển tiền gấp",
    "Nhân viên giả danh hỗ trợ đòi mã OTP để mở lại tài khoản",
    "Được báo trúng thưởng nhưng phải chuyển phí trước",
)


@lru_cache(maxsize=8)
def _model(phrases: tuple[str, ...]):
    positives = (*SCAM_TRAINING_MESSAGES, *phrases)
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        LogisticRegression(class_weight="balanced", random_state=0),
    )
    return model.fit(
        [*CLEAN_TRAINING_MESSAGES, *positives],
        [0] * len(CLEAN_TRAINING_MESSAGES) + [1] * len(positives),
    )


class LocalSLMClassifier:
    def __init__(self, library: PatternLibrary):
        self.library = library

    def _active_model(self, patterns: tuple[ScamPattern, ...]):
        return _model(tuple(
            phrase for pattern in patterns if pattern.status == "ACTIVE"
            for phrase in pattern.key_phrases
        ))

    def warm(self):
        self._active_model(self.library.patterns())
        self.library.warm()

    def predict(self, masked_text: str) -> LocalSLMResult:
        started = perf_counter()
        patterns = self.library.patterns()
        probability = float(self._active_model(patterns).predict_proba([masked_text])[0, 1])
        matches = self.library.retrieve(masked_text, patterns=patterns)
        strongest = matches[0] if matches else None
        if strongest and strongest.similarity >= STRONG_SIMILARITY:
            level = strongest.pattern.risk_level
        elif strongest and probability >= 0.55:
            level = "MEDIUM"
        elif probability <= 0.43:
            level = "LOW"
        else:
            level = "UNCERTAIN"
        return LocalSLMResult(
            local_scam_prob=probability, local_risk_level=level,
            matched_pattern_ids=[match.pattern.pattern_id for match in matches],
            scam_category=(
                strongest.pattern.scam_category if strongest and level in {"MEDIUM", "HIGH"}
                else "CLEAN_TRANSACTION" if level == "LOW" else "INSUFFICIENT_INFO"
            ),
            latency_ms=(perf_counter() - started) * 1000,
        )
