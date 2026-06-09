import streamlit as st
import json
import random
import pandas as pd
from datetime import datetime
from pathlib import Path


# ==============================
# 1. CẤU HÌNH APP
# ==============================

st.set_page_config(
    page_title="RDF Entry Test",
    layout="wide"
)

QUESTION_FILE = Path("questions.json")
RESULT_FILE = Path("results.csv")


# ==============================
# 2. BẢNG QUY ĐỔI ĐÁP ÁN
# ==============================

LEVEL_MAP = {
    "A": {
        "level": "L0",
        "name": "Simulated Recognition",
        "score": 0
    },
    "B": {
        "level": "L1",
        "name": "Reactive Recognition",
        "score": 1
    },
    "C": {
        "level": "L2",
        "name": "Selective Recognition",
        "score": 2
    },
    "D": {
        "level": "L3",
        "name": "Analytical Recognition",
        "score": 3
    },
    "E": {
        "level": "L4",
        "name": "Reconstructive Recognition",
        "score": 4
    }
}

LEVEL_EXPLAIN = {
    "L0": "Simulated Recognition – có xu hướng trả lời theo hình ảnh, theo điều xã hội mong đợi.",
    "L1": "Reactive Recognition – có xu hướng phản ứng nhanh, cảm xúc, xử lý tức thời.",
    "L2": "Selective Recognition – có xu hướng dựa vào kinh nghiệm, chọn lọc dữ liệu, dễ có thiên kiến.",
    "L3": "Analytical Recognition – có xu hướng kiểm chứng thông tin, đối chiếu dữ liệu trước khi kết luận.",
    "L4": "Reconstructive Recognition – có xu hướng nhìn tác động liên quan, kiểm soát hệ quả và thiết kế phương án an toàn hơn."
}


# ==============================
# 3. CẶP CÂU HỎI KIỂM TRA CHỐNG MẸO
# ==============================

CONSISTENCY_PAIRS = [
    (15, 43),  # ngoại lệ quy trình / bỏ qua thủ tục
    (8, 47),   # doanh số giảm / mất khách hàng lớn
    (17, 28),  # số liệu bất thường / KPI bất thường
    (24, 32),  # yêu cầu tính năng mới / thay đổi quy trình
    (26, 45),  # bảo mật dữ liệu / xung đột lợi ích
    (5, 22),   # đi trễ / lỗi lần đầu
    (9, 20),   # khách hàng hủy hợp đồng / hủy đơn hàng
    (14, 31),  # lợi nhuận cao / hoa hồng riêng
    (23, 36),  # đối thủ giảm giá / công nghệ mới
    (30, 50)   # mở chi nhánh / mở rộng quốc tế
]


# ==============================
# 4. HÀM ĐỌC CÂU HỎI
# ==============================

def load_questions():
    if not QUESTION_FILE.exists():
        st.error("Không tìm thấy file questions.json. Vui lòng kiểm tra file này có nằm cùng thư mục với app.py không.")
        st.stop()

    try:
        with open(QUESTION_FILE, "r", encoding="utf-8") as file:
            questions = json.load(file)
    except json.JSONDecodeError as error:
        st.error("File questions.json đang bị lỗi định dạng JSON.")
        st.code(str(error))
        st.stop()

    if not isinstance(questions, list) or len(questions) == 0:
        st.error("File questions.json chưa có dữ liệu câu hỏi.")
        st.stop()

    return questions


# ==============================
# 5. HÀM TẠO BÀI TEST MỚI
# ==============================

def start_new_test(number_of_questions):
    questions = load_questions()

    selected_questions = random.sample(
        questions,
        min(number_of_questions, len(questions))
    )

    randomized_questions = []

    for question in selected_questions:
        options = []

        for option in question["options"]:
            level = option["level"]

            options.append({
                "text": option["text"],
                "original_key": level,
                "level": level,
                "level_name": LEVEL_EXPLAIN[level],
                "score": option["score"]
            })

        random.shuffle(options)

        randomized_questions.append({
            "id": question["id"],
            "case": question["case"],
            "question": question["question"],
            "options": options
        })

    # Tạo mã lượt test mới, có microsecond để không bị trùng khi bấm nhanh
    new_test_code = datetime.now().strftime("RDF-%Y%m%d-%H%M%S-%f")

    # Xóa dữ liệu cũ trong session_state
    for key in list(st.session_state.keys()):
        if (
            key.startswith("question_")
            or key.startswith("candidate_name_")
            or key.startswith("candidate_phone_")
            or key.startswith("candidate_email_")
            or key.startswith("candidate_role_")
            or key.startswith("explanation_1_")
            or key.startswith("explanation_2_")
            or key.startswith("explanation_3_")
        ):
            del st.session_state[key]

    st.session_state.questions = randomized_questions
    st.session_state.started = True
    st.session_state.submitted = False
    st.session_state.test_code = new_test_code


