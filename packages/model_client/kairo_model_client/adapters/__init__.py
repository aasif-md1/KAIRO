"""Adapters for ModelClient protocol implementations."""

from kairo_model_client.adapters.fake import DeterministicFakeAdapter
from kairo_model_client.adapters.deepseek import DeepSeekAdapter

__all__ = ["DeterministicFakeAdapter", "DeepSeekAdapter"]
