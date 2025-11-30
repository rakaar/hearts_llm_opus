"""Hearts game rules: legal moves, trick winner, scoring."""
from typing import List, Tuple, Optional
from .cards import Card, Suit, Rank, TWO_OF_CLUBS, QUEEN_OF_SPADES


class Rules:
    """
    Hearts rules implementation based on standard rules:
    https://en.wikipedia.org/wiki/Hearts_(card_game)
    
    Key rules:
    - 2♣ leads the first trick of each hand.
    - Must follow suit if possible.
    - Hearts cannot be led until broken (a heart has been played).
    - On the first trick, no penalty cards (hearts or Q♠) may be played 
      unless the player has no other choice.
    - Shooting the moon: if one player takes all 26 penalty points,
      they score 0 and all others score 26.
    """
    
    @staticmethod
    def get_legal_moves(
        hand: List[Card],
        current_trick: List[Tuple[int, Card]],  # [(player_id, card), ...]
        hearts_broken: bool,
        is_first_trick: bool
    ) -> List[Card]:
        """
        Determine legal cards that can be played from hand.
        
        Args:
            hand: Player's current hand.
            current_trick: Cards already played this trick as (player_id, card) pairs.
            hearts_broken: Whether hearts have been broken this hand.
            is_first_trick: Whether this is the first trick of the hand.
            
        Returns:
            List of legal cards to play.
        """
        if not hand:
            return []
        
        # First card of first trick must be 2♣
        if is_first_trick and not current_trick:
            if TWO_OF_CLUBS in hand:
                return [TWO_OF_CLUBS]
            # Shouldn't happen in valid game, but handle gracefully
            return list(hand)
        
        # If leading (no cards played yet this trick)
        if not current_trick:
            return Rules._get_legal_leads(hand, hearts_broken)
        
        # Following: must follow suit if possible
        lead_suit = current_trick[0][1].suit
        same_suit = [c for c in hand if c.suit == lead_suit]
        
        if same_suit:
            return same_suit
        
        # Can't follow suit - play anything, with first-trick restrictions
        if is_first_trick:
            # On first trick, can't play hearts or Q♠ unless no choice
            non_penalty = [c for c in hand if not c.is_heart() and not c.is_queen_of_spades()]
            if non_penalty:
                return non_penalty
        
        # Any card is legal
        return list(hand)
    
    @staticmethod
    def _get_legal_leads(hand: List[Card], hearts_broken: bool) -> List[Card]:
        """Get legal cards for leading a trick."""
        if hearts_broken:
            return list(hand)
        
        # Hearts not broken: can't lead hearts unless only hearts remain
        non_hearts = [c for c in hand if not c.is_heart()]
        if non_hearts:
            return non_hearts
        
        # Only hearts left, must lead one
        return list(hand)
    
    @staticmethod
    def determine_trick_winner(trick: List[Tuple[int, Card]]) -> int:
        """
        Determine winner of a completed trick.
        
        Args:
            trick: List of (player_id, card) in play order.
            
        Returns:
            player_id of the winner.
        """
        if not trick:
            raise ValueError("Cannot determine winner of empty trick")
        
        lead_suit = trick[0][1].suit
        winner_id = trick[0][0]
        winner_rank = trick[0][1].rank
        
        for player_id, card in trick[1:]:
            # Only cards of lead suit can win
            if card.suit == lead_suit and card.rank > winner_rank:
                winner_id = player_id
                winner_rank = card.rank
        
        return winner_id
    
    @staticmethod
    def calculate_trick_points(trick: List[Tuple[int, Card]]) -> int:
        """Calculate penalty points in a trick."""
        return sum(card.penalty_points() for _, card in trick)
    
    @staticmethod
    def calculate_hand_scores(tricks_won: List[List[Tuple[int, Card]]], num_players: int = 4) -> List[int]:
        """
        Calculate scores for a completed hand.
        
        Handles shooting the moon: if one player has all 26 points,
        they get 0 and everyone else gets 26.
        
        Args:
            tricks_won: List of tricks, each is list of (player_id, card).
                       Indexed by the player who won that trick.
            num_players: Number of players.
            
        Returns:
            List of scores, one per player.
        """
        # First, count raw points for each player
        points = [0] * num_players
        
        # Group tricks by winner and sum their points
        for trick in tricks_won:
            winner = Rules.determine_trick_winner(trick)
            trick_points = Rules.calculate_trick_points(trick)
            points[winner] += trick_points
        
        # Check for shooting the moon
        for i, p in enumerate(points):
            if p == 26:
                # Player shot the moon!
                return [26 if j != i else 0 for j in range(num_players)]
        
        return points
    
    @staticmethod
    def is_card_penalty(card: Card) -> bool:
        """Check if a card carries penalty points."""
        return card.is_heart() or card.is_queen_of_spades()
    
    @staticmethod
    def find_two_of_clubs_holder(hands: List[List[Card]]) -> int:
        """Find which player holds the 2♣ (leads first trick)."""
        for i, hand in enumerate(hands):
            if TWO_OF_CLUBS in hand:
                return i
        raise ValueError("2♣ not found in any hand")


def validate_move(
    card: Card,
    hand: List[Card],
    current_trick: List[Tuple[int, Card]],
    hearts_broken: bool,
    is_first_trick: bool
) -> Tuple[bool, str]:
    """
    Validate if a move is legal.
    
    Returns:
        (is_valid, error_message)
    """
    if card not in hand:
        return False, f"Card {card} not in hand"
    
    legal_moves = Rules.get_legal_moves(hand, current_trick, hearts_broken, is_first_trick)
    
    if card not in legal_moves:
        return False, f"Card {card} is not a legal play. Legal moves: {[str(c) for c in legal_moves]}"
    
    return True, ""