# ==============================
# 6. HÀM CHẤM ĐIỂM
# ==============================

def calculate_result(answers):
    counts = {
        "L0": 0,
        "L1": 0,
        "L2": 0,
        "L3": 0,
        "L4": 0
    }

    details = []

    for question in st.session_state.questions:
        qid = str(question["id"])
        selected_index = answers.get(qid)

        selected_option = question["options"][selected_index]
        level = selected_option["level"]

        counts[level] += 1

        details.append({
            "id": question["id"],
            "case": question["case"],
            "question": question["question"],
            "selected_answer": selected_option["text"],
            "original_key": selected_option["original_key"],
            "level": level,
            "level_name": selected_option["level_name"],
            "score": selected_option["score"]
        })

    total = sum(counts.values())

    percentages = {}

    for level, count in counts.items():
        if total > 0:
            percentages[level] = round(count / total * 100, 2)
        else:
            percentages[level] = 0

    ranking = sorted(
        counts.keys(),
        key=lambda level: percentages[level],
        reverse=True
    )

    primary = ranking[0]
    secondary = ranking[1]

    average_score = round(
        sum(item["score"] for item in details) / total,
        2
    )

    # ==============================
    # KIỂM TRA CHỐNG MẸO / ĐỘ NHẤT QUÁN
    # ==============================

    score_by_question = {
        item["id"]: item["score"]
        for item in details
    }

    checked_pairs = 0
    consistent_pairs = 0
    inconsistent_pairs = []

    for q1, q2 in CONSISTENCY_PAIRS:
        if q1 in score_by_question and q2 in score_by_question:
            checked_pairs += 1

            difference = abs(score_by_question[q1] - score_by_question[q2])

            if difference <= 1:
                consistent_pairs += 1
            else:
                inconsistent_pairs.append({
                    "pair": f"CASE {q1:02d} - CASE {q2:02d}",
                    "score_case_1": score_by_question[q1],
                    "score_case_2": score_by_question[q2],
                    "difference": difference
                })

    if checked_pairs > 0:
        consistency_score = round(consistent_pairs / checked_pairs * 100, 2)
    else:
        consistency_score = None

    # Cảnh báo nếu L4 quá cao
    l4_pattern_warning = percentages["L4"] >= 45

    # Cảnh báo nếu L0 quá cao
    l0_pattern_warning = percentages["L0"] >= 30

    return (
        counts,
        percentages,
        primary,
        secondary,
        average_score,
        details,
        consistency_score,
        inconsistent_pairs,
        l4_pattern_warning,
        l0_pattern_warning
    )


# ==============================
# 7. HÀM LƯU KẾT QUẢ
# ==============================

def save_result(
    candidate,
    counts,
    percentages,
    primary,
    secondary,
    average_score,
    consistency_score,
    inconsistent_pairs,
    l4_pattern_warning,
    l0_pattern_warning,
    explanations
):
    row = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "test_code": st.session_state.test_code,

        "name": candidate["name"],
        "phone": candidate["phone"],
        "email": candidate["email"],
        "role": candidate["role"],

        "primary": primary,
        "secondary": secondary,
        "recognition_trend": f"{primary} → {secondary}",
        "average_score": average_score,

        "L0_count": counts["L0"],
        "L1_count": counts["L1"],
        "L2_count": counts["L2"],
        "L3_count": counts["L3"],
        "L4_count": counts["L4"],

        "L0_percent": percentages["L0"],
        "L1_percent": percentages["L1"],
        "L2_percent": percentages["L2"],
        "L3_percent": percentages["L3"],
        "L4_percent": percentages["L4"],

        "consistency_score": consistency_score,
        "inconsistent_pairs": str(inconsistent_pairs),
        "l4_pattern_warning": l4_pattern_warning,
        "l0_pattern_warning": l0_pattern_warning,

        "explanation_1": explanations["explanation_1"],
        "explanation_2": explanations["explanation_2"],
        "explanation_3": explanations["explanation_3"]
    }

    new_data = pd.DataFrame([row])

    if RESULT_FILE.exists():
        old_data = pd.read_csv(RESULT_FILE)
        final_data = pd.concat([old_data, new_data], ignore_index=True)
    else:
        final_data = new_data

    final_data.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")


# ==============================
# 8. GIAO DIỆN APP
# ==============================

