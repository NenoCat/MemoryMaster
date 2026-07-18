import json
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta, date
from .base import BaseAgent
from ..models.schemas import (
    UserProfile, LearningStats, LearningStyle, MemorySpeed,
    MemoryRetention, LearningStability, ProgressTrend
)
from ..core.llm import llm_client


class ProfileAgent(BaseAgent):
    """画像智能体：使用 LLM 分析学习数据，生成学生画像"""

    def __init__(self):
        super().__init__("ProfileAgent")

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理画像分析请求"""
        action = input_data.get("action")

        if action == "generate_profile":
            return await self._generate_profile(input_data)
        elif action == "get_stats":
            return await self._get_stats(input_data)
        elif action == "get_time_series_stats":
            return self._get_time_series_stats(input_data)

        return {"error": "Unknown action"}

    # ------------------------------------------------------------------ #
    # 时序统计（日/周聚合，用于 ECharts 图表）
    # ------------------------------------------------------------------ #

    def _get_time_series_stats(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """按日/周聚合学习记录，返回适合图表展示的时序数据"""
        records = input_data.get("learning_records", [])
        period = input_data.get("period", "daily")  # daily | weekly

        today = datetime.now().date()

        if period == "daily":
            # 最近 14 天
            days = 14
            result = self._aggregate_daily(records, today, days)
        else:
            # 最近 8 周
            result = self._aggregate_weekly(records, today, 8)

        return result

    def _aggregate_daily(
        self, records: List[Dict], today: date, days: int
    ) -> Dict[str, Any]:
        """按天聚合：最近 N 天"""
        # 初始化每天的桶
        buckets: Dict[str, Dict] = {}
        for i in range(days - 1, -1, -1):
            d = (today - timedelta(days=i)).isoformat()
            buckets[d] = {
                "date": d,
                "question_count": 0,
                "correct_count": 0,
                "correct_rate": 0.0,
                "avg_score": 0.0,
                "_scores": [],
            }

        # 填入记录
        for r in records:
            raw_date = r.get("date")
            if not raw_date:
                continue
            try:
                if isinstance(raw_date, datetime):
                    d_str = raw_date.date().isoformat()
                else:
                    d_str = datetime.fromisoformat(str(raw_date)).date().isoformat()
            except Exception:
                continue

            if d_str in buckets:
                buckets[d_str]["question_count"] += 1
                if r.get("correct", False):
                    buckets[d_str]["correct_count"] += 1
                buckets[d_str]["_scores"].append(r.get("score", 0))

        # 计算比率
        daily_stats = []
        for bucket in buckets.values():
            qc = bucket["question_count"]
            cc = bucket["correct_count"]
            scores = bucket.pop("_scores")
            bucket["correct_rate"] = round(cc / qc * 100, 1) if qc > 0 else 0.0
            bucket["avg_score"] = round(sum(scores) / len(scores), 1) if scores else 0.0
            daily_stats.append(bucket)

        return {"period": "daily", "data": daily_stats}

    def _aggregate_weekly(
        self, records: List[Dict], today: date, weeks: int
    ) -> Dict[str, Any]:
        """按周聚合：最近 N 周"""
        # 本周的周一
        monday = today - timedelta(days=today.weekday())

        buckets: Dict[str, Dict] = {}
        for i in range(weeks - 1, -1, -1):
            week_start = monday - timedelta(weeks=i)
            week_end = week_start + timedelta(days=6)
            label = week_start.isoformat()
            buckets[label] = {
                "date": label,
                "week_label": f"{week_start.strftime('%m/%d')}~{week_end.strftime('%m/%d')}",
                "question_count": 0,
                "correct_count": 0,
                "correct_rate": 0.0,
                "avg_score": 0.0,
                "_scores": [],
                "_week_start": week_start,
                "_week_end": week_end,
            }

        for r in records:
            raw_date = r.get("date")
            if not raw_date:
                continue
            try:
                if isinstance(raw_date, datetime):
                    rd = raw_date.date()
                else:
                    rd = datetime.fromisoformat(str(raw_date)).date()
            except Exception:
                continue

            for label, bucket in buckets.items():
                if bucket["_week_start"] <= rd <= bucket["_week_end"]:
                    bucket["question_count"] += 1
                    if r.get("correct", False):
                        bucket["correct_count"] += 1
                    bucket["_scores"].append(r.get("score", 0))
                    break

        weekly_stats = []
        for bucket in buckets.values():
            qc = bucket["question_count"]
            cc = bucket["correct_count"]
            scores = bucket.pop("_scores")
            bucket.pop("_week_start")
            bucket.pop("_week_end")
            bucket["correct_rate"] = round(cc / qc * 100, 1) if qc > 0 else 0.0
            bucket["avg_score"] = round(sum(scores) / len(scores), 1) if scores else 0.0
            weekly_stats.append(bucket)

        return {"period": "weekly", "data": weekly_stats}

    # ------------------------------------------------------------------ #
    # 原有方法
    # ------------------------------------------------------------------ #

    async def _generate_profile(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """生成用户画像 - 优先从长期记忆事件分析"""
        user_id = input_data.get("user_id")
        long_term_events = input_data.get("long_term_events", [])
        mastery_data = input_data.get("mastery_data", [])
        learning_records = input_data.get("learning_records", [])

        has_memory_data = bool(long_term_events) or bool(mastery_data)

        if not has_memory_data and not learning_records:
            return {
                "user_id": user_id,
                "learning_style": LearningStyle.MIXED,
                "memory_speed": MemorySpeed.MEDIUM,
                "memory_retention": MemoryRetention.MEDIUM,
                "learning_stability": LearningStability.MEDIUM,
                "progress_trend": ProgressTrend.STABLE,
                "weak_points": [],
                "strengths": []
            }

        if has_memory_data:
            profile_data = await self._analyze_with_memory(long_term_events, mastery_data, learning_records)
        else:
            profile_data = await self._analyze_with_llm(learning_records)

        weak_points = profile_data.get("weak_points", [])
        if mastery_data:
            mastery_weak = [m for m in mastery_data if m.get("is_weak_point")]
            for m in mastery_weak[:5]:
                content_title = m.get("content_title", "")
                label = content_title if content_title else m.get("chunk_id", "")[:8]
                if label and label not in weak_points:
                    weak_points.append(label)

        strengths = profile_data.get("strengths", [])
        if mastery_data:
            mastered = [m for m in mastery_data if m.get("is_mastered")]
            for m in mastered[:5]:
                content_title = m.get("content_title", "")
                label = content_title if content_title else m.get("chunk_id", "")[:8]
                if label and label not in strengths:
                    strengths.append(label)

        return {
            "user_id": user_id,
            "learning_style": profile_data.get("learning_style", LearningStyle.MIXED),
            "memory_speed": profile_data.get("memory_speed", MemorySpeed.MEDIUM),
            "memory_retention": profile_data.get("memory_retention", MemoryRetention.MEDIUM),
            "learning_stability": profile_data.get("learning_stability", LearningStability.MEDIUM),
            "progress_trend": profile_data.get("progress_trend", ProgressTrend.STABLE),
            "weak_points": weak_points[:10],
            "strengths": strengths[:10],
            "analysis_summary": profile_data.get("analysis_summary", "")
        }

    async def _analyze_with_memory(self, long_term_events: List[Dict],
                                    mastery_data: List[Dict],
                                    learning_records: List[Dict]) -> Dict[str, Any]:
        """从长期记忆事件 + 知识掌握图谱生成画像"""
        memory_summary = self._prepare_memory_summary(long_term_events, mastery_data)
        records_summary = ""
        if learning_records:
            records_summary = self._prepare_records_summary(learning_records[-30:])

        system_prompt = """你是一个专业的教育数据分析师。请根据用户的长期记忆事件和知识掌握数据生成详细的学习画像。

