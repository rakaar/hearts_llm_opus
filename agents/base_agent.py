"""Base agent interface for Hearts players."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
from hearts_engine.cards import Card


class BaseAgent(ABC):
    """Abstract base class for Hearts players."""
    
    def __init__(self, player_id: int, name: str):
        """
        Initialize agent.
        
        Args:
            player_id: Player's position (0-3).
            name: Display name for the player.
        """
        self.player_id = player_id
        self.name = name
    
    @abstractmethod
    def choose_card(self, game_view: Dict[str, Any]) -> Tuple[Card, str, str]:
        """
        Choose a card to play.
        
        Args:
            game_view: Filtered game state from player's perspective.
                       Contains: my_hand, current_trick, tricks_this_hand,
                       scores, legal_moves, etc.
        
        Returns:
            Tuple of (chosen_card, reasoning, raw_response)
            - chosen_card: The Card object to play
            - reasoning: Explanation of the choice (for logging)
            - raw_response: Full raw response (for LLM agents)
        """
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model name for logging."""
        pass
