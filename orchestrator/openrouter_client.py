"""OpenRouter API client for LLM calls."""
import os
import requests
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Response from LLM API."""
    content: str
    model: str
    usage: Dict[str, int]
    raw_response: Dict[str, Any]
    reasoning: str = ""  # For thinking models that return reasoning separately
    error: Optional[str] = None


class OpenRouterClient:
    """Client for OpenRouter API."""
    
    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Model mappings for the Chinese reasoning/thinking models
    MODEL_MAP = {
        'kimi': 'moonshotai/kimi-k2-thinking',
        'qwen': 'qwen/qwen3-235b-a22b',
        'glm': 'z-ai/glm-4.6',
        'deepseek': 'deepseek/deepseek-r1'
    }
    
    def __init__(self, api_key: str = None):
        """
        Initialize client.
        
        Args:
            api_key: OpenRouter API key. If None, reads from OPENROUTER_API_KEY env var.
        """
        self.api_key = api_key or os.environ.get('OPENROUTER_API_KEY')
        if not self.api_key:
            raise ValueError("OpenRouter API key not found. Set OPENROUTER_API_KEY environment variable.")
    
    def get_model_id(self, model_alias: str) -> str:
        """Convert model alias to full OpenRouter model ID."""
        return self.MODEL_MAP.get(model_alias.lower(), model_alias)
    
    def chat(
        self,
        model: str,
        messages: list,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 120
    ) -> LLMResponse:
        """
        Send a chat completion request.
        
        Args:
            model: Model alias or full OpenRouter model ID.
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens in response.
            timeout: Request timeout in seconds.
            
        Returns:
            LLMResponse with content and metadata.
        """
        model_id = self.get_model_id(model)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/hearts-llm-experiment",
            "X-Title": "Hearts LLM Experiment"
        }
        
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                self.BASE_URL,
                headers=headers,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()
            data = response.json()
            
            message = data['choices'][0]['message']
            content = message.get('content', '') or ''
            # Thinking models return reasoning in a separate field
            reasoning = message.get('reasoning', '') or ''
            usage = data.get('usage', {})
            
            # For thinking models: combine reasoning + content for full response
            # The content has the final answer, reasoning has the thought process
            full_content = content
            if reasoning and content:
                full_content = f"REASONING:\n{reasoning}\n\nFINAL_ANSWER:\n{content}"
            elif reasoning and not content:
                full_content = reasoning
            
            return LLMResponse(
                content=full_content,
                model=model_id,
                usage=usage,
                raw_response=data,
                reasoning=reasoning
            )
            
        except requests.exceptions.Timeout:
            return LLMResponse(
                content="",
                model=model_id,
                usage={},
                raw_response={},
                error=f"Request timed out after {timeout}s"
            )
        except requests.exceptions.RequestException as e:
            return LLMResponse(
                content="",
                model=model_id,
                usage={},
                raw_response={},
                error=f"Request failed: {str(e)}"
            )
        except (KeyError, IndexError) as e:
            return LLMResponse(
                content="",
                model=model_id,
                usage={},
                raw_response=data if 'data' in dir() else {},
                error=f"Failed to parse response: {str(e)}"
            )