分析维度：
1. 学习风格（visual/auditory/reading/mixed）：根据训练模式偏好判断
   - visual：偏好选择题（图片/视觉辅助）
   - auditory：偏好语音模式
   - reading：偏好填空题（文字阅读）
   - mixed：多种模式均衡使用

2. 记忆速度（fast/medium/slow）：
   - fast：首次学习达到80%正确率所需次数 ≤ 2次
   - medium：需要 3-4 次
   - slow：需要 5 次以上

3. 记忆持久度（short/medium/long）：
   - 根据复习间隔内的保持率判断
   - long：复习时仍能保持 80% 以上正确率

4. 学习稳定性（high/medium/low）：
   - 根据每日学习时长和正确率波动判断

5. 进步趋势（up/stable/down）：
   - 根据近期表现变化趋势判断

6. 薄弱点：错误率高的知识内容
7. 优势：掌握度高的知识内容

请以 JSON 格式返回：
{
    "learning_style": "visual|auditory|reading|mixed",
    "memory_speed": "fast|medium|slow",
    "memory_retention": "short|medium|long",
    "learning_stability": "high|medium|low",
    "progress_trend": "up|stable|down",
    "weak_points": ["薄弱点1", "薄弱点2"],
    "strengths": ["优势1", "优势2"],
    "analysis_summary": "分析总结"
}"""

        user_message = f"请分析以下用户记忆数据：\n\n{memory_summary}"
        if records_summary:
            user_message += f"\n\n补充学习记录：\n{records_summary}"

        try:
            response = await llm_client.chat(system_prompt, user_message, temperature=0.3)
            result = self._parse_json_response(response)

            return {
                "learning_style": LearningStyle(result.get("learning_style", "mixed")),
                "memory_speed": MemorySpeed(result.get("memory_speed", "medium")),
                "memory_retention": MemoryRetention(result.get("memory_retention", "medium")),
                "learning_stability": LearningStability(result.get("learning_stability", "medium")),
                "progress_trend": ProgressTrend(result.get("progress_trend", "stable")),
                "weak_points": result.get("weak_points", []),
                "strengths": result.get("strengths", []),
                "analysis_summary": result.get("analysis_summary", "")
            }

        except Exception as e:
            print(f"LLM 记忆分析失败: {e}")
            return self._fallback_analysis_from_memory(long_term_events, mastery_data, learning_records)

    def _prepare_memory_summary(self, events: List[Dict], mastery_data: List[Dict]) -> str:
        """准备记忆事件摘要"""
        summary = "=== 长期记忆事件 ===\n"

        event_type_counts: Dict[str, int] = {}
        for e in events:
            et = e.get("event_type", "unknown")
            event_type_counts[et] = event_type_counts.get(et, 0) + 1

        summary += f"事件总数: {len(events)}\n"
        summary += "事件类型分布:\n"
        for et, count in event_type_counts.items():
            summary += f"  {et}: {count}次\n"

        streak_correct = [e for e in events if e.get("event_type") == "streak_correct"]
        if streak_correct:
            max_streak = max(e.get("data", {}).get("streak_length", 0) for e in streak_correct)
            summary += f"\n最长连续答对: {max_streak}题\n"

        streak_wrong = [e for e in events if e.get("event_type") == "streak_wrong"]
        if streak_wrong:
            max_streak = max(e.get("data", {}).get("streak_length", 0) for e in streak_wrong)
            summary += f"最长连续答错: {max_streak}题\n"

        speed_events = [e for e in events if e.get("event_type") == "speed_milestone"]
        if speed_events:
            speed_counts: Dict[str, int] = {}
            for e in speed_events:
                speed = e.get("data", {}).get("speed", "unknown")
                speed_counts[speed] = speed_counts.get(speed, 0) + 1
            summary += f"\n记忆速度分布: {speed_counts}\n"

        retention_events = [e for e in events if e.get("event_type") in ("retention_confirmed", "retention_decayed")]
        if retention_events:
            confirmed = sum(1 for e in retention_events if e.get("event_type") == "retention_confirmed")
            decayed = sum(1 for e in retention_events if e.get("event_type") == "retention_decayed")
            summary += f"\n记忆保持确认: {confirmed}次, 记忆衰退: {decayed}次\n"

        mode_pref = [e for e in events if e.get("event_type") == "mode_preference"]
        if mode_pref:
            latest = mode_pref[-1]
            summary += f"\n模式偏好: {latest.get('data', {})}\n"

        summary += "\n=== 知识掌握图谱 ===\n"
        if mastery_data:
            total_chunks = len(mastery_data)
            mastered = sum(1 for m in mastery_data if m.get("is_mastered"))
            weak = sum(1 for m in mastery_data if m.get("is_weak_point"))
            avg_mastery = sum(m.get("mastery_level", 0) for m in mastery_data) / total_chunks if total_chunks else 0

            summary += f"已学习知识点: {total_chunks}\n"
            summary += f"已掌握: {mastered}, 薄弱: {weak}, 学习中: {total_chunks - mastered - weak}\n"
            summary += f"平均掌握度: {avg_mastery:.1f}%\n"

            weak_items = [m for m in mastery_data if m.get("is_weak_point")][:5]
            if weak_items:
                summary += "\n薄弱知识点:\n"
                for m in weak_items:
                    title = m.get("content_title", m.get("chunk_id", "")[:8])
                    summary += f"  {title}: 掌握度={m.get('mastery_level', 0):.0f}%, 尝试={m.get('attempt_count', 0)}次\n"

            mastered_items = [m for m in mastery_data if m.get("is_mastered")][:5]
            if mastered_items:
                summary += "\n已掌握知识点:\n"
                for m in mastered_items:
                    title = m.get("content_title", m.get("chunk_id", "")[:8])
                    summary += f"  {title}: 掌握度={m.get('mastery_level', 0):.0f}%, 最高分={m.get('best_score', 0):.0f}\n"
        else:
            summary += "暂无知识掌握数据\n"

        return summary

    def _fallback_analysis_from_memory(self, events: List[Dict], mastery_data: List[Dict],
                                        learning_records: List[Dict]) -> Dict[str, Any]:
        """从记忆数据回退分析"""
        if learning_records:
            base = self._fallback_analysis(learning_records)
        else:
            base = {
                "learning_style": LearningStyle.MIXED,
                "memory_speed": MemorySpeed.MEDIUM,
                "memory_retention": MemoryRetention.MEDIUM,
                "learning_stability": LearningStability.MEDIUM,
                "progress_trend": ProgressTrend.STABLE,
                "weak_points": [],
                "strengths": []
            }

        speed_events = [e for e in events if e.get("event_type") == "speed_milestone"]
        if speed_events:
            fast_count = sum(1 for e in speed_events if e.get("data", {}).get("speed") == "fast")
            slow_count = sum(1 for e in speed_events if e.get("data", {}).get("speed") == "slow")
            if fast_count > slow_count:
                base["memory_speed"] = MemorySpeed.FAST
            elif slow_count > fast_count:
                base["memory_speed"] = MemorySpeed.SLOW

        retention_events = [e for e in events if e.get("event_type") in ("retention_confirmed", "retention_decayed")]
        if retention_events:
            confirmed = sum(1 for e in retention_events if e.get("event_type") == "retention_confirmed")
            decayed = sum(1 for e in retention_events if e.get("event_type") == "retention_decayed")
            if confirmed > decayed * 2:
                base["memory_retention"] = MemoryRetention.LONG
            elif decayed > confirmed:
                base["memory_retention"] = MemoryRetention.SHORT

        mode_pref = [e for e in events if e.get("event_type") == "mode_preference"]
        if mode_pref:
            dominant = mode_pref[-1].get("data", {}).get("dominant_mode", "")
            style_map = {
                "fill_blank": LearningStyle.READING,
                "choice": LearningStyle.VISUAL,
                "voice": LearningStyle.AUDITORY,
            }
            if dominant in style_map:
                base["learning_style"] = style_map[dominant]

        if mastery_data:
            weak = [m for m in mastery_data if m.get("is_weak_point")]
            mastered = [m for m in mastery_data if m.get("is_mastered")]
            for m in weak[:5]:
                title = m.get("content_title", "")
                if title and title not in base["weak_points"]:
                    base["weak_points"].append(title)
            for m in mastered[:5]:
                title = m.get("content_title", "")
                if title and title not in base["strengths"]:
                    base["strengths"].append(title)

        return base

    async def _analyze_with_llm(self, learning_records: List[Dict]) -> Dict[str, Any]:
        """使用 LLM 分析学习记录"""
        records_summary = self._prepare_records_summary(learning_records)

        system_prompt = """你是一个专业的教育数据分析师。请根据学生的学习记录生成详细的学习画像。

