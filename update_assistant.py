import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()
assistant_id = os.getenv("ASSISTANT_ID")

with open("docs/prompt.txt", "r", encoding="utf-8") as f:
    instructions = f.read()

# Add explicit tool calling instruction to the top
strong_instruction = (
    "LƯU Ý QUAN TRỌNG NHẤT: BẠN PHẢI LUÔN LUÔN GỌI CÔNG CỤ 'FILE_SEARCH' Bằng mọi giá "
    "khi nhận được câu hỏi. Đừng bao giờ trả lời dựa trên trí nhớ chung. "
    "Tài liệu đính kèm chứa cẩm nang WHO iSupport và Cẩm nang Alzheimer. "
    "HÃY GỌI FILE_SEARCH TRƯỚC KHI TẠO CÂU TRẢ LỜI CHO MỖI LƯỢT CHAT.\n\n"
) + instructions

print("Updating assistant...")
client.beta.assistants.update(
    assistant_id=assistant_id,
    instructions=strong_instruction
)
print("Assistant successfully updated with strict file_search instruction!")
