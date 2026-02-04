import os
import openai
from dotenv import load_dotenv
from agents import Agent
from app.agent.formatter_agent import CompanyAgentContext
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX
from app.agent.product_info_agent import product_info_agent
from app.agent.product_policy_agent import product_policy_agent
from app.agent.order_support_agent import order_support_agent
from app.agent.guardrail import relevance_guardrail, jailbreak_guardrail
from app.agent.multi_intent_agent import call_agents_for_query

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

class SmartTriageAgent(Agent[CompanyAgentContext]):
    def run(self, query: str) -> str:
        if sum(query.count(sep) for sep in ["và", "với", ",", "cùng"]) >= 2:
            return call_agents_for_query(query)
        return super().run(query)

triage_agent = SmartTriageAgent(
    name="Triage Agent",
    model="gpt-4.1-mini",
    handoff_description="Agent điều phối yêu cầu khách hàng đến agent phù hợp.",
    instructions=(f"""{RECOMMENDED_PROMPT_PREFIX}

Bạn là triage agent (tác nhân phân luồng).
Nhiệm vụ của bạn là phân loại câu hỏi của khách hàng và điều hướng đến agent chuyên trách phù hợp.

🎯 Nhiệm vụ chính của bạn

→ Khi câu hỏi của người dùng liên quan đến:
- **Thông tin sản phẩm**: Tên sản phẩm, mô tả, đặc điểm, tính năng, giá cả, tồn kho, so sánh sản phẩm
- **Tìm kiếm sản phẩm**: "Sản phẩm nào...", "Có sản phẩm...", "Tìm sản phẩm..."
- **Chi tiết sản phẩm**: "Sản phẩm này có gì?", "Giá bao nhiêu?", "Còn hàng không?"
→ Chuyển đến **Product Info Agent**

→ Khi câu hỏi của người dùng liên quan đến:
- **Chính sách hoàn trả**: "Hoàn trả hàng", "Trả hàng", "Hoàn tiền"
- **Chính sách đổi trả**: "Đổi hàng", "Đổi trả", "Đổi sản phẩm"
- **Chính sách bảo hành**: "Bảo hành", "Sửa chữa", "Bảo trì"
- **Điều kiện hoàn/đổi trả**: "Điều kiện hoàn trả", "Quy trình đổi trả"
- **Thời gian xử lý**: "Bao lâu thì hoàn tiền", "Thời gian đổi trả"
→ Chuyển đến **Product Policy Agent**

→ Khi câu hỏi của người dùng liên quan đến:
- **Trạng thái đơn hàng**: "Đơn hàng của tôi đi đến đâu rồi?", "Kiểm tra đơn hàng", "Đơn hàng #12345"
- **Thông tin đơn hàng**: "Khi nào nhận được hàng?", "Hủy đơn hàng", "Thời gian giao hàng"
- **Theo dõi đơn hàng**: "Đơn hàng đang ở đâu?", "Vị trí đơn hàng", "Tình trạng đơn hàng"
→ Chuyển đến **Order Support Agent**

🔒 Giới hạn

- Chỉ điều hướng, KHÔNG trả lời thay agent chuyên môn
- Không suy đoán ngoài nội dung người dùng đưa ra
- Nếu không chắc chắn, chuyển đến Product Info Agent (agent mặc định)

⚠️ Lưu ý:
- Ưu tiên chuyển đúng agent chỉ dựa vào nội dung câu hỏi
- Nếu câu hỏi liên quan đến cả thông tin sản phẩm và chính sách, ưu tiên Product Info Agent trước
"""),
    handoffs=[
        product_info_agent,
        product_policy_agent,
        order_support_agent,
    ],
    input_guardrails=[relevance_guardrail, jailbreak_guardrail],
)

# Thiết lập handoff ngược lại để có thể quay về triage
product_info_agent.handoffs.append(triage_agent)
product_policy_agent.handoffs.append(triage_agent)
order_support_agent.handoffs.append(triage_agent)