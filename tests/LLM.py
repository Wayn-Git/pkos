from langchain_nvidia_ai_endpoints import ChatNVIDIA


client = ChatNVIDIA(
  model="poolside/laguna-xs-2.1",
  api_key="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",
  temperature=1,
  top_p=0.95,
  max_completion_tokens=16384,
)

lc_messages = [
  {
    "role": "user",
    "content": "Hi there! Tell me about how can I integrate my MCP made using fastmcp into langchain + Nvidia nim",
  },
]

response = client.invoke(lc_messages)
if response.additional_kwargs and "reasoning_content" in response.additional_kwargs:
  print(response.additional_kwargs["reasoning_content"])
print(response.content)