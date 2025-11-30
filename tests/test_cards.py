"""Tests for card representations."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hearts_engine.cards import Card, Suit, Rank, TWO_OF_CLUBS, QUEEN_OF_SPADES, sort_hand


def test_card_creation():
    """Test basic card creation."""
    card = Card(Suit.HEARTS, Rank.ACE)
    assert card.suit == Suit.HEARTS
    assert card.rank == Rank.ACE
    assert str(card) == "A♥"
    assert card.code == "AH"


def test_card_from_code():
    """Test parsing cards from string codes."""
    test_cases = [
        ("2C", Suit.CLUBS, Rank.TWO),
        ("10H", Suit.HEARTS, Rank.TEN),
        ("QS", Suit.SPADES, Rank.QUEEN),
        ("AD", Suit.DIAMONDS, Rank.ACE),
        ("jh", Suit.HEARTS, Rank.JACK),  # lowercase
    ]
    
    for code, expected_suit, expected_rank in test_cases:
        card = Card.from_code(code)
        assert card.suit == expected_suit, f"Failed for {code}"
        assert card.rank == expected_rank, f"Failed for {code}"


def test_penalty_points():
    """Test penalty point calculation."""
    assert Card(Suit.HEARTS, Rank.TWO).penalty_points() == 1
    assert Card(Suit.HEARTS, Rank.ACE).penalty_points() == 1
    assert QUEEN_OF_SPADES.penalty_points() == 13
    assert Card(Suit.CLUBS, Rank.ACE).penalty_points() == 0
    assert Card(Suit.DIAMONDS, Rank.KING).penalty_points() == 0
    assert Card(Suit.SPADES, Rank.KING).penalty_points() == 0


def test_special_cards():
    """Test special card identification."""
    assert TWO_OF_CLUBS.is_two_of_clubs()
    assert QUEEN_OF_SPADES.is_queen_of_spades()
    assert Card(Suit.HEARTS, Rank.FIVE).is_heart()
    assert not Card(Suit.SPADES, Rank.FIVE).is_heart()


def test_sort_hand():
    """Test hand sorting."""
    cards = [
        Card(Suit.HEARTS, Rank.ACE),
        Card(Suit.CLUBS, Rank.TWO),
        Card(Suit.SPADES, Rank.QUEEN),
        Card(Suit.CLUBS, Rank.ACE),
        Card(Suit.DIAMONDS, Rank.FIVE),
    ]
    
    sorted_cards = sort_hand(cards)
    
    # Should be sorted by suit (C, D, S, H), then rank
    assert sorted_cards[0] == Card(Suit.CLUBS, Rank.TWO)
    assert sorted_cards[1] == Card(Suit.CLUBS, Rank.ACE)
    assert sorted_cards[2] == Card(Suit.DIAMONDS, Rank.FIVE)
    assert sorted_cards[3] == Card(Suit.SPADES, Rank.QUEEN)
    assert sorted_cards[4] == Card(Suit.HEARTS, Rank.ACE)


if __name__ == '__main__':
    test_card_creation()
    test_card_from_code()
    test_penalty_points()
    test_special_cards()
    test_sort_hand()
    print("All card tests passed!")
