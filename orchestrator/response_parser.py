"""Parse LLM responses to extract card choices."""
import re
from typing import Tuple, Optional, List
from hearts_engine.cards import Card


class ResponseParser:
    """Parse LLM responses to extract card plays."""
    
    # Pattern to find FINAL_ANSWER section
    FINAL_ANSWER_PATTERN = re.compile(
        r'FINAL_ANSWER\s*:\s*\n?\s*([2-9]|10|[JQKA])([CDSH♣♦♠♥])',
        re.IGNORECASE
    )
    
    # Backup patterns for various formats
    CARD_PATTERNS = [
        # Standard format: QS, 10H, etc.
        re.compile(r'\b([2-9]|10|[JQKA])([CDSH])\b', re.IGNORECASE),
        # With symbols: Q♠, 10♥
        re.compile(r'\b([2-9]|10|[JQKA])([♣♦♠♥])\b'),
        # Reversed: ♠Q, ♥10
        re.compile(r'([♣♦♠♥])([2-9]|10|[JQKA])\b'),
    ]
    
    SUIT_NORMALIZE = {
        '♣': 'C', '♦': 'D', '♠': 'S', '♥': 'H',
        'c': 'C', 'd': 'D', 's': 'S', 'h': 'H',
        'C': 'C', 'D': 'D', 'S': 'S', 'H': 'H'
    }
    
    @classmethod
    def parse(cls, response: str, legal_moves: List[str]) -> Tuple[Optional[Card], str, Optional[str]]:
        """
        Parse LLM response to extract chosen card.
        
        Args:
            response: Raw LLM response text.
            legal_moves: List of legal card codes (e.g., ['QS', '2C']).
            
        Returns:
            Tuple of (card, reasoning, error)
            - card: Parsed Card object or None if failed
            - reasoning: Extracted reasoning text
            - error: Error message if parsing failed
        """
        if not response:
            return None, "", "Empty response"
        
        # Extract reasoning (everything before FINAL_ANSWER or full response)
        reasoning = cls._extract_reasoning(response)
        
        # Try to find FINAL_ANSWER first
        match = cls.FINAL_ANSWER_PATTERN.search(response)
        if match:
            card_code = cls._normalize_card(match.group(1), match.group(2))
            card, error = cls._validate_and_create(card_code, legal_moves)
            if card:
                return card, reasoning, None
            # Continue to try other patterns if FINAL_ANSWER was invalid
        
        # Try backup patterns - search for any card mention
        for pattern in cls.CARD_PATTERNS:
            matches = pattern.findall(response)
            # Check matches in reverse order (later mentions more likely to be final answer)
            for match in reversed(matches):
                if len(match) == 2:
                    # Determine which group is rank vs suit
                    if match[0] in cls.SUIT_NORMALIZE:
                        suit, rank = match
                    else:
                        rank, suit = match
                    card_code = cls._normalize_card(rank, suit)
                    card, error = cls._validate_and_create(card_code, legal_moves)
                    if card:
                        return card, reasoning, None
        
        # Try to find any legal move mentioned in the response
        response_upper = response.upper()
        for legal in legal_moves:
            if legal.upper() in response_upper:
                try:
                    card = Card.from_code(legal)
                    return card, reasoning, None
                except ValueError:
                    continue
        
        return None, reasoning, f"Could not parse valid card from response"
    
    @classmethod
    def _extract_reasoning(cls, response: str) -> str:
        """Extract reasoning section from response."""
        # Look for explicit REASONING section
        reasoning_match = re.search(
            r'REASONING\s*:\s*\n?(.*?)(?=FINAL_ANSWER|$)',
            response,
            re.IGNORECASE | re.DOTALL
        )
        if reasoning_match:
            return reasoning_match.group(1).strip()
        
        # If no explicit section, return everything before FINAL_ANSWER
        final_pos = response.upper().find('FINAL_ANSWER')
        if final_pos > 0:
            return response[:final_pos].strip()
        
        return response.strip()
    
    @classmethod
    def _normalize_card(cls, rank: str, suit: str) -> str:
        """Normalize card code to standard format (e.g., 'QS')."""
        rank = rank.upper()
        suit = cls.SUIT_NORMALIZE.get(suit, suit.upper())
        return f"{rank}{suit}"
    
    @classmethod
    def _validate_and_create(cls, card_code: str, legal_moves: List[str]) -> Tuple[Optional[Card], Optional[str]]:
        """Validate card code and create Card object."""
        # Normalize legal moves for comparison
        legal_upper = [m.upper() for m in legal_moves]
        
        if card_code.upper() not in legal_upper:
            return None, f"Card {card_code} not in legal moves: {legal_moves}"
        
        try:
            card = Card.from_code(card_code)
            return card, None
        except ValueError as e:
            return None, str(e)
