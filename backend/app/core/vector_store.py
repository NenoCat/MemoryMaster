import os
import uuid
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import httpx
from .config import get_settings

settings = get_settings()

# 禁用 Chroma 匿名遥测
os.environ["ANONYMIZED_TELEMETRY"] = "False"


class EmbeddingClient:
    """Embedding 客户端 - 使用 SiliconFlow API"""

    def __init__(self):
        self.api_key = getattr(settings, "EMBEDDING_API_KEY", None) or settings.LLM_API_KEY
        self.base_url = (getattr(settings, "EMBEDDING_BASE_URL", None) or settings.LLM_BASE_URL).rstrip("/")
        self.model = getattr(settings, "EMBEDDING_MODEL", "BAAI/bge-m3")
        print(f"[EmbeddingClient] 初始化 - model={self.model}, base_url={self.base_url}, api_key={'已设置' if self.api_key else '未设置'}")

    def is_configured(self) -> bool:
        configured = bool(self.api_key and self.base_url)
        print(f"[EmbeddingClient] is_configured={configured}")
        return configured

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """将文本列表转换为向量"""
        print(f"[EmbeddingClient] embed 被调用, texts数量={len(texts)}")
        if not self.is_configured():
            raise RuntimeError("Embedding API 未配置，请检查 LLM_API_KEY 和 LLM_BASE_URL")

        batch_size = 8
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            print(f"[EmbeddingClient] 处理第 {i//batch_size + 1} 批, 大小={len(batch)}")
            embeddings = await self._embed_batch(batch)
            all_embeddings.extend(embeddings)

        print(f"[EmbeddingClient] embed 完成, 共返回 {len(all_embeddings)} 个向量")
        return all_embeddings

    async def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """批量 embedding（内部方法）"""
        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "input": texts,
            "encoding_format": "float"
        }
        print(f"[EmbeddingClient] _embed_batch 请求 - url={url}, model={self.model}, batch_size={len(texts)}")

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, headers=headers, json=payload)
                print(f"[EmbeddingClient] _embed_batch 响应状态码={response.status_code}")
                response.raise_for_status()
                data = response.json()

                embeddings = sorted(data["data"], key=lambda x: x["index"])
                print(f"[EmbeddingClient] _embed_batch 成功, 返回 {len(embeddings)} 个向量")
                return [item["embedding"] for item in embeddings]

            except httpx.HTTPStatusError as e:
                print(f"[EmbeddingClient] HTTPStatusError: {e.response.status_code} - {e.response.text}")
                raise RuntimeError(f"Embedding API 请求失败: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                print(f"[EmbeddingClient] Exception: {type(e).__name__}: {e}")
                raise RuntimeError(f"Embedding 生成失败: {e}")


# 全局 Embedding 客户端
embedding_client = EmbeddingClient()


class VectorStore:
    """向量存储封装 - 基于 ChromaDB"""

    _instance: Optional["VectorStore"] = None
    _chroma_client: Optional[Any] = None
    _collection: Optional[Any] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _init_chroma(self):
        """初始化 ChromaDB 客户端和集合"""
        if self._collection is not None:
            return

        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
        except ImportError:
            raise RuntimeError("chromadb 未安装，请运行: pip install chromadb")

        persist_dir = Path(settings.CHROMA_PERSIST_DIR)
        persist_dir.mkdir(parents=True, exist_ok=True)

        self._chroma_client = chromadb.Client(
            ChromaSettings(
                persist_directory=str(persist_dir),
                anonymized_telemetry=False
            )
        )

        # 获取或创建集合
        self._collection = self._chroma_client.get_or_create_collection(
            name="content_chunks",
            metadata={"hnsw:space": "cosine"}
        )

    @property
    def collection(self):
        """获取 Chroma 集合"""
        self._init_chroma()
        return self._collection

    async def add_chunks(
        self,
        content_id: str,
        chunks: List[Dict[str, Any]]
    ) -> bool:
        """
        将内容块添加到向量库

        Args:
            content_id: 内容ID
            chunks: 内容块列表，每个块包含 id, content, keywords, tags 等

        Returns:
            是否成功
        """
        print(f"[VectorStore.add_chunks] 开始 - content_id={content_id}, chunks数量={len(chunks)}")
        if not chunks:
            print("[VectorStore.add_chunks] chunks为空，直接返回True")
            return True

        if not embedding_client.is_configured():
            print("[VectorStore.add_chunks] 警告: Embedding API 未配置，跳过向量存储")
            return False

        try:
            texts = [chunk.get("content", "") for chunk in chunks]
            print(f"[VectorStore.add_chunks] 准备生成 embedding, texts数量={len(texts)}")
            embeddings = await embedding_client.embed(texts)
            print(f"[VectorStore.add_chunks] embedding 生成完成, 数量={len(embeddings)}")

            ids = [chunk.get("id", str(uuid.uuid4())) for chunk in chunks]
            metadatas = []
            for chunk in chunks:
                metadata = {
                    "content_id": content_id,
                    "chunk_id": chunk.get("id", ""),
                    "keywords": ",".join(chunk.get("keywords", [])),
                    "tags": ",".join(chunk.get("tags", [])),
                    "difficulty": chunk.get("difficulty", "medium")
                }
                metadatas.append(metadata)
            print(f"[VectorStore.add_chunks] 准备写入 ChromaDB, ids数量={len(ids)}")

            await asyncio.to_thread(
                self.collection.add,
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
            print(f"[VectorStore.add_chunks] ChromaDB 写入成功 - content_id={content_id}")

            return True

        except Exception as e:
            print(f"[VectorStore.add_chunks] 添加向量失败: {type(e).__name__}: {e}")
            return False

    async def search_similar(
        self,
        query: str,
        top_k: int = 5,
        content_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        语义搜索相似内容

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量
            content_id: 可选，排除特定 content_id 的结果

        Returns:
            相似内容列表
        """
        if not embedding_client.is_configured():
            return []

        try:
            embeddings = await embedding_client.embed([query])

            results = await asyncio.to_thread(
                self.collection.query,
                query_embeddings=embeddings,
                n_results=top_k * 2,
                include=["metadatas", "documents", "distances"]
            )

            formatted = self._format_results(results, top_k * 2)

            if content_id:
                formatted = [r for r in formatted if r.get("content_id") != content_id]

            return formatted[:top_k]

        except Exception as e:
            print(f"语义搜索失败: {e}")
            return []

    async def get_similar_chunks(
        self,
        chunk_id: str,
        content_id: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        获取与指定内容块相似的其他内容块

        Args:
            chunk_id: 内容块ID
            content_id: 内容ID（用于排除同一内容的结果）
            top_k: 返回结果数量

        Returns:
            相似内容块列表
        """
        try:
            result = await asyncio.to_thread(
                self.collection.get,
                ids=[chunk_id],
                include=["embeddings"]
            )

            if not result or not result.get("embeddings") or len(result["embeddings"]) == 0:
                return []

            embedding = result["embeddings"][0]

            results = await asyncio.to_thread(
                self.collection.query,
                query_embeddings=[embedding],
                n_results=top_k * 3,
                include=["metadatas", "documents", "distances"]
            )

            formatted = self._format_results(results, top_k * 3)
            filtered = [r for r in formatted if r.get("content_id") != content_id]
            return filtered[:top_k]

        except Exception as e:
            print(f"获取相似内容失败: {e}")
            return []

    def delete_by_content_id(self, content_id: str) -> bool:
        """
        删除指定内容的所有向量

        Args:
            content_id: 内容ID

        Returns:
            是否成功
        """
        try:
            self.collection.delete(where={"content_id": content_id})
            return True
        except Exception as e:
            print(f"删除向量失败: {e}")
            return False

    def delete_by_chunk_ids(self, chunk_ids: List[str]) -> bool:
        """
        删除指定的内容块向量

        Args:
            chunk_ids: 内容块ID列表

        Returns:
            是否成功
        """
        if not chunk_ids:
            return True

        try:
            self.collection.delete(ids=chunk_ids)
            return True
        except Exception as e:
            print(f"删除向量失败: {e}")
            return False

    def _format_results(
        self,
        results: Dict[str, Any],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """格式化 Chroma 查询结果"""
        formatted = []

        if not results or not results.get("ids"):
            return formatted

        ids = results["ids"][0]
        documents = results.get("documents", [[]])[0] if results.get("documents") else []
        metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
        distances = results.get("distances", [[]])[0] if results.get("distances") else []

        for i, doc_id in enumerate(ids):
            if i >= top_k:
                break

            metadata = metadatas[i] if i < len(metadatas) else {}
            distance = distances[i] if i < len(distances) else 0

            # cosine distance -> similarity score (0-100)
            similarity = max(0, min(100, round((1 - distance) * 100, 1)))

            formatted.append({
                "chunk_id": doc_id,
                "content_id": metadata.get("content_id", ""),
                "content": documents[i] if i < len(documents) else "",
                "keywords": metadata.get("keywords", "").split(",") if metadata.get("keywords") else [],
                "tags": metadata.get("tags", "").split(",") if metadata.get("tags") else [],
                "difficulty": metadata.get("difficulty", "medium"),
                "similarity": similarity
            })

        return formatted

    def get_stats(self) -> Dict[str, Any]:
        """获取向量库统计信息"""
        try:
            count = self.collection.count()
            return {
                "total_vectors": count,
                "collection_name": "content_chunks"
            }
        except Exception as e:
            return {"error": str(e)}


# 全局向量存储实例
vector_store = VectorStore()
