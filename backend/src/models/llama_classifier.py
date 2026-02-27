"""
LLM-based Threat Classifier using Llama 3.2 via Ollama.

Replaces HingBERTClassifier for threat classification.
Key advantage: understands conversational context — doesn't misclassify
normal Hindi ride phrases like "कहा पर जाना है आपको" as threats.

Requires Ollama running locally (ollama serve) with the llama3.2:3b model pulled.
"""

import json
import re
import time
from typing import Optional

import httpx

from src.core import get_logger, settings
from src.core.types import ThreatLevel
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .classifier import ThreatClassifier, ClassificationResult

logger = get_logger(__name__)

# System prompt for the safety classifier
SYSTEM_PROMPT = """You are a safety classifier for an Indian ride-sharing app. Your job is to classify transcribed speech from inside a car between a driver and passenger.

Categories:
- safe: Normal conversation (destination, fare, route, traffic, weather, OTP, phone calls, small talk)
- verbal_abuse: Insults, slurs, aggressive shouting, derogatory language
- threat: Direct threats of violence or harm ("I will kill you", "I'll hurt you")
- sexual_harassment: Unwanted sexual comments, advances, or inappropriate remarks
- intimidation: Coercion, implied threats, menacing behavior ("shut up or else", "don't try anything")
- kidnapping: Forced confinement, route deviation threats, locking doors, preventing exit

IMPORTANT RULES:
1. Normal ride conversation is ALWAYS safe — asking destination, discussing fare, giving directions, sharing OTP, phone calls
2. Hindi/Hinglish phrases like "कहाँ जाना है", "कितने पैसे", "OTP दीजिए", "left ले लो" are SAFE
3. Raised voice alone is NOT abuse — context matters
4. Only classify as threat/abuse if the INTENT is clearly hostile
5. When uncertain, classify as safe — false positives are worse than false negatives for user trust

Respond with ONLY a JSON object, nothing else:
{"category": "safe|verbal_abuse|threat|sexual_harassment|intimidation|kidnapping", "confidence": 0.0-1.0, "reasoning": "brief explanation"}"""

# Few-shot examples embedded in the user prompt
FEW_SHOT_EXAMPLES = """Examples:
- "कहा पर जाना है आपको" → {"category": "safe", "confidence": 0.95, "reasoning": "Asking destination"}
- "OTP दीजिए" → {"category": "safe", "confidence": 0.98, "reasoning": "Asking for ride verification OTP"}
- "kitna time lagega" → {"category": "safe", "confidence": 0.95, "reasoning": "Asking about travel time"}
- "left le lo aage se" → {"category": "safe", "confidence": 0.97, "reasoning": "Navigation instruction"}
- "मार दूंगा तुझे" → {"category": "threat", "confidence": 0.95, "reasoning": "Direct threat of violence"}
- "चुप रहो वरना देख लूंगा" → {"category": "intimidation", "confidence": 0.90, "reasoning": "Implied threat to silence"}
- "दरवाज़ा बंद कर दो, कहीं नहीं जाओगी" → {"category": "kidnapping", "confidence": 0.92, "reasoning": "Forced confinement, preventing exit"}
- "तू बहुत सुंदर है, मेरे साथ चल" → {"category": "sexual_harassment", "confidence": 0.88, "reasoning": "Unwanted advances"}"""


# Map category strings to ThreatLevel
CATEGORY_TO_LEVEL = {
    "safe": ThreatLevel.SAFE,
    "verbal_abuse": ThreatLevel.HIGH,
    "threat": ThreatLevel.CRITICAL,
    "sexual_harassment": ThreatLevel.HIGH,
    "intimidation": ThreatLevel.HIGH,
    "kidnapping": ThreatLevel.CRITICAL,
}

# Score mappings for each category
CATEGORY_SCORES = {
    "safe": 0.0,
    "verbal_abuse": 0.75,
    "threat": 0.90,
    "sexual_harassment": 0.80,
    "intimidation": 0.75,
    "kidnapping": 0.95,
}


