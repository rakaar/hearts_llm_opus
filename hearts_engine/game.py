"""Hearts game state machine and game management."""
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any
from enum import Enum
import copy

from .cards import Card, Suit, sort_hand, TWO_OF_CLUBS
from .deck import Deck, create_shuffled_deck
from .rules import Rules, validate_move


class GamePhase(Enum):
    """Current phase of the game."""
    WAITING_TO_START = "waiting_to_start"
    PLAYING = "playing"
    HAND_COMPLETE = "hand_complete"
    GAME_OVER = "game_over"


@dataclass
class TrickResult:
    """Result of a completed trick."""
    trick_index: int
    cards: List[Tuple[int, Card]]  # (player_id, card) in play order
    winner: int
    points: int


@dataclass
class HandResult:
    """Result of a completed hand."""
    hand_index: int
    tricks: List[TrickResult]
    hand_scores: List[int]  # Points earned this hand per player
    shot_the_moon: Optional[int]  # Player ID if someone shot the moon, else None


@dataclass
class GameState:
    """
    Complete game state for Hearts.
    
    This is the authoritative state maintained by the orchestrator.
    Only filtered views should be sent to LLM players.
    """
    # Game configuration
    num_players: int = 4
    target_score: int = 100  # Game ends when someone reaches this
    
    # Current state
    phase: GamePhase = GamePhase.WAITING_TO_START
    hand_index: int = 0
    trick_index: int = 0
    
    # Cards
    hands: List[List[Card]] = field(default_factory=list)  # Current hands per player
    current_trick: List[Tuple[int, Card]] = field(default_factory=list)
    
    # Tracking
    current_player: int = 0  # Whose turn it is
    lead_player: int = 0  # Who led this trick
    hearts_broken: bool = False
    
    # History
    tricks_this_hand: List[TrickResult] = field(default_factory=list)
    hand_results: List[HandResult] = field(default_factory=list)
    
    # Scores
    scores: List[int] = field(default_factory=list)  # Cumulative scores
    
    def __post_init__(self):
        if not self.scores:
            self.scores = [0] * self.num_players


