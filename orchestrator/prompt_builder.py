"""Prompt construction for LLM agents."""
from typing import Dict, Any, List


class PromptBuilder:
    """Builds prompts for LLM Hearts players."""
    
    SYSTEM_PROMPT = """You are an expert Hearts card game player. Your goal is to minimize your penalty points.

## Hearts Rules Summary:
- 4 players, each dealt 13 cards
- Player with 2♣ leads the first trick
- You MUST follow the suit led if you have cards of that suit
- If you cannot follow suit, you may play any card
- Hearts cannot be led until a heart has been "broken" (played when someone couldn't follow suit)
- On the first trick, you cannot play penalty cards (hearts or Q♠) unless you have no other choice
- Highest card of the suit led wins the trick
- The trick winner leads the next trick

## Scoring:
- Each heart (♥) = 1 penalty point
- Queen of Spades (Q♠) = 13 penalty points
- "Shooting the Moon": If you take ALL 26 penalty points, you get 0 and everyone else gets 26

## Strategy Tips:
- Generally avoid taking tricks with penalty cards
- Try to void a suit early to dump high hearts or Q♠
- Watch what cards have been played to track remaining threats
- Sometimes taking a few points early is better than risking Q♠ later

You must respond with your reasoning and then a final answer in this EXACT format:

REASONING:
(Your step-by-step analysis of the situation)

FINAL_ANSWER:
(single card code like "QS", "2C", "AH", "10D")"""

    @staticmethod
    def build_prompt(game_view: Dict[str, Any]) -> str:
        """
        Build a prompt for the current player's turn.
        
        Args:
            game_view: Filtered game state for this player.
            
        Returns:
            User prompt string.
        """
        parts = []
        
        # Header
        parts.append(f"## Current Game State (Hand {game_view['hand_index'] + 1}, Trick {game_view['trick_index'] + 1}/13)")
        parts.append("")
        
        # Scores
        score_str = ", ".join(f"P{i}: {s}" for i, s in enumerate(game_view['scores']))
        parts.append(f"**Cumulative Scores:** {score_str}")
        parts.append(f"**You are Player {game_view['player_id']}**")
        parts.append("")
        
        # Hearts status
        hearts_status = "YES - hearts can be led" if game_view['hearts_broken'] else "NO - hearts cannot be led yet"
        parts.append(f"**Hearts Broken:** {hearts_status}")
        parts.append("")
        
        # Player's hand
        hand = game_view['my_hand']
        parts.append(f"**Your Hand ({len(hand)} cards):** {' '.join(hand)}")
        parts.append("")
        
        # Previous tricks this hand
        if game_view['tricks_this_hand']:
            parts.append("**Tricks Played This Hand:**")
            for t in game_view['tricks_this_hand']:
                cards_str = " → ".join(f"P{p}:{c}" for p, c in t['cards'])
                parts.append(f"  Trick {t['trick_index'] + 1}: {cards_str} | Winner: P{t['winner']} ({t['points']} pts)")
            parts.append("")
        
        # Current trick
        if game_view['current_trick']:
            trick_str = " → ".join(f"P{p}:{c}" for p, c in game_view['current_trick'])
            parts.append(f"**Current Trick (led by P{game_view['lead_player']}):** {trick_str}")
        else:
            parts.append(f"**Current Trick:** You are leading this trick")
        parts.append("")
        
        # Legal moves
        legal = game_view['legal_moves']
        parts.append(f"**Legal Moves:** {' '.join(legal)}")
        parts.append("")
        
        # Action request
        parts.append("Choose ONE card from your legal moves. Think step by step about the best play, considering:")
        parts.append("1. Can you avoid winning this trick?")
        parts.append("2. What penalty cards might still be out there?")
        parts.append("3. Should you try to void a suit?")
        parts.append("")
        parts.append("Respond with REASONING: followed by your analysis, then FINAL_ANSWER: followed by your chosen card code.")
        
        return "\n".join(parts)
    
    @staticmethod
    def build_retry_prompt(game_view: Dict[str, Any], invalid_card: str, error: str) -> str:
        """Build a retry prompt when the model's choice was invalid."""
        base_prompt = PromptBuilder.build_prompt(game_view)
        
        retry_notice = f"""
## IMPORTANT: Your previous answer "{invalid_card}" was INVALID.
Error: {error}

You MUST choose a card from your LEGAL MOVES only: {' '.join(game_view['legal_moves'])}

Please try again with a valid card."""
        
        return base_prompt + retry_notice
    
    @staticmethod
    def get_messages(prompt: str) -> List[Dict[str, str]]:
        """Format prompt as chat messages."""
        return [
            {"role": "system", "content": PromptBuilder.SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