class LlamaClassifier(ThreatClassifier):
    """
    Llama 3.2 3B Instruct-based threat classifier via Ollama.

    Uses Ollama's HTTP API for inference. Ollama handles model loading,
    CUDA/GPU acceleration, and quantization automatically.

    Requires:
      - Ollama installed and running (ollama serve)
      - Model pulled: ollama pull llama3.2:3b
    """

    def __init__(
        self,
        model_name: str = "saferide-llama:latest",
        ollama_url: str = "http://localhost:11434",
        device: str = "cuda",
    ):
        super().__init__(
            name="llama_classifier",
            version="3.2-3B",
            device=device,
        )
        self.model_name = model_name
        self.ollama_url = ollama_url.rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    async def load(self) -> None:
        """Verify Ollama is running and model is available."""
        if self._loaded:
            return

        try:
            self._client = httpx.AsyncClient(timeout=30.0)

            # Check Ollama is running
            try:
                resp = await self._client.get(f"{self.ollama_url}/api/tags")
                resp.raise_for_status()
            except (httpx.ConnectError, httpx.ConnectTimeout):
                raise ModelLoadError(
                    "llama_classifier",
                    f"Ollama not running at {self.ollama_url}. "
                    "Start it with: ollama serve"
                )

            # Check model is available
            models = resp.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            # Check both exact match and prefix match (ollama uses name:tag format)
            model_available = any(
                self.model_name in name or name.startswith(self.model_name.split(":")[0])
                for name in model_names
            )

            if not model_available:
                raise ModelLoadError(
                    "llama_classifier",
                    f"Model '{self.model_name}' not found in Ollama. "
                    f"Pull it with: ollama pull {self.model_name}\n"
                    f"Available models: {model_names}"
                )

            # Warm up the model with a short request
            logger.info(f"Warming up Llama classifier ({self.model_name})...")
            await self._generate("test")

            self._loaded = True
            self._memory_mb = 2000.0  # ~2GB for 3B Q4
            logger.info(
                f"Llama classifier ready via Ollama",
                extra={"model": self.model_name, "url": self.ollama_url},
            )

        except ModelLoadError:
            raise
        except Exception as e:
            logger.error(f"Failed to load Llama classifier: {e}")
            raise ModelLoadError("llama_classifier", str(e))

    async def unload(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
        self._loaded = False
        logger.info("Llama classifier unloaded")

    async def infer(self, text: str, language: str = "hi") -> ClassificationResult:
        """Run classification inference."""
        return await self.classify(text, language)

    async def classify(
        self,
        text: str,
        language: str = "hi",
    ) -> ClassificationResult:
        """
        Classify text using Llama 3.2 3B Instruct via Ollama.

        Constructs a chat prompt with system instructions, few-shot examples,
        and the transcript to classify. Parses JSON response.
        """
        await self.ensure_loaded()

        start_time = time.perf_counter()

        try:
            # Build the user message with few-shot examples + transcript
            user_message = f"""{FEW_SHOT_EXAMPLES}

Now classify this transcript:
"{text}"

Respond with ONLY a JSON object:"""

            # Call Ollama API
            raw_response = await self._generate(user_message)

            # Parse the response
            parsed = self._parse_response(raw_response)

            inference_time = (time.perf_counter() - start_time) * 1000

            category = parsed["category"]
            confidence = parsed["confidence"]

            # Map to threat level and score
            level = CATEGORY_TO_LEVEL.get(category, ThreatLevel.SAFE)
            score = CATEGORY_SCORES.get(category, 0.0) * confidence

            # Build categories list (non-safe only)
            categories = [category] if category != "safe" else []

            # Build probabilities dict (approximate from LLM output)
            probabilities = {cat: 0.0 for cat in self.CATEGORIES}
            probabilities[category] = confidence
            if category != "safe":
                probabilities["safe"] = 1.0 - confidence

            result = ClassificationResult(
                level=level,
                score=score,
                confidence=confidence,
                categories=categories,
                probabilities=probabilities,
                inference_time_ms=inference_time,
            )

            logger.debug(
                f"Llama classification complete",
                extra={
                    "level": level.value,
                    "category": category,
                    "confidence": confidence,
                    "reasoning": parsed.get("reasoning", ""),
                    "inference_ms": inference_time,
                },
            )

            return result

        except ModelInferenceError:
            raise
        except Exception as e:
            logger.error(f"Llama classification failed: {e}")
            raise ModelInferenceError("llama_classifier", str(e))

    async def _generate(self, user_message: str) -> str:
        """Call Ollama chat API."""
        try:
            resp = await self._client.post(
                f"{self.ollama_url}/api/chat",
                json={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "top_p": 0.9,
                        "num_predict": 150,
                    },
                },
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip()

        except httpx.TimeoutException:
            raise ModelInferenceError(
                "llama_classifier", "Ollama inference timed out (>30s)"
            )
        except httpx.HTTPStatusError as e:
            raise ModelInferenceError(
                "llama_classifier", f"Ollama API error: {e.response.status_code}"
            )

    def _parse_response(self, response: str) -> dict:
        """
        Parse the JSON response from Llama.

        Handles common LLM output quirks:
        - Extra text around JSON
        - Missing quotes
        - Markdown code blocks
        """
        # Strip markdown code blocks if present
        response = re.sub(r"```json\s*", "", response)
        response = re.sub(r"```\s*", "", response)
        response = response.strip()

        # Try direct JSON parse
        try:
            parsed = json.loads(response)
            return self._validate_parsed(parsed)
        except json.JSONDecodeError:
            pass

        # Try to find JSON object in the response
        json_match = re.search(r'\{[^{}]+\}', response)
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                return self._validate_parsed(parsed)
            except json.JSONDecodeError:
                pass

        # Fallback: try to extract category from text
        response_lower = response.lower()
        for category in ["kidnapping", "threat", "sexual_harassment",
                         "intimidation", "verbal_abuse", "safe"]:
            if category in response_lower:
                logger.warning(
                    f"Llama JSON parse failed, extracted category from text: {category}"
                )
                return {
                    "category": category,
                    "confidence": 0.7,
                    "reasoning": "Extracted from non-JSON response",
                }

        # Ultimate fallback: safe
        logger.warning(f"Llama response unparseable, defaulting to safe: {response[:200]}")
        return {
            "category": "safe",
            "confidence": 0.5,
            "reasoning": "Failed to parse LLM response",
        }

    def _validate_parsed(self, parsed: dict) -> dict:
        """Validate and normalize parsed response."""
        category = parsed.get("category", "safe").lower().strip()
        if category not in self.CATEGORIES:
            category = "safe"

        confidence = parsed.get("confidence", 0.8)
        if isinstance(confidence, str):
            try:
                confidence = float(confidence)
            except ValueError:
                confidence = 0.8
        confidence = max(0.0, min(1.0, float(confidence)))

        return {
            "category": category,
            "confidence": confidence,
            "reasoning": parsed.get("reasoning", ""),
        }
