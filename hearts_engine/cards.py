"""Card representations for Hearts game."""
from enum import IntEnum
from dataclasses import dataclass
from typing import List


class Suit(IntEnum):
    """Card suits ordered for display: Clubs, Diamonds, Spades, Hearts."""
    CLUBS = 0
    DIAMONDS = 1
    SPADES = 2
    HEARTS = 3
    
    def __str__(self) -> str:
        symbols = {0: '♣', 1: '♦', 2: '♠', 3: '♥'}
        return symbols[self.value]
    
    @property
    def letter(self) -> str:
        """Single letter representation: C, D, S, H."""
        return ['C', 'D', 'S', 'H'][self.value]


class Rank(IntEnum):
    """Card ranks: 2-10, J=11, Q=12, K=13, A=14."""
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14
    
    def __str__(self) -> str:
        if self.value <= 10:
            return str(self.value)
        return {11: 'J', 12: 'Q', 13: 'K', 14: 'A'}[self.value]


@dataclass(frozen=True, order=True)
class Card:
    """
    Immutable card with suit and rank.
    Ordered by suit first, then rank (for sorting hands).
    """
    suit: Suit
    rank: Rank
    
    def __str__(self) -> str:
        """Human-readable: e.g., 'Q♠' or '2♣'."""
        return f"{self.rank}{self.suit}"
    
    def __repr__(self) -> str:
        return f"Card({self.rank}{self.suit})"
    
    @property
    def code(self) -> str:
        """Machine-readable code: e.g., 'QS', '2C', 'AH'."""
        return f"{self.rank}{self.suit.letter}"
    
    @classmethod
    def from_code(cls, code: str) -> 'Card':
        """
        Parse a card from code like 'QS', '2C', '10H', 'AH'.
        Also accepts lowercase and various formats.
        """
        code = code.strip().upper()
        
        # Handle suit (last character)
        suit_map = {'C': Suit.CLUBS, 'D': Suit.DIAMONDS, 'S': Suit.SPADES, 'H': Suit.HEARTS}
        suit_char = code[-1]
        if suit_char not in suit_map:
            raise ValueError(f"Invalid suit character: {suit_char}")
        suit = suit_map[suit_char]
        
        # Handle rank (everything before suit)
        rank_str = code[:-1]
        rank_map = {
            '2': Rank.TWO, '3': Rank.THREE, '4': Rank.FOUR, '5': Rank.FIVE,
            '6': Rank.SIX, '7': Rank.SEVEN, '8': Rank.EIGHT, '9': Rank.NINE,
            '10': Rank.TEN, 'J': Rank.JACK, 'Q': Rank.QUEEN, 'K': Rank.KING, 'A': Rank.ACE
        }
        if rank_str not in rank_map:
            raise ValueError(f"Invalid rank: {rank_str}")
        rank = rank_map[rank_str]
        
        return cls(suit=suit, rank=rank)
    
    def is_heart(self) -> bool:
        return self.suit == Suit.HEARTS
    
    def is_queen_of_spades(self) -> bool:
        return self.suit == Suit.SPADES and self.rank == Rank.QUEEN
    
    def is_two_of_clubs(self) -> bool:
        return self.suit == Suit.CLUBS and self.rank == Rank.TWO
    
    def penalty_points(self) -> int:
        """Return penalty points for this card: Hearts=1, QS=13, else 0."""
        if self.is_heart():
            return 1
        if self.is_queen_of_spades():
            return 13
        return 0


# Convenience constants
TWO_OF_CLUBS = Card(Suit.CLUBS, Rank.TWO)
QUEEN_OF_SPADES = Card(Suit.SPADES, Rank.QUEEN)


def sort_hand(cards: List[Card]) -> List[Card]:
    """Sort cards by suit (C, D, S, H), then by rank within suit."""
    return sorted(cards, key=lambda c: (c.suit, c.rank))
