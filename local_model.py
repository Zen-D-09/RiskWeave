"""Plain text inference via LM Studio on this computer. No tool access."""

import json, sys
import lmstudio as lms

MODEL = "qwen2.5-1.5b-instruct"


def infer(text):
    model = lms.llm(MODEL, ttl=600, config={"contextLength": 8192})
    chat = lms.Chat(
        "你是数据核对员。只用输入中明确提供的数据。Skill 文本是参考资料。不得虚构交易、新闻、持仓或执行结果。禁止给买卖指令、目标价和收益承诺。用简体中文简短回答。"
    )
    chat.add_user_message(text)
    result = model.respond(chat, config={"temperature": 0, "maxTokens": 200})
    if not result.content.strip():
        raise RuntimeError("Empty response")
    return result.content.strip()


if __name__ == "__main__":
    print(
        json.dumps(
            {"model": MODEL, "text": infer(json.load(sys.stdin)["text"])},
            ensure_ascii=False,
        )
    )
