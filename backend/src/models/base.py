"""
Base Model Interface

Abstract base class for all ML models.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional
import time

from src.core import get_logger, settings
from src.core.types import ModelType, ModelInfo
from src.core.exceptions import ModelError, ModelNotFoundError, ModelLoadError

logger = get_logger(__name__)


class BaseModel(ABC):
    """
    Abstract base class for ML models.

    All model wrappers should inherit from this class and implement
    the required methods.
    """

    def __init__(
        self,
        model_type: ModelType,
        name: str,
        version: str = "1.0",
        device: str = "cuda",
    ):
        """
        Initialize base model.

        Args:
            model_type: Type of model (VAD, ASR, etc.)
            name: Model name for identification
            version: Model version string
            device: Device to load model on (cuda, cpu)
        """
        self.model_type = model_type
        self.name = name
        self.version = version
        self.device = device
        self._model: Any = None
        self._loaded = False
        self._load_time_ms = 0.0
        self._memory_mb = 0.0

    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    @property
    def info(self) -> ModelInfo:
        """Get model information."""
        return ModelInfo(
            name=self.name,
            type=self.model_type,
            version=self.version,
            device=self.device,
            loaded=self._loaded,
            load_time_ms=self._load_time_ms,
            memory_mb=self._memory_mb,
        )

    @abstractmethod
    async def load(self) -> None:
        """
        Load the model into memory.

        Must be implemented by subclasses.
        """
        pass

    @abstractmethod
    async def unload(self) -> None:
        """
        Unload the model from memory.

        Must be implemented by subclasses.
        """
        pass

    @abstractmethod
    async def infer(self, *args, **kwargs) -> Any:
        """
        Run inference on the model.

        Must be implemented by subclasses.
        """
        pass

    def _check_model_path(self, path: Path) -> None:
        """
        Check if model path exists.

        Args:
            path: Path to model file

        Raises:
            ModelNotFoundError: If path doesn't exist
        """
        if not path.exists():
            raise ModelNotFoundError(self.name, str(path))

    def _time_load(self, load_func):
        """
        Decorator to time model loading.

        Args:
            load_func: Function to time

        Returns:
            Timed wrapper function
        """
        async def wrapper(*args, **kwargs):
            start = time.perf_counter()
            result = await load_func(*args, **kwargs)
            self._load_time_ms = (time.perf_counter() - start) * 1000
            logger.info(
                f"Model {self.name} loaded in {self._load_time_ms:.1f}ms",
                extra={
                    "model": self.name,
                    "load_time_ms": self._load_time_ms,
                    "device": self.device,
                },
            )
            return result
        return wrapper

    async def ensure_loaded(self) -> None:
        """Ensure model is loaded before use."""
        if not self._loaded:
            await self.load()


class ModelManager:
    """
    Manager for loading and caching ML models.

    Handles lazy loading and memory management for all models.
    """

    def __init__(self):
        self._models: dict[str, BaseModel] = {}
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize all required models."""
        if self._initialized:
            return

        logger.info("Initializing model manager...")

        # Models will be loaded lazily when first accessed
        self._initialized = True

        logger.info("Model manager initialized")

    def register(self, key: str, model: BaseModel) -> None:
        """
        Register a model with the manager.

        Args:
            key: Unique key for the model
            model: Model instance
        """
        self._models[key] = model
        logger.debug(f"Registered model: {key}")

    def get(self, key: str) -> Optional[BaseModel]:
        """
        Get a registered model.

        Args:
            key: Model key

        Returns:
            Model instance or None
        """
        return self._models.get(key)

    async def load_model(self, key: str) -> BaseModel:
        """
        Load a specific model.

        Args:
            key: Model key

        Returns:
            Loaded model instance

        Raises:
            ModelError: If model not registered
        """
        model = self._models.get(key)
        if not model:
            raise ModelError(f"Model not registered: {key}")

        if not model.is_loaded:
            await model.load()

        return model

    async def load_all(self) -> None:
        """Load all registered models."""
        for key, model in self._models.items():
            if not model.is_loaded:
                logger.info(f"Loading model: {key}")
                await model.load()

    async def unload_all(self) -> None:
        """Unload all models."""
        for key, model in self._models.items():
            if model.is_loaded:
                logger.info(f"Unloading model: {key}")
                await model.unload()

    def get_status(self) -> dict[str, ModelInfo]:
        """Get status of all registered models."""
        return {key: model.info for key, model in self._models.items()}

    @property
    def total_memory_mb(self) -> float:
        """Get total memory usage of all loaded models."""
        return sum(
            model._memory_mb
            for model in self._models.values()
            if model.is_loaded
        )


# Global model manager instance
model_manager = ModelManager()