st.title("RDF Entry Test – Đánh giá xu thế nhận thức đầu vào")

st.write(
    "Bài test này dùng để đánh giá xu hướng nhận thức của ứng viên "
    "thay vì chỉ dựa vào bằng cấp, kinh nghiệm hoặc câu trả lời phỏng vấn."
)

st.caption(
    "Lưu ý: Đây là công cụ hỗ trợ đánh giá xu hướng nhận thức, không phải bài kiểm tra đúng/sai tuyệt đối."
)

with st.sidebar:
    st.header("Thiết lập bài test")

    number_of_questions = 50

    st.info("Bài test bắt buộc làm đủ 50 câu.")

    if st.button("Tạo bài test mới", use_container_width=True):
        start_new_test(number_of_questions)
        st.rerun()

    st.divider()

    show_admin_result = st.checkbox(
        "Hiển thị kết quả chi tiết sau khi nộp",
        value=True,
        help="Khi dùng tuyển dụng thật, có thể tắt mục này để ứng viên không thấy kết quả L0–L4."
    )


if "started" not in st.session_state:
    st.warning("Bấm 'Tạo bài test mới' để bắt đầu.")

    if st.button("Tạo bài test mới", use_container_width=True):
        start_new_test(50)
        st.rerun()

    st.stop()

st.info(f"Mã lượt test: {st.session_state.test_code}")


# ==============================
# 9. FORM LÀM BÀI
# ==============================

with st.form("test_form"):
    st.subheader("Thông tin người làm test")

    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input(
            "Họ tên *",
            key=f"candidate_name_{st.session_state.test_code}"
        )

        phone = st.text_input(
            "Số điện thoại",
            key=f"candidate_phone_{st.session_state.test_code}"
        )

    with col2:
        email = st.text_input(
            "Email",
            key=f"candidate_email_{st.session_state.test_code}"
        )

        role = st.text_input(
            "Vị trí ứng tuyển / vị trí cần đánh giá",
            key=f"candidate_role_{st.session_state.test_code}"
        )

    st.divider()

    st.subheader("Câu hỏi tình huống")

    answers = {}

    for index, question in enumerate(st.session_state.questions, start=1):
        st.markdown(f"### Câu {index}")
        st.write(question["question"])

        option_texts = [
            option["text"]
            for option in question["options"]
        ]

        selected = st.radio(
            "Chọn phương án gần nhất với cách bạn thường xử lý:",
            options=list(range(len(option_texts))),
            format_func=lambda i, option_texts=option_texts: option_texts[i],
            key=f"question_{st.session_state.test_code}_{question['id']}",
            index=None
        )

        answers[str(question["id"])] = selected

    st.divider()

    st.subheader("Câu hỏi giải thích ngắn")

    explanation_1 = st.text_area(
        "1. Trong bài test vừa rồi, tình huống nào bạn thấy khó quyết định nhất? Vì sao?",
        key=f"explanation_1_{st.session_state.test_code}"
    )

    explanation_2 = st.text_area(
        "2. Khi dữ liệu và áp lực từ cấp trên/khách hàng mâu thuẫn, bạn thường xử lý theo thứ tự nào?",
        key=f"explanation_2_{st.session_state.test_code}"
    )

    explanation_3 = st.text_area(
        "3. Nếu chỉ có 30 phút để xử lý một vấn đề khẩn cấp, bạn sẽ làm gì trước?",
        key=f"explanation_3_{st.session_state.test_code}"
    )

    submitted = st.form_submit_button(
        "Nộp bài",
        use_container_width=True
    )


# ==============================
# 10. XỬ LÝ KHI NỘP BÀI
# ==============================

