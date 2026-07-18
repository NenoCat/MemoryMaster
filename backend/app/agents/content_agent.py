import uuid
import base64
import asyncio
from typing import List, Dict, Any
from .base import BaseAgent
from ..models.schemas import ContentChunk
from ..core.config import get_settings
from langchain.text_splitter import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
import httpx
import os
from pathlib import Path
from datetime import datetime


class ContentAgent(BaseAgent):
    """内容处理智能体：使用 LangChain 进行文本分块，支持 PDF OCR"""

    def __init__(self):
        super().__init__("ContentAgent")
        self.settings = get_settings()

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理内容导入请求"""
        text = input_data.get("text", "")
        title = input_data.get("title", "")
        tags = input_data.get("tags", [])
        file_type = input_data.get("file_type", "text")
        file_content = input_data.get("file_content")
        pages = input_data.get("pages")  # 前端传来的 base64 图片列表

        print(f"[ContentAgent] process 开始 - file_type={file_type}, title={title}, has_pages={bool(pages)}, has_file_content={bool(file_content)}")

        is_pdf = file_type == "pdf" or input_data.get("is_pdf", False)

        if is_pdf:
            print(f"[ContentAgent] 识别为 PDF, pages数量={len(pages) if pages else 0}")
            # PDF 处理：OCR 识别为 Markdown
            if pages:
                # 前端已转好图片 base64 列表
                markdown_text = await self._ocr_pages(pages)
            elif file_content:
                # 后端将 PDF 转为图片后 OCR（需要 PyMuPDF）
                markdown_text = await self._process_pdf(file_content)
            else:
                raise ValueError("PDF 处理需要 file_content 或 pages 参数")
            print(f"[ContentAgent] OCR 完成, markdown_text 长度={len(markdown_text)}")
            print(f"[ContentAgent] OCR 结果预览: {markdown_text[:500]}...")
            chunks_data = self._split_markdown(markdown_text)
        else:
            print(f"[ContentAgent] 识别为普通文本")
            # 普通文本处理
            if not text and file_content:
                try:
                    text = base64.b64decode(file_content).decode("utf-8")
                    print(f"[ContentAgent] base64 解码成功, text 长度={len(text)}")
                except Exception as e:
                    print(f"[ContentAgent] base64 解码失败: {e}")
                    text = str(file_content)
            chunks_data = self._split_text(text)

        print(f"[ContentAgent] 分块完成, 共 {len(chunks_data)} 块")

        content_chunks = []
        for chunk_text in chunks_data:
            if not chunk_text or not chunk_text.strip():
                continue
            chunk = ContentChunk(
                id=str(uuid.uuid4()),
                content=chunk_text.strip(),
                keywords=[],  # 不再生成关键词
                tags=tags,
                difficulty="medium"
            )
            content_chunks.append(chunk)

        content_id = str(uuid.uuid4())
        print(f"[ContentAgent] process 完成 - content_id={content_id}, total_chunks={len(content_chunks)}")

        return {
            "content_id": content_id,
            "title": title or "未命名内容",
            "chunks": content_chunks,
            "total_chunks": len(content_chunks)
        }

    def _split_text(self, text: str) -> List[str]:
        """使用 RecursiveCharacterTextSplitter 分块

        策略：
        - 整体字符 <= 300：不切分，返回单块
        - 整体字符 > 300：按段落或标点符号递归切分
        """
        text = text.strip()
        if not text:
            return []
        if len(text) <= 300:
            return [text]

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=300,
            chunk_overlap=50,
            separators=["\n\n", "\n", "。", "，", "；", ". ", ", ", " ", ""]
        )
        chunks = splitter.split_text(text)
        return [c.strip() for c in chunks if c.strip()]

    def _split_markdown(self, text: str) -> List[str]:
        """使用 MarkdownHeaderTextSplitter 分块，过长块二次切分

        策略：
        - 先按 Markdown 标题层级分块
        - 每个标题下的内容若超过 300 字符，再用 RecursiveCharacterTextSplitter 切分
        - 保留标题在第一个子块中
        """
        text = text.strip()
        if not text:
            return []
        if len(text) <= 300:
            return [text]

        headers_to_split_on = [
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
            ("####", "Header 4"),
        ]
        splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
        try:
            docs = splitter.split_text(text)
        except Exception:
            # Markdown 格式异常时回退到普通文本分块
            return self._split_text(text)

        result = []
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=300,
            chunk_overlap=50,
            separators=["\n\n", "\n", "。", "，", "；", ". ", ", ", " ", ""]
        )

        for doc in docs:
            # 重建带标题的内容
            header_lines = []
            for level in range(1, 5):
                key = f"Header {level}"
                if key in doc.metadata and doc.metadata[key]:
                    header_lines.append(f"{'#' * level} {doc.metadata[key]}")

            header = "\n".join(header_lines)
            content = doc.page_content.strip()

            if not content:
                continue

            if header:
                full_text = f"{header}\n\n{content}"
            else:
                full_text = content

            if len(full_text) <= 300:
                result.append(full_text)
            else:
                # 内容过长，切分内容部分，保留标题在第一个子块
                sub_chunks = text_splitter.split_text(content)
                for i, sub in enumerate(sub_chunks):
                    if i == 0 and header:
                        result.append(f"{header}\n\n{sub}")
                    else:
                        result.append(sub)

        return result if result else self._split_text(text)

    async def _process_pdf(self, file_content: str) -> str:
        """处理 PDF 文件：转为图片后 OCR 识别

        需要安装 PyMuPDF：pip install PyMuPDF
        """
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise ImportError(
                "处理 PDF 需要安装 PyMuPDF。请运行: pip install PyMuPDF"
            )

        pdf_bytes = base64.b64decode(file_content)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        pages_base64 = []
        pdf_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_dir = Path("./data/pdf_images") / f"{timestamp}_{pdf_id}"
        save_dir.mkdir(parents=True, exist_ok=True)

        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=200)
            img_bytes = pix.tobytes("png")
            
            img_filename = f"page_{i+1:03d}.png"
            img_path = save_dir / img_filename
            with open(img_path, "wb") as f:
                f.write(img_bytes)
            
            pages_base64.append(base64.b64encode(img_bytes).decode("utf-8"))
        
        doc.close()
        
        print(f"PDF已转换为{len(pages_base64)}张图片，保存至: {save_dir}")

        return await self._ocr_pages(pages_base64)

    async def _ocr_pages(self, pages: List[str]) -> str:
        """OCR 识别多张图片"""
        print(f"[_ocr_pages] 开始 OCR, 共 {len(pages)} 页")
        results = []
        for i, page_b64 in enumerate(pages):
            try:
                print(f"[_ocr_pages] 处理第 {i+1}/{len(pages)} 页, base64长度={len(page_b64)}")
                page_text = await self._ocr_image(page_b64)
                print(f"[_ocr_pages] 第 {i+1} 页识别成功, 结果长度={len(page_text)}")
                results.append(page_text)
            except Exception as e:
                print(f"[_ocr_pages] 第 {i+1} 页识别失败: {type(e).__name__}: {e}")
                results.append(f"<!-- 第 {i+1} 页识别失败: {e} -->")
        print(f"[_ocr_pages] OCR 全部完成, 成功 {len([r for r in results if not r.startswith('<!--')])}/{len(pages)} 页")
        return "\n\n".join(results)

    async def _ocr_image(self, image_base64: str) -> str:
        """调用 SiliconFlow OCR API 识别单张图片"""
        settings = self.settings
        url = f"{settings.OCR_BASE_URL}/chat/completions"
        model = settings.OCR_MODEL
        print(f"[_ocr_image] 请求 OCR - url={url}, model={model}, image_base64长度={len(image_base64)}")

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "请将图片中的文字识别并输出为 Markdown 格式，保留原有的标题层级结构。"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            "temperature": 0.1
        }
        print(f"[_ocr_image] 请求体: model={payload['model']}, messages数量={len(payload['messages'])}")

        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    print(f"[_ocr_image] 第 {attempt} 次请求, timeout=120s")
                    response = await client.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {settings.OCR_API_KEY}",
                            "Content-Type": "application/json"
                        },
                        json=payload
                    )
                    print(f"[_ocr_image] 响应状态码={response.status_code}")
                    response.raise_for_status()
                    data = response.json()
                    print(f"[_ocr_image] 响应数据 keys={list(data.keys())}")

                    if "choices" in data and len(data["choices"]) > 0:
                        content = data["choices"][0]["message"]["content"]
                        print(f"[_ocr_image] 识别结果长度={len(content)}, 预览={content[:200]}...")
                        return content
                    else:
                        print(f"[_ocr_image] 警告: 响应中没有 choices, data={data}")
                        return ""
            except (httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                print(f"[_ocr_image] 第 {attempt} 次请求超时: {type(e).__name__}")
                if attempt == max_retries:
                    print(f"[_ocr_image] 已达最大重试次数 {max_retries}, 放弃")
                    raise
                wait_time = attempt * 5
                print(f"[_ocr_image] 等待 {wait_time}s 后重试...")
                await asyncio.sleep(wait_time)
            except httpx.HTTPStatusError as e:
                print(f"[_ocr_image] HTTP 错误: {e.response.status_code} - {e.response.text[:500]}")
                raise