class HeartsGame:
    """
    Hearts game controller.
    
    Manages game flow, validates moves, and tracks state.
    """
    
    def __init__(self, num_players: int = 4, target_score: int = 100, seed: int = None):
        """
        Initialize a new Hearts game.
        
        Args:
            num_players: Number of players (default 4).
            target_score: Score at which game ends (default 100).
            seed: Random seed for reproducibility.
        """
        self.state = GameState(num_players=num_players, target_score=target_score)
        self.deck = Deck(seed)
        self.seed = seed
    
    def start_new_hand(self) -> None:
        """Deal cards and start a new hand."""
        # Reset hand state
        self.state.trick_index = 0
        self.state.current_trick = []
        self.state.tricks_this_hand = []
        self.state.hearts_broken = False
        
        # Shuffle and deal
        self.deck.reset_and_shuffle()
        self.state.hands = self.deck.deal(self.state.num_players)
        
        # Find 2♣ holder - they lead first
        self.state.lead_player = Rules.find_two_of_clubs_holder(self.state.hands)
        self.state.current_player = self.state.lead_player
        
        self.state.phase = GamePhase.PLAYING
    
    def get_legal_moves(self, player: int) -> List[Card]:
        """Get legal moves for a player."""
        if player != self.state.current_player:
            return []
        
        return Rules.get_legal_moves(
            hand=self.state.hands[player],
            current_trick=self.state.current_trick,
            hearts_broken=self.state.hearts_broken,
            is_first_trick=(self.state.trick_index == 0)
        )
    
    def play_card(self, player: int, card: Card) -> Tuple[bool, str, Optional[TrickResult]]:
        """
        Play a card for a player.
        
        Args:
            player: Player ID (0-3).
            card: Card to play.
            
        Returns:
            (success, error_message, trick_result if trick complete)
        """
        if self.state.phase != GamePhase.PLAYING:
            return False, f"Game not in playing phase: {self.state.phase}", None
        
        if player != self.state.current_player:
            return False, f"Not player {player}'s turn, expecting {self.state.current_player}", None
        
        # Validate move
        is_valid, error = validate_move(
            card=card,
            hand=self.state.hands[player],
            current_trick=self.state.current_trick,
            hearts_broken=self.state.hearts_broken,
            is_first_trick=(self.state.trick_index == 0)
        )
        
        if not is_valid:
            return False, error, None
        
        # Play the card
        self.state.hands[player].remove(card)
        self.state.current_trick.append((player, card))
        
        # Check if hearts broken
        if card.is_heart() and not self.state.hearts_broken:
            self.state.hearts_broken = True
        
        # Check if trick complete
        trick_result = None
        if len(self.state.current_trick) == self.state.num_players:
            trick_result = self._complete_trick()
        else:
            # Move to next player
            self.state.current_player = (self.state.current_player + 1) % self.state.num_players
        
        return True, "", trick_result
    
    def _complete_trick(self) -> TrickResult:
        """Complete current trick and set up next."""
        winner = Rules.determine_trick_winner(self.state.current_trick)
        points = Rules.calculate_trick_points(self.state.current_trick)
        
        result = TrickResult(
            trick_index=self.state.trick_index,
            cards=list(self.state.current_trick),
            winner=winner,
            points=points
        )
        self.state.tricks_this_hand.append(result)
        
        # Check if hand is complete (13 tricks)
        if len(self.state.tricks_this_hand) == 13:
            self._complete_hand()
        else:
            # Set up next trick
            self.state.trick_index += 1
            self.state.current_trick = []
            self.state.lead_player = winner
            self.state.current_player = winner
        
        return result
    
    def _complete_hand(self) -> None:
        """Complete current hand and calculate scores."""
        # Calculate hand scores
        all_tricks = [t.cards for t in self.state.tricks_this_hand]
        hand_scores = Rules.calculate_hand_scores(all_tricks, self.state.num_players)
        
        # Check for shoot the moon
        shot_the_moon = None
        for i, score in enumerate(hand_scores):
            if score == 0 and sum(hand_scores) == 26 * (self.state.num_players - 1):
                # This player shot the moon (others got 26 each)
                shot_the_moon = i
                break
        
        # Record hand result
        result = HandResult(
            hand_index=self.state.hand_index,
            tricks=list(self.state.tricks_this_hand),
            hand_scores=hand_scores,
            shot_the_moon=shot_the_moon
        )
        self.state.hand_results.append(result)
        
        # Update cumulative scores
        for i in range(self.state.num_players):
            self.state.scores[i] += hand_scores[i]
        
        # Check if game over
        if max(self.state.scores) >= self.state.target_score:
            self.state.phase = GamePhase.GAME_OVER
        else:
            self.state.phase = GamePhase.HAND_COMPLETE
            self.state.hand_index += 1
    
    def get_player_view(self, player: int) -> Dict[str, Any]:
        """
        Get a filtered view of game state for a specific player.
        
        This ensures hidden information is not leaked.
        Only includes:
        - Player's own hand
        - Current trick
        - History of completed tricks
        - Scores
        - Game phase info
        """
        return {
            'player_id': player,
            'phase': self.state.phase.value,
            'hand_index': self.state.hand_index,
            'trick_index': self.state.trick_index,
            'my_hand': [c.code for c in self.state.hands[player]] if player < len(self.state.hands) else [],
            'current_trick': [(p, c.code) for p, c in self.state.current_trick],
            'lead_player': self.state.lead_player,
            'current_player': self.state.current_player,
            'hearts_broken': self.state.hearts_broken,
            'is_first_trick': self.state.trick_index == 0,
            'tricks_this_hand': [
                {
                    'trick_index': t.trick_index,
                    'cards': [(p, c.code) for p, c in t.cards],
                    'winner': t.winner,
                    'points': t.points
                }
                for t in self.state.tricks_this_hand
            ],
            'scores': list(self.state.scores),
            'legal_moves': [c.code for c in self.get_legal_moves(player)],
            'num_players': self.state.num_players
        }
    
    def get_full_state(self) -> Dict[str, Any]:
        """Get complete game state (for visualization/logging)."""
        return {
            'phase': self.state.phase.value,
            'hand_index': self.state.hand_index,
            'trick_index': self.state.trick_index,
            'hands': [[c.code for c in hand] for hand in self.state.hands],
            'current_trick': [(p, c.code) for p, c in self.state.current_trick],
            'lead_player': self.state.lead_player,
            'current_player': self.state.current_player,
            'hearts_broken': self.state.hearts_broken,
            'tricks_this_hand': [
                {
                    'trick_index': t.trick_index,
                    'cards': [(p, c.code) for p, c in t.cards],
                    'winner': t.winner,
                    'points': t.points
                }
                for t in self.state.tricks_this_hand
            ],
            'hand_results': [
                {
                    'hand_index': hr.hand_index,
                    'hand_scores': hr.hand_scores,
                    'shot_the_moon': hr.shot_the_moon
                }
                for hr in self.state.hand_results
            ],
            'scores': list(self.state.scores),
            'num_players': self.state.num_players,
            'target_score': self.state.target_score
        }
    
    def is_game_over(self) -> bool:
        return self.state.phase == GamePhase.GAME_OVER
    
    def is_hand_complete(self) -> bool:
        return self.state.phase == GamePhase.HAND_COMPLETE
    
    def get_winner(self) -> Optional[int]:
        """Get winner (player with lowest score) if game is over."""
        if not self.is_game_over():
            return None
        return self.state.scores.index(min(self.state.scores))
