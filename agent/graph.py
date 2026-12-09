from typing import Annotated, Literal, TypedDict
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]


def _count_turn_tool_calls(messages: list) -> int:
    count = 0
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break
        if isinstance(message, AIMessage) and message.tool_calls:
            count += len(message.tool_calls)
    return count


def build_graph(llm, tools: list, max_tool_turns: int):
    tool_executor = ToolNode(tools)

    def call_model(state: ChatState):
        response = llm.invoke(state["messages"], config=RunnableConfig())
        return {"messages": [response]}

    def handle_step_limit(state: ChatState):
        history = list(state["messages"])
        last_message = history[-1]

        pending_tool_responses = []
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            for tool_call in last_message.tool_calls:
                pending_tool_responses.append(
                    ToolMessage(
                        content="Consulta interrompida porque o limite de buscas deste turno foi atingido.",
                        tool_call_id=tool_call["id"],
                    )
                )

        limit_notice = HumanMessage(
            "Você atingiu o limite de consultas neste atendimento. "
            "Não acione novas ferramentas e responda agora ao cliente usando apenas as informações já obtidas."
        )

        final_response = llm.invoke(history + pending_tool_responses + [limit_notice], config=RunnableConfig())
        return {"messages": pending_tool_responses + [final_response]}

    def route_next(state: ChatState) -> Literal["tools", "finalize", "__end__"]:
        last_message = state["messages"][-1]
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            if _count_turn_tool_calls(state["messages"]) >= max_tool_turns:
                return "finalize"
            return "tools"
        return "__end__"

    workflow = StateGraph(ChatState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_executor)
    workflow.add_node("finalize", handle_step_limit)
    workflow.add_edge("tools", "agent")
    workflow.add_edge("finalize", END)
    workflow.add_conditional_edges(
        "agent",
        route_next,
        {"tools": "tools", "finalize": "finalize", "__end__": END},
    )
    workflow.set_entry_point("agent")

    return workflow.compile()
