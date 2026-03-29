import os
from dotenv import load_dotenv
from openai import OpenAI

# Load variables from .env
load_dotenv()

# Initialize OpenAI client 
client = OpenAI()

def setup_assistant():
    print("Reading instructions from docs/prompt.txt...")
    with open("docs/prompt.txt", "r", encoding="utf-8") as f:
        instructions = f.read()

    print("Creating vector store...")
    vector_store = client.vector_stores.create(name="Healthcare Knowledge Base")

    print("Locating PDF files in docs/...")
    file_paths = [os.path.join("docs", f) for f in os.listdir("docs") if f.endswith(".pdf")]
    
    print(f"Uploading {len(file_paths)} files to vector store...")
    file_streams = [open(path, "rb") for path in file_paths]
    
    file_batch = client.vector_stores.file_batches.upload_and_poll(
        vector_store_id=vector_store.id, 
        files=file_streams
    )
    
    # Close file streams
    for f in file_streams:
        f.close()

    print(f"File batch status: {file_batch.status}")
    print(f"File counts: {file_batch.file_counts}")

    print("Creating Assistant...")
    assistant = client.beta.assistants.create(
        name="Healthcare Support Assistant",
        instructions=instructions,
        model="gpt-4o-mini",
        tools=[{"type": "file_search"}],
        tool_resources={"file_search": {"vector_store_ids": [vector_store.id]}}
    )

    print("\n--- SETUP COMPLETE ---")
    print(f"ASSISTANT_ID: {assistant.id}")
    print("Please add the following line to your .env file:")
    print(f"ASSISTANT_ID={assistant.id}")

if __name__ == "__main__":
    setup_assistant()
