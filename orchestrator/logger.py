"""Logging utilities for game traces."""
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class MoveLog:
    """Log entry for a single move/decision."""
    timestamp: str
    game_id: str
    hand_index: int
    trick_index: int
    player_id: int
    player_name: str
    player_model: str
    prompt: str
    raw_response: str
    reasoning: str
    chosen_card: str
    legal_moves: list
    was_valid: bool
    error: Optional[str]
    retry_count: int


class GameLogger:
    """Logger for game traces and reasoning."""
    
    def __init__(self, log_dir: str = "logs", game_id: str = None):
        """
        Initialize logger.
        
        Args:
            log_dir: Directory for log files.
            game_id: Unique game identifier. Auto-generated if None.
        """
        self.log_dir = log_dir
        self.game_id = game_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = os.path.join(log_dir, f"hearts_game_{self.game_id}.jsonl")
        
        # Ensure log directory exists
        os.makedirs(log_dir, exist_ok=True)
        
        # In-memory log for web UI access
        self.move_logs: list = []
    
    def log_move(
        self,
        hand_index: int,
        trick_index: int,
        player_id: int,
        player_name: str,
        player_model: str,
        prompt: str,
        raw_response: str,
        reasoning: str,
        chosen_card: str,
        legal_moves: list,
        was_valid: bool = True,
        error: str = None,
        retry_count: int = 0
    ) -> MoveLog:
        """Log a move/decision."""
        log_entry = MoveLog(
            timestamp=datetime.now().isoformat(),
            game_id=self.game_id,
            hand_index=hand_index,
            trick_index=trick_index,
            player_id=player_id,
            player_name=player_name,
            player_model=player_model,
            prompt=prompt,
            raw_response=raw_response,
            reasoning=reasoning,
            chosen_card=chosen_card,
            legal_moves=legal_moves,
            was_valid=was_valid,
            error=error,
            retry_count=retry_count
        )
        
        # Store in memory
        self.move_logs.append(log_entry)
        
        # Write to file
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(asdict(log_entry)) + '\n')
        
        return log_entry
    
    def log_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Log a general event (hand start, trick end, etc.)."""
        event = {
            'timestamp': datetime.now().isoformat(),
            'game_id': self.game_id,
            'event_type': event_type,
            **data
        }
        
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(event) + '\n')
    
    def get_logs_for_hand(self, hand_index: int) -> list:
        """Get all move logs for a specific hand."""
        return [log for log in self.move_logs if log.hand_index == hand_index]
    
    def get_logs_for_trick(self, hand_index: int, trick_index: int) -> list:
        """Get all move logs for a specific trick."""
        return [
            log for log in self.move_logs 
            if log.hand_index == hand_index and log.trick_index == trick_index
        ]
    
    def get_player_logs(self, player_id: int) -> list:
        """Get all move logs for a specific player."""
        return [log for log in self.move_logs if log.player_id == player_id]


def load_game_log(log_file: str) -> list:
    """Load all entries from a game log file."""
    entries = []
    with open(log_file, 'r') as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))
    return entries
