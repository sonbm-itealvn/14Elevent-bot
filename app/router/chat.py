from typing import Any, Dict, List, Optional
from fastapi import APIRouter
from uuid import uuid4
import time
import logging

from agents import (
    Runner,
    ItemHelpers,
    MessageOutputItem,
    HandoffOutputItem,
    ToolCallItem,
    ToolCallOutputItem,
    InputGuardrailTripwireTriggered,
    Handoff,
)
from app.agent.product_info_agent import product_info_agent
from app.agent.product_policy_agent import product_policy_agent
from app.agent.triage_agent import triage_agent
from app.entities.models import AgentEvent, ChatRequest, ChatResponse, GuardrailCheck, MessageResponse
from app.agent.formatter_agent import create_initial_context
from app.services.java_be_client import java_be_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

class ConversationStore:
    def get(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        pass

    def save(self, conversation_id: str, state: Dict[str, Any]):
        pass

class InMemoryConversationStore(ConversationStore):
    _conversations: Dict[str, Dict[str, Any]] = {}

    def get(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        return self._conversations.get(conversation_id)

    def save(self, conversation_id: str, state: Dict[str, Any]):
        self._conversations[conversation_id] = state

conversation_store = InMemoryConversationStore()

# =========================
# Helpers
# =========================

def _get_agent_by_name(name: str):
    agents = {
        triage_agent.name: triage_agent,
        product_info_agent.name: product_info_agent,
        product_policy_agent.name: product_policy_agent,
    }
    return agents.get(name, triage_agent)

def _get_guardrail_name(g) -> str:
    name_attr = getattr(g, "name", None)
    if isinstance(name_attr, str) and name_attr:
        return name_attr
    guard_fn = getattr(g, "guardrail_function", None)
    if guard_fn is not None and hasattr(guard_fn, "__name__"):
        return guard_fn.__name__.replace("_", " ").title()
    fn_name = getattr(g, "__name__", None)
    if isinstance(fn_name, str) and fn_name:
        return fn_name.replace("_", " ").title()
    return str(g)

def _build_agents_list() -> List[Dict[str, Any]]:
    def make_agent_dict(agent):
        return {
            "name": agent.name,
            "description": getattr(agent, "handoff_description", ""),
            "handoffs": [getattr(h, "agent_name", getattr(h, "name", "")) for h in getattr(agent, "handoffs", [])],
            "tools": [getattr(t, "name", getattr(t, "__name__", "")) for t in getattr(agent, "tools", [])],
            "input_guardrails": [_get_guardrail_name(g) for g in getattr(agent, "input_guardrails", [])],
        }
    return [
        make_agent_dict(triage_agent),
        make_agent_dict(product_info_agent),
        make_agent_dict(product_policy_agent),
    ]


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """
    Endpoint chính để chat với AI.

    Nếu nhận được conversation_id từ Java BE:
    - Dùng conversation_id đó làm ID cuộc hội thoại.
    - Gọi Java BE (/api/chat/sessions/{conversationId}/messages) để lấy lịch sử,
      chuyển thành input_items để agent hiểu ngữ cảnh trước khi trả lời.
    Python BE không lưu database, chỉ dùng history từ Java BE để làm ngữ cảnh.
    """
    # Ưu tiên conversation_id do Java BE truyền sang, nếu không có thì tự generate
    conversation_id = req.conversation_id or uuid4().hex

    # Lấy state trong bộ nhớ nếu đã tồn tại
    state = conversation_store.get(conversation_id)

    if state is None:
        # Tạo context mặc định và agent ban đầu
        ctx = create_initial_context()
        current_agent_name = triage_agent.name
        state = {
            "input_items": [],
            "context": ctx,
            "current_agent": current_agent_name,
        }

        # Nếu conversation_id đến từ Java BE, cố gắng lấy lịch sử để hiểu ngữ cảnh
        if req.conversation_id:
            try:
                session_messages = await java_be_client.get_session_messages(conversation_id)
                for msg in session_messages:
                    # Cố gắng map structure generic: role + content/message
                    raw_content = msg.get("content") or msg.get("message") or ""
                    if not raw_content:
                        continue

                    raw_role = (msg.get("role") or msg.get("sender") or "user").lower()
                    role = "assistant" if "assistant" in raw_role or "bot" in raw_role else "user"

                    state["input_items"].append(
                        {
                            "role": role,
                            "content": raw_content,
                        }
                    )
            except Exception as e:
                # Không chặn flow nếu Java BE lỗi, chỉ log để debug
                logger.exception(f"Không thể lấy lịch sử hội thoại từ Java BE cho {conversation_id}: {e}")

        # Nếu là cuộc hội thoại mới và message rỗng thì trả về skeleton
        if req.message.strip() == "":
            conversation_store.save(conversation_id, state)
            return ChatResponse(
                conversation_id=conversation_id,
                current_agent=current_agent_name,
                messages=[],
                events=[],
                context=ctx.model_dump(),
                agents=_build_agents_list(),
                guardrails=[],
                reply="",
                metadata={},
            )

    # Tới đây chắc chắn đã có state trong bộ nhớ

    current_agent = _get_agent_by_name(state["current_agent"])
    state["input_items"].append({"content": req.message, "role": "user"})
    old_context = state["context"].model_dump().copy()
    guardrail_checks: List[GuardrailCheck] = []

    try:
        result = await Runner.run(current_agent, state["input_items"], context=state["context"])
    except InputGuardrailTripwireTriggered as e:
        failed = e.guardrail_result.guardrail
        gr_output = e.guardrail_result.output.output_info
        gr_reasoning = getattr(gr_output, "reasoning", "")
        gr_input = req.message
        gr_timestamp = time.time() * 1000
        for g in current_agent.input_guardrails:
            guardrail_checks.append(GuardrailCheck(
                id=uuid4().hex,
                name=_get_guardrail_name(g),
                input=gr_input,
                reasoning=(gr_reasoning if g == failed else ""),
                passed=(g != failed),
                timestamp=gr_timestamp,
            ))
        refusal = "Xin lỗi, tôi chỉ có thể hỗ trợ các câu hỏi liên quan đến sản phẩm và chính sách hoàn trả, đổi trả hàng."
        state["input_items"].append({"role": "assistant", "content": refusal})

        # Java BE sẽ tự động lưu chat history, không cần lưu ở đây nữa

        return ChatResponse(
            conversation_id=conversation_id,
            current_agent=current_agent.name,
            messages=[MessageResponse(content=refusal, reply=refusal, agent=current_agent.name)],
            events=[],
            context=state["context"].model_dump(),
            agents=_build_agents_list(),
            guardrails=guardrail_checks,
            reply=refusal,
            metadata={}
        )

    messages: List[MessageResponse] = []
    events: List[AgentEvent] = []

    for item in result.new_items:
        if isinstance(item, MessageOutputItem):
            text = ItemHelpers.text_message_output(item)
            # Chỉ thêm message nếu có nội dung và không trùng với message trước
            if text and (not messages or messages[-1].content != text):
                messages.append(MessageResponse(content=text, reply=text, agent=item.agent.name))
            events.append(AgentEvent(id=uuid4().hex, type="message", agent=item.agent.name, content=text))
        elif isinstance(item, HandoffOutputItem):
            events.append(AgentEvent(
                id=uuid4().hex, type="handoff",
                agent=item.source_agent.name,
                content=f"{item.source_agent.name} -> {item.target_agent.name}",
                metadata={"source_agent": item.source_agent.name, "target_agent": item.target_agent.name},
            ))
            current_agent = item.target_agent
        elif isinstance(item, ToolCallItem):
            tool_name = getattr(item.raw_item, "name", None)
            raw_args = getattr(item.raw_item, "arguments", None)
            try:
                import json
                tool_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except Exception:
                tool_args = raw_args
            events.append(AgentEvent(
                id=uuid4().hex, type="tool_call", agent=item.agent.name,
                content=tool_name or "", metadata={"tool_args": tool_args},
            ))
        elif isinstance(item, ToolCallOutputItem):
            events.append(AgentEvent(
                id=uuid4().hex, type="tool_output", agent=item.agent.name,
                content=str(item.output), metadata={"tool_result": item.output},
            ))

    new_context = state["context"].model_dump()  # dùng thống nhất Pydantic v2
    changes = {k: new_context[k] for k in new_context if old_context.get(k) != new_context[k]}
    if changes:
        events.append(AgentEvent(
            id=uuid4().hex, type="context_update", agent=current_agent.name, content="", metadata={"changes": changes},
        ))

    state["input_items"] = result.to_input_list()
    state["current_agent"] = current_agent.name
    conversation_store.save(conversation_id, state)

    final_guardrails: List[GuardrailCheck] = []
    for g in getattr(current_agent, "input_guardrails", []):
        name = _get_guardrail_name(g)
        failed = next((gc for gc in guardrail_checks if gc.name == name), None)
        if failed:
            final_guardrails.append(failed)
        else:
            final_guardrails.append(GuardrailCheck(
                id=uuid4().hex, name=name, input=req.message, reasoning="", passed=True, timestamp=time.time() * 1000,
            ))

    # Lưu đúng 1 lần với question và câu trả lời cuối cùng
    # Chỉ lấy tin nhắn cuối cùng từ agent cuối cùng để tránh lặp
    main_reply = messages[-1].content if messages else ""
    
    # Rút gọn response: chỉ trả về tin nhắn cuối cùng trong messages để tiết kiệm token
    # Loại bỏ các tham chiếu file không cần thiết trong reply
    if messages:
        last_message = messages[-1].content
        # Loại bỏ các tham chiếu file như 【7:0-4†tmpomvfhwh1.json】
        import re
        cleaned_reply = re.sub(r'【[^】]+】', '', last_message).strip()
        cleaned_reply = re.sub(r'\[.*?\.json\]', '', cleaned_reply).strip()
        main_reply = cleaned_reply if cleaned_reply else last_message
        final_messages = [MessageResponse(content=main_reply, reply=main_reply, agent=messages[-1].agent)]
    else:
        final_messages = []
    
    # Java BE sẽ tự động lưu chat history, không cần lưu ở đây nữa

    metadata = {}
    if messages and any("support" in msg.content.lower() or "hỗ trợ" in msg.content.lower() for msg in messages):
        metadata["requires_support_form"] = True

    return ChatResponse(
        conversation_id=conversation_id,
        current_agent=current_agent.name,
        messages=final_messages,  # Chỉ trả về tin nhắn cuối cùng
        events=events,
        context=state["context"].model_dump(),
        agents=_build_agents_list(),
        guardrails=final_guardrails,
        reply=main_reply,
        metadata=metadata
    )

# Removed all history endpoints - only keeping chat functionality with OpenAI

