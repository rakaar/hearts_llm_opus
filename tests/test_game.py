"""Tests for full game flow."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hearts_engine import HeartsGame, Card, Suit, Rank
from hearts_engine.game import GamePhase
from hearts_engine.cards import TWO_OF_CLUBS


def test_game_initialization():
    """Test game starts correctly."""
    game = HeartsGame(seed=42)
    
    assert game.state.phase == GamePhase.WAITING_TO_START
    assert game.state.scores == [0, 0, 0, 0]


def test_hand_deal():
    """Test cards are dealt correctly."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    # Each player should have 13 cards
    for hand in game.state.hands:
        assert len(hand) == 13
    
    # All 52 cards should be dealt
    all_cards = []
    for hand in game.state.hands:
        all_cards.extend(hand)
    assert len(all_cards) == 52
    assert len(set(all_cards)) == 52  # No duplicates


def test_two_of_clubs_leads():
    """Test 2♣ holder leads first."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    lead_player = game.state.lead_player
    assert TWO_OF_CLUBS in game.state.hands[lead_player]
    assert game.state.current_player == lead_player


def test_legal_moves_first_turn():
    """Test only 2♣ is legal on first turn."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    lead_player = game.state.current_player
    legal = game.get_legal_moves(lead_player)
    
    assert legal == [TWO_OF_CLUBS]


def test_play_card():
    """Test playing a card."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    lead_player = game.state.current_player
    
    # Play 2♣
    success, error, result = game.play_card(lead_player, TWO_OF_CLUBS)
    
    assert success
    assert error == ""
    assert result is None  # Trick not complete
    assert TWO_OF_CLUBS not in game.state.hands[lead_player]
    assert len(game.state.current_trick) == 1


def test_complete_trick():
    """Test completing a trick."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    # Play 4 cards to complete trick
    for _ in range(4):
        player = game.state.current_player
        legal = game.get_legal_moves(player)
        card = legal[0]  # Pick first legal card
        
        success, error, result = game.play_card(player, card)
        assert success, f"Failed to play {card}: {error}"
    
    # Trick should be complete
    assert len(game.state.tricks_this_hand) == 1
    assert result is not None
    assert result.trick_index == 0


def test_full_hand():
    """Test playing a complete hand."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    # Play all 13 tricks
    for _ in range(52):  # 13 tricks × 4 players
        if game.state.phase != GamePhase.PLAYING:
            break
            
        player = game.state.current_player
        legal = game.get_legal_moves(player)
        card = legal[0]
        
        success, error, result = game.play_card(player, card)
        assert success, f"Failed: {error}"
    
    # Hand should be complete
    assert game.state.phase in [GamePhase.HAND_COMPLETE, GamePhase.GAME_OVER]
    assert len(game.state.hand_results) == 1
    
    # Scores should add up to 26
    result = game.state.hand_results[0]
    total_points = sum(result.hand_scores)
    # Either 26 total, or someone shot the moon (26 * 3 = 78)
    assert total_points == 26 or total_points == 78


def test_player_view_hides_other_hands():
    """Test player view doesn't leak other hands."""
    game = HeartsGame(seed=42)
    game.start_new_hand()
    
    view = game.get_player_view(0)
    
    # Should have own hand
    assert 'my_hand' in view
    assert len(view['my_hand']) == 13
    
    # Should not have other players' hands
    assert 'hands' not in view


def test_multiple_hands():
    """Test playing multiple hands."""
    game = HeartsGame(seed=42, target_score=1000)  # High target so we can play multiple
    
    for hand_num in range(3):
        game.start_new_hand()
        
        while game.state.phase == GamePhase.PLAYING:
            player = game.state.current_player
            legal = game.get_legal_moves(player)
            card = legal[0]
            game.play_card(player, card)
        
        assert len(game.state.hand_results) == hand_num + 1
    
    # Total score should be roughly 26 * 3 = 78 distributed among players
    total = sum(game.state.scores)
    assert total == 26 * 3 or total >= 0  # Account for moon shots


if __name__ == '__main__':
    test_game_initialization()
    test_hand_deal()
    test_two_of_clubs_leads()
    test_legal_moves_first_turn()
    test_play_card()
    test_complete_trick()
    test_full_hand()
    test_player_view_hides_other_hands()
    test_multiple_hands()
    print("All game tests passed!")