分析维度：
1. 学习风格（visual/visual型/reading/mixed）：根据训练模式偏好判断
   - visual：偏好选择题（图片/视觉辅助）
   - auditory：偏好的语音模式
   - reading：偏好填空题（文字阅读）
   - mixed：多种模式均衡使用

2. 记忆速度（fast/medium/slow）：
   - fast：首次学习达到80%正确率所需次数 ≤ 2次
   - medium：需要 3-4 次
   - slow：需要 5 次以上

3. 记忆持久度（short/medium/long）：
   - 根据复习间隔内的保持率判断
   - long：复习时仍能保持 80% 以上正确率

4. 学习稳定性（high/medium/low）：
   - 根据每日学习时长和正确率波动判断

5. 进步趋势（up/stable/down）：
   - 根据近期表现变化趋势判断

6. 薄弱点：错误率高的内容类型
7. 优势：表现好的内容类型

请以 JSON 格式返回：
{
    "learning_style": "visual|auditory|reading|mixed",
    "memory_speed": "fast|medium|slow",
    "memory_retention": "short|medium|long",
    "learning_stability": "high|medium|low",
    "progress_trend": "up|stable|down",
    "weak_points": ["薄弱点1", "薄弱点2"],
    "strengths": ["优势1", "优势2"],
    "analysis_summary": "分析总结"
}"""

        user_message = f"请分析以下学习记录：\n\n{records_summary}"

        try:
            response = await llm_client.chat(system_prompt, user_message, temperature=0.3)
            result = self._parse_json_response(response)

            return {
                "learning_style": LearningStyle(result.get("learning_style", "mixed")),
                "memory_speed": MemorySpeed(result.get("memory_speed", "medium")),
                "memory_retention": MemoryRetention(result.get("memory_retention", "medium")),
                "learning_stability": LearningStability(result.get("learning_stability", "medium")),
                "progress_trend": ProgressTrend(result.get("progress_trend", "stable")),
                "weak_points": result.get("weak_points", []),
                "strengths": result.get("strengths", [])
            }

        except Exception as e:
            print(f"LLM 分析失败: {e}")
            return self._fallback_analysis(learning_records)

    def _prepare_records_summary(self, records: List[Dict]) -> str:
        """准备学习记录摘要"""
        total = len(records)
        correct_count = sum(1 for r in records if r.get("correct", False))
        avg_score = sum(r.get("score", 0) for r in records) / total if total else 0

        mode_stats = {}
        for r in records:
            mode = r.get("mode", "unknown")
            if mode not in mode_stats:
                mode_stats[mode] = {"count": 0, "correct": 0, "total_score": 0}
            mode_stats[mode]["count"] += 1
            if r.get("correct", False):
                mode_stats[mode]["correct"] += 1
            mode_stats[mode]["total_score"] += r.get("score", 0)

        summary = f"学习记录总数: {total}\n"
        summary += f"总正确率: {correct_count}/{total} ({correct_count/total*100:.1f}%)\n"
        summary += f"平均得分: {avg_score:.1f}\n\n"

        summary += "各模式表现:\n"
        for mode, stats in mode_stats.items():
            accuracy = stats["correct"] / stats["count"] * 100 if stats["count"] else 0
            avg_mode_score = stats["total_score"] / stats["count"] if stats["count"] else 0
            summary += f"  {mode}: 次数={stats['count']}, 正确率={accuracy:.1f}%, 平均分={avg_mode_score:.1f}\n"

        recent_records = [r for r in records if r.get("date")]
        if recent_records:
            summary += "\n最近学习记录:\n"
            for r in recent_records[-10:]:
                date_val = r.get("date")
                if isinstance(date_val, datetime):
                    date_str = date_val.strftime("%Y-%m-%d")
                else:
                    date_str = str(date_val)
                summary += f"  {date_str}: 模式={r.get('mode', 'unknown')}, 正确={r.get('correct', False)}, 得分={r.get('score', 0)}\n"

        return summary

    async def _get_stats(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """获取学习统计"""
        user_id = input_data.get("user_id")
        records = input_data.get("learning_records", [])

        total_questions = len(records)
        correct_count = sum(1 for r in records if r.get("correct", False))
        correct_rate = (correct_count / total_questions * 100) if total_questions > 0 else 0

        total_time = sum(r.get("study_time", 0) for r in records)

        dates = [r.get("date") for r in records if r.get("date")]
        streak_days = self._calculate_streak(dates)

        last_date = max(dates) if dates else None

        return {
            "total_study_time": total_time,
            "total_questions": total_questions,
            "correct_rate": round(correct_rate, 1),
            "streak_days": streak_days,
            "last_study_date": last_date
        }

    def _calculate_streak(self, dates: List) -> int:
        """计算连续学习天数"""
        if not dates:
            return 0

        date_objs = []
        for d in dates:
            if isinstance(d, datetime):
                date_objs.append(d.date())
            elif isinstance(d, str):
                try:
                    date_objs.append(datetime.fromisoformat(d).date())
                except Exception:
                    continue

        if not date_objs:
            return 0

        unique_dates = sorted(set(date_objs), reverse=True)

        if not unique_dates:
            return 0

        streak = 1
        today = datetime.now().date()

        if (today - unique_dates[0]).days > 1:
            return 0

        for i in range(1, len(unique_dates)):
            if (unique_dates[i-1] - unique_dates[i]).days == 1:
                streak += 1
            else:
                break

        return streak

    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """解析 LLM 返回的 JSON，支持多种格式和错误恢复"""
        # 先尝试直接解析整个响应
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass

        # 尝试提取所有代码块
        import re
        blocks = re.findall(r'```(?:\w+)?\n(.*?)\n```', response, re.DOTALL)
        for block in blocks:
            try:
                return json.loads(block.strip())
            except json.JSONDecodeError:
                continue

        # 最后尝试查找第一个 { 和最后一个 } 之间的内容
        start = response.find('{')
        end = response.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(response[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("无法从响应中解析 JSON")

    def _fallback_analysis(self, records: List[Dict]) -> Dict[str, Any]:
        """LLM 失败时的回退分析"""
        mode_count = {}
        correct_by_mode = {}

        for r in records:
            mode = r.get("mode", "unknown")
            mode_count[mode] = mode_count.get(mode, 0) + 1
            if mode not in correct_by_mode:
                correct_by_mode[mode] = {"correct": 0, "total": 0}
            correct_by_mode[mode]["total"] += 1
            if r.get("correct", False):
                correct_by_mode[mode]["correct"] += 1

        max_mode = max(mode_count.items(), key=lambda x: x[1])[0] if mode_count else "fill_blank"
        style_map = {
            "fill_blank": LearningStyle.READING,
            "choice": LearningStyle.VISUAL,
            "wrong_book": LearningStyle.READING,
            "voice": LearningStyle.AUDITORY
        }
        learning_style = style_map.get(max_mode, LearningStyle.MIXED)

        total_correct = sum(1 for r in records if r.get("correct", False))
        accuracy = total_correct / len(records) if records else 0

        if accuracy >= 0.8:
            memory_speed = MemorySpeed.FAST
        elif accuracy >= 0.5:
            memory_speed = MemorySpeed.MEDIUM
        else:
            memory_speed = MemorySpeed.SLOW

        weak_points = []
        strengths = []

        for mode, stats in correct_by_mode.items():
            acc = stats["correct"] / stats["total"] if stats["total"] else 0
            if acc < 0.5:
                weak_points.append(f"{mode}模式")
            elif acc >= 0.8:
                strengths.append(f"{mode}模式")

        return {
            "learning_style": learning_style,
            "memory_speed": memory_speed,
            "memory_retention": MemoryRetention.MEDIUM,
            "learning_stability": LearningStability.MEDIUM,
            "progress_trend": ProgressTrend.STABLE,
            "weak_points": weak_points,
            "strengths": strengths
        }
