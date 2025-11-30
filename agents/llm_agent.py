"""LLM-based agent for Hearts game."""
import random
from typing import Dict, Any, Tuple
from .base_agent import BaseAgent
from hearts_engine.cards import Card
from orchestrator.openrouter_client import OpenRouterClient
from orchestrator.prompt_builder import PromptBuilder
from orchestrator.response_parser import ResponseParser


class LLMAgent(BaseAgent):
    """Agent powered by an LLM via OpenRouter."""
    
    MAX_RETRIES = 2  # Maximum retry attempts for invalid moves
    
    def __init__(
        self,
        player_id: int,
        model: str,
        client: OpenRouterClient,
        name: str = None,
        temperature: float = 0.7
    ):
        """
        Initialize LLM agent.
        
        Args:
            player_id: Player's position (0-3).
            model: Model alias ('kimi', 'qwen', 'glm', 'deepseek') or full model ID.
            client: OpenRouter client instance.
            name: Display name. Defaults to model name.
            temperature: Sampling temperature for LLM.
        """
        display_name = name or f"{model.capitalize()}-P{player_id}"
        super().__init__(player_id, display_name)
        
        self.model = model
        self.client = client
        self.temperature = temperature
        self._last_prompt = ""
        self._last_response = ""
        self._retry_count = 0
    
    def choose_card(self, game_view: Dict[str, Any]) -> Tuple[Card, str, str]:
        """
        Choose a card using the LLM.
        
        Returns:
            Tuple of (chosen_card, reasoning, raw_response)
        """
        self._retry_count = 0
        legal_moves = game_view['legal_moves']
        
        # Build initial prompt
        prompt = PromptBuilder.build_prompt(game_view)
        
        while self._retry_count <= self.MAX_RETRIES:
            self._last_prompt = prompt
            
            # Call LLM
            messages = PromptBuilder.get_messages(prompt)
            response = self.client.chat(
                model=self.model,
                messages=messages,
                temperature=self.temperature
            )
            
            self._last_response = response.content
            
            # Handle API errors
            if response.error:
                print(f"  [!] API error for {self.name}: {response.error}")
                self._retry_count += 1
                if self._retry_count > self.MAX_RETRIES:
                    return self._fallback_random(game_view, f"API error: {response.error}")
                continue
            
            # Parse response
            card, reasoning, parse_error = ResponseParser.parse(
                response.content,
                legal_moves
            )
            
            if card:
                return card, reasoning, response.content
            
            # Invalid card - retry with stricter prompt
            print(f"  [!] Invalid response from {self.name}: {parse_error}")
            self._retry_count += 1
            
            if self._retry_count <= self.MAX_RETRIES:
                # Build retry prompt
                invalid_card = self._extract_attempted_card(response.content)
                prompt = PromptBuilder.build_retry_prompt(
                    game_view,
                    invalid_card or "unknown",
                    parse_error
                )
        
        # All retries failed - fall back to random
        return self._fallback_random(game_view, "Max retries exceeded")
    
    def _fallback_random(self, game_view: Dict[str, Any], reason: str) -> Tuple[Card, str, str]:
        """Fall back to random legal move when LLM fails."""
        legal_moves = game_view['legal_moves']
        chosen_code = random.choice(legal_moves)
        card = Card.from_code(chosen_code)
        
        reasoning = f"FALLBACK: {reason}. Randomly selected {chosen_code}."
        raw = f"[Fallback] {reasoning}"
        
        print(f"  [!] {self.name} using fallback: {chosen_code}")
        
        return card, reasoning, raw
    
    def _extract_attempted_card(self, response: str) -> str:
        """Try to extract what card the model attempted to play."""
        import re
        # Look for any card-like pattern
        match = re.search(r'([2-9]|10|[JQKA])([CDSH♣♦♠♥])', response, re.IGNORECASE)
        if match:
            return f"{match.group(1)}{match.group(2)}".upper()
        return ""
    
    @property
    def model_name(self) -> str:
        return self.client.get_model_id(self.model)
    
    @property
    def last_prompt(self) -> str:
        return self._last_prompt
    
    @property
    def last_response(self) -> str:
        return self._last_response
    
    @property
    def retry_count(self) -> int:
        return self._retry_count
