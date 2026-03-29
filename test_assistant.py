import os
from dotenv import load_dotenv
from openai import OpenAI
import time

load_dotenv()
client = OpenAI()
assistant_id = os.getenv("ASSISTANT_ID")
prompt = "Trong tài liệu của đợt huấn luyện WHO iSupport, có nhắc cụ thể đến các cách lập kế hoạch tự chăm sóc bản thân cho người nhà (self-care). Bạn hãy tóm tắt những ý chính của phần đó theo đúng tài liệu iSupport nhé."

thread = client.beta.threads.create()
print(f"Testing with Thread {thread.id}")
client.beta.threads.messages.create(
    thread_id=thread.id,
    role="user",
    content=prompt
)
stream = client.beta.threads.runs.create(
    thread_id=thread.id,
    assistant_id=assistant_id,
    stream=True
)

full_response = ""
for event in stream:
    if event.event == 'thread.message.delta':
        for block in event.data.delta.content:
            if block.type == 'text':
                full_response += block.text.value
    elif getattr(event, 'event', None) == 'thread.run.step.created':
        if getattr(event.data.step_details, 'type', None) == 'tool_calls':
            print("\n[Tool Call Initiated]")

print("\nResponse:")
print(full_response)
