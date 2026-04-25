from __future__ import annotations

from dataclasses import dataclass

from app.constants import (
    TRACK_SLUG_AGENT,
    TRACK_SLUG_AI_PAINTING,
    TRACK_SLUG_AI_VIDEO,
    TRACK_SLUG_EMBODIED_AI,
    TRACK_SLUG_LLM,
    TRACK_SLUG_MULTIMODAL,
)


@dataclass(frozen=True)
class TrackConfig:
    slug: str
    name: str
    description: str
    queries: tuple[str, ...]
    keywords: tuple[str, ...]
    topic_keywords: tuple[str, ...]
    summary_hints: tuple[str, ...]


def load_track_configs() -> list[TrackConfig]:
    return [
        TrackConfig(
            slug=TRACK_SLUG_AI_VIDEO,
            name="AI视频",
            description="视频生成、视频编辑、时序视觉生成相关项目。",
            queries=(
                "video generation AI stars:>50",
                "text to video AI stars:>50",
            ),
            keywords=("video generation", "text-to-video", "video editing", "motion", "diffusion video"),
            topic_keywords=("video-generation", "text-to-video", "video-editing", "video-diffusion"),
            summary_hints=("视频生成", "视频编辑", "时序生成"),
        ),
        TrackConfig(
            slug=TRACK_SLUG_LLM,
            name="大模型",
            description="基础模型、推理、微调、RAG、推理框架相关项目。",
            queries=(
                "llm framework stars:>80",
                "large language model stars:>80",
            ),
            keywords=("llm", "language model", "rag", "inference", "fine-tuning", "reasoning"),
            topic_keywords=("llm", "language-model", "rag", "fine-tuning", "inference"),
            summary_hints=("推理框架", "训练与微调", "知识增强"),
        ),
        TrackConfig(
            slug=TRACK_SLUG_MULTIMODAL,
            name="多模态",
            description="视觉语言、语音视觉、多模态理解与生成相关项目。",
            queries=(
                "multimodal model stars:>50",
                "vision language model stars:>50",
            ),
            keywords=("multimodal", "vision language", "vlm", "audio vision", "image text"),
            topic_keywords=("multimodal", "vision-language", "vlm", "image-text"),
            summary_hints=("跨模态理解", "视觉语言", "多模态生成"),
        ),
        TrackConfig(
            slug=TRACK_SLUG_AI_PAINTING,
            name="AI绘画",
            description="文生图、图像编辑、扩散模型与视觉创作工具。",
            queries=(
                "image generation AI stars:>50",
                "diffusion model image stars:>50",
            ),
            keywords=("image generation", "text-to-image", "diffusion", "stable diffusion", "image editing"),
            topic_keywords=("image-generation", "text-to-image", "diffusion", "stable-diffusion"),
            summary_hints=("图像生成", "图像编辑", "扩散模型"),
        ),
        TrackConfig(
            slug=TRACK_SLUG_AGENT,
            name="Agent",
            description="智能体框架、任务规划、工具调用、多代理协作相关项目。",
            queries=(
                "agent framework LLM stars:>50",
                "autonomous agent AI stars:>50",
            ),
            keywords=("agent", "tool use", "workflow", "planning", "multi-agent", "autonomous"),
            topic_keywords=("agent", "agents", "multi-agent", "workflow", "tool-use"),
            summary_hints=("任务规划", "工具调用", "多代理协作"),
        ),
        TrackConfig(
            slug=TRACK_SLUG_EMBODIED_AI,
            name="具身智能",
            description="机器人、控制、仿真、具身决策相关项目。",
            queries=(
                "embodied AI robotics stars:>30",
                "robot learning embodied stars:>30",
            ),
            keywords=("embodied", "robot", "robotics", "control", "simulation", "policy"),
            topic_keywords=("embodied-ai", "robotics", "robot-learning", "simulation"),
            summary_hints=("机器人控制", "仿真训练", "具身决策"),
        ),
    ]
