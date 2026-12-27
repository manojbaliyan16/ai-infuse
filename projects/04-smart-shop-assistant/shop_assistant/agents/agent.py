"""The agent: ask the model, run the tools it asks for, repeat."""

from dotenv import load_dotenv
from langchain.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq

from shop_assistant.agents.tools import check_stock, get_price, items_under

load_dotenv()

# ⑥ The model, and the tools it is allowed to ask for
# TOOLS tells the model what it may ask for. TOOLS_BY_NAME turns the name the
# model sends back (text) into the tool we can run.
TOOLS = [get_price, check_stock, items_under]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}

model = ChatGroq(model="openai/gpt-oss-120b").bind_tools(TOOLS)


# ⑦ Run the tools the model asked for
def run_tools(tool_calls):
    """Why: the model only asks for a tool, it cannot run it. We run it here.

    Takes the model's requests and returns one ToolMessage for each, carrying
    the request id so the model can match each result to its request.
    """
    results = []
    for call in tool_calls:
        print(f"[5] RUN_TOOLS -> TOOL  {call['name']} {call['args']}")  # TEMP
        tool = TOOLS_BY_NAME.get(call["name"])
        if tool is None:
            results.append(ToolMessage(f"No tool named {call['name']}.",
                                       tool_call_id=call["id"]))
        else:
            results.append(tool.invoke(call))  # returns a ToolMessage
        print(f"[7] TOOL -> RUN_TOOLS  {results[-1].content}")  # TEMP
    return results


# ⑧ The rules for the model, and a limit on the loop
# Why: SYSTEM stops invented prices. MAX_ROUNDS stops an endless loop.
SYSTEM = ("You are a shop assistant. Prices and stock come only from the tools. "
          "Never guess them.")
MAX_ROUNDS = 5


# ⑨ The loop: ask, run tools, ask again, until the model answers
def agent(question, history=(), llm=model):
    """Why: one model call only gets a tool request, not an answer. This loop
    keeps going until the model replies in words.

    history: earlier messages, because the model remembers nothing by itself.
    llm: the model to use, so a test can pass a fake one.
    """
    messages = [SystemMessage(SYSTEM), *history, HumanMessage(question)]
    print(f"[1] YOU -> AGENT      question: {question}")  # TEMP
    for _ in range(MAX_ROUNDS):
        print(f"[2] AGENT -> MODEL    sending {len(messages)} messages")  # TEMP
        reply = llm.invoke(messages)
        print(f"[3] MODEL -> AGENT    wants tools: {[c['name'] for c in reply.tool_calls]}")  # TEMP
        messages.append(reply)
        if not reply.tool_calls:
            print(f"[9] AGENT -> YOU      answer: {reply.text}")  # TEMP
            return reply.text
        print("[4] AGENT -> RUN_TOOLS")  # TEMP
        messages += run_tools(reply.tool_calls)
        print("[8] RUN_TOOLS -> AGENT results added, loop goes round again")  # TEMP
    return "Sorry, I couldn't work that out. Please ask in a simpler way."
