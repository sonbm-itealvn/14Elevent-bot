from typing import List, Tuple
from app.agent.product_info_agent import product_info_agent
from app.agent.product_policy_agent import product_policy_agent

# Optional: You can add LLM-based parsing for more intelligent query splitting

def split_intents(user_query: str) -> List[Tuple[str, str]]:
    """
    Tách câu hỏi thành các intent nhỏ theo loại tác vụ.
    Trả về danh sách (intent_key, sub_query)
    """
    user_query_lower = user_query.lower()
    sub_queries = []

    # Intent về thông tin sản phẩm
    if any(kw in user_query_lower for kw in [
        "sản phẩm", "sản phẩm nào", "tìm sản phẩm", "có sản phẩm",
        "giá", "bao nhiêu", "tính năng", "đặc điểm", "mô tả",
        "còn hàng", "tồn kho", "so sánh", "sản phẩm này"
    ]):
        sub_queries.append(("product_info", user_query))

    # Intent về chính sách hoàn trả, đổi trả
    if any(kw in user_query_lower for kw in [
        "hoàn trả", "trả hàng", "hoàn tiền", "đổi trả", "đổi hàng",
        "bảo hành", "chính sách", "điều kiện hoàn trả", "quy trình đổi trả",
        "thời gian hoàn trả", "bao lâu hoàn tiền"
    ]):
        sub_queries.append(("product_policy", user_query))

    return sub_queries


def call_agents_for_query(user_query: str) -> str:
    """
    Gọi tuần tự các agent theo từng phần câu hỏi và hợp nhất kết quả.
    """
    intent_to_agent = {
        "product_info": product_info_agent,
        "product_policy": product_policy_agent,
    }

    sub_queries = split_intents(user_query)
    responses = []

    for intent, sub_query in sub_queries:
        agent = intent_to_agent.get(intent)
        if agent:
            try:
                result = agent.run(sub_query)
                if result:
                    responses.append(result)
            except Exception as e:
                responses.append(f"[Lỗi khi gọi {intent}]: {str(e)}")

    if not responses:
        return "Xin lỗi, tôi không thể xác định được yêu cầu của bạn. Bạn vui lòng nói rõ hơn nhé."

    return "\n\n".join(responses)
