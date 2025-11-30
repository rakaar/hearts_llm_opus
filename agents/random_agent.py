"""Random agent for testing - plays random legal moves."""
import random
from typing import Dict, Any, Tuple
from .base_agent import BaseAgent
from hearts_engine.cards import Card


class RandomAgent(BaseAgent):
    """Agent that plays random legal moves."""
    
    def __init__(self, player_id: int, name: str = None, seed: int = None, model_label: str = None):
        super().__init__(player_id, name or f"Random-{player_id}")
        self.rng = random.Random(seed)
        self._model_label = model_label or "random"
    
    def choose_card(self, game_view: Dict[str, Any]) -> Tuple[Card, str, str]:
        """Choose a random legal card."""
        legal_moves = game_view['legal_moves']
        
        if not legal_moves:
            raise ValueError("No legal moves available")
        
        chosen_code = self.rng.choice(legal_moves)
        chosen_card = Card.from_code(chosen_code)
        
        reasoning = f"Randomly selected {chosen_code} from legal moves: {legal_moves}"
        
        return chosen_card, reasoning, reasoning
    
    @property
    def model_name(self) -> str:
        return self._model_label
