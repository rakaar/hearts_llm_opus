"""Deck management: creation, shuffling, dealing."""
import random
from typing import List, Tuple
from .cards import Card, Suit, Rank, sort_hand


class Deck:
    """Standard 52-card deck for Hearts."""
    
    def __init__(self, seed: int = None):
        """
        Create a new deck.
        
        Args:
            seed: Optional random seed for reproducible shuffles.
        """
        self.cards: List[Card] = []
        self.rng = random.Random(seed)
        self._create_deck()
    
    def _create_deck(self) -> None:
        """Create all 52 cards."""
        self.cards = [
            Card(suit, rank)
            for suit in Suit
            for rank in Rank
        ]
    
    def shuffle(self) -> None:
        """Shuffle the deck in place."""
        self.rng.shuffle(self.cards)
    
    def deal(self, num_players: int = 4) -> List[List[Card]]:
        """
        Deal all cards evenly to players.
        
        Args:
            num_players: Number of players (default 4).
            
        Returns:
            List of hands, one per player, each sorted.
        """
        if len(self.cards) % num_players != 0:
            raise ValueError(f"Cannot deal {len(self.cards)} cards evenly to {num_players} players")
        
        cards_per_player = len(self.cards) // num_players
        hands = []
        
        for i in range(num_players):
            start = i * cards_per_player
            end = start + cards_per_player
            hand = sort_hand(self.cards[start:end])
            hands.append(hand)
        
        return hands
    
    def reset_and_shuffle(self) -> None:
        """Reset deck to full 52 cards and shuffle."""
        self._create_deck()
        self.shuffle()


def create_shuffled_deck(seed: int = None) -> Deck:
    """Convenience function to create and shuffle a deck."""
    deck = Deck(seed)
    deck.shuffle()
    return deck