if submitted:
    if not name.strip():
        st.error("Vui lòng nhập họ tên.")
        st.stop()

    unanswered = [
        qid for qid, answer in answers.items()
        if answer is None
    ]

    if unanswered:
        st.error(f"Còn {len(unanswered)} câu chưa trả lời. Vui lòng hoàn tất trước khi nộp bài.")
        st.stop()

    if not explanation_1.strip() or not explanation_2.strip() or not explanation_3.strip():
        st.error("Vui lòng trả lời đủ 3 câu hỏi giải thích ngắn trước khi nộp bài.")
        st.stop()

    candidate = {
        "name": name.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "role": role.strip()
    }

    explanations = {
        "explanation_1": explanation_1.strip(),
        "explanation_2": explanation_2.strip(),
        "explanation_3": explanation_3.strip()
    }

    (
        counts,
        percentages,
        primary,
        secondary,
        average_score,
        details,
        consistency_score,
        inconsistent_pairs,
        l4_pattern_warning,
        l0_pattern_warning
    ) = calculate_result(answers)

    save_result(
        candidate,
        counts,
        percentages,
        primary,
        secondary,
        average_score,
        consistency_score,
        inconsistent_pairs,
        l4_pattern_warning,
        l0_pattern_warning,
        explanations
    )

    st.success("Đã hoàn thành bài test. Cảm ơn bạn.")

    if show_admin_result:
        st.subheader("Kết quả Recognition Distribution")

        result_table = pd.DataFrame([
            {
                "Cấp độ": level,
                "Diễn giải": LEVEL_EXPLAIN[level],
                "Số lần chọn": counts[level],
                "Tỷ lệ %": percentages[level]
            }
            for level in ["L0", "L1", "L2", "L3", "L4"]
        ])

        st.dataframe(result_table, use_container_width=True, hide_index=True)

        st.bar_chart(
            result_table.set_index("Cấp độ")["Tỷ lệ %"]
        )

        st.subheader("Kết luận")

        col1, col2, col3 = st.columns(3)

        col1.metric("Xu hướng chính", primary)
        col2.metric("Xu hướng phụ", secondary)
        col3.metric("Điểm trung bình", average_score)

        st.write(f"**Recognition Trend:** {primary} → {secondary}")
        st.write(f"**Diễn giải xu hướng chính:** {LEVEL_EXPLAIN[primary]}")
        st.write(f"**Diễn giải xu hướng phụ:** {LEVEL_EXPLAIN[secondary]}")

        st.subheader("Kiểm tra chống mẹo / độ nhất quán")

        if consistency_score is not None:
            st.write(f"**Điểm nhất quán:** {consistency_score}%")
        else:
            st.write(
                "Không đủ cặp câu hỏi tương tự để kiểm tra độ nhất quán. "
                "Nên dùng 50 câu nếu muốn kiểm tra chống mẹo tốt hơn."
            )

        if inconsistent_pairs:
            st.warning(
                "Có dấu hiệu trả lời thiếu nhất quán ở một số nhóm câu hỏi tương tự. "
                "Nên phỏng vấn sâu trước khi kết luận."
            )

            st.dataframe(
                pd.DataFrame(inconsistent_pairs),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.success("Không phát hiện mâu thuẫn lớn trong các cặp câu hỏi kiểm tra.")

        if l4_pattern_warning:
            st.warning(
                "Tỷ lệ L4 cao. Cần xem thêm phần giải thích ngắn để tránh trường hợp chọn theo đáp án nghe có vẻ cao cấp."
            )

        if l0_pattern_warning:
            st.warning(
                "Tỷ lệ L0 cao. Ứng viên có thể đang trả lời theo hình ảnh/xã hội mong đợi. Nên phỏng vấn sâu."
            )

        st.subheader("Gợi ý phỏng vấn sâu")

        if primary == "L0":
            st.warning(
                "Nên hỏi thêm vì sao ứng viên chọn các phương án đó. "
                "Không nên kết luận ngay vì có khả năng trả lời theo hình ảnh mong đợi."
            )

        elif primary == "L1":
            st.info(
                "Ứng viên có xu hướng xử lý nhanh. "
                "Nên hỏi thêm cách họ kiểm soát rủi ro khi phải ra quyết định gấp."
            )

        elif primary == "L2":
            st.info(
                "Ứng viên có xu hướng dựa vào kinh nghiệm. "
                "Nên hỏi thêm cách họ kiểm tra lại giả định cá nhân trước khi quyết định."
            )

        elif primary == "L3":
            st.success(
                "Ứng viên có xu hướng kiểm chứng thông tin. "
                "Phù hợp các vị trí cần phân tích, vận hành, QA/QC, tư vấn giải pháp."
            )

        elif primary == "L4":
            st.success(
                "Ứng viên có xu hướng nhìn tác động liên quan và kiểm soát hệ quả. "
                "Phù hợp các vị trí quản lý, thiết kế quy trình, cải tiến hệ thống hoặc điều phối dự án."
            )

        with st.expander("Xem chi tiết từng câu trả lời"):
            detail_table = pd.DataFrame(details)
            st.dataframe(detail_table, use_container_width=True, hide_index=True)

        with st.expander("Xem phần giải thích ngắn"):
            st.write("**1. Tình huống khó quyết định nhất:**")
            st.write(explanations["explanation_1"])

            st.write("**2. Cách xử lý khi dữ liệu và áp lực mâu thuẫn:**")
            st.write(explanations["explanation_2"])

            st.write("**3. Cách xử lý trong 30 phút đầu:**")
            st.write(explanations["explanation_3"])