import json
import logging

from openai import OpenAI

from app.config import settings
from app.schemas import AgentExtractionResult, KeyInfo

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一个专业的文档分析 Agent。用户会提供从 PDF 提取的纯文本。
请仔细阅读并输出 JSON，结构必须严格符合以下 schema：

{
  "summary": "200-500 字的中文摘要，涵盖文档主旨、结论与重要背景",
  "key_info": {
    "title": "文档标题或推断标题，无法确定则为 null",
    "topics": ["主题1", "主题2"],
    "key_points": ["要点1", "要点2"],
    "entities": {
      "people": ["人名"],
      "organizations": ["机构"],
      "locations": ["地点"],
      "other": ["其他实体"]
    },
    "dates": ["文中出现的重要日期或时间范围"],
    "action_items": ["待办、建议或行动项，无则空数组"]
  }
}

要求：
- 仅输出合法 JSON，不要 markdown 代码块
- 信息须基于原文，不要编造文中不存在的事实
- 若文本为空或无法识别，summary 说明原因，其余字段用空值
"""

USER_PROMPT_TEMPLATE = """请分析以下 PDF 文本：

---
{document_text}
---
"""


class PdfSummaryAgent:
    def __init__(self) -> None:
        kwargs: dict = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self._client = OpenAI(**kwargs)
        self._model = settings.openai_model

    def analyze(self, document_text: str) -> AgentExtractionResult:
        if not settings.openai_api_key:
            raise ValueError("未配置 OPENAI_API_KEY")

        if not document_text.strip():
            return AgentExtractionResult(
                summary="未能从 PDF 中提取到可读文本。",
                key_info=KeyInfo(),
            )

        response = self._client.chat.completions.create(
            model=self._model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": USER_PROMPT_TEMPLATE.format(document_text=document_text),
                },
            ],
        )

        content = response.choices[0].message.content or "{}"
        try:
            payload = json.loads(content)
        except json.JSONDecodeError as exc:
            logger.exception("OpenAI 返回非 JSON: %s", content[:500])
            raise ValueError("模型返回格式无效") from exc

        return AgentExtractionResult.from_openai_json(payload)
