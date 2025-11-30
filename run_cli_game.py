#!/usr/bin/env python3
"""
Hearts LLM Game - Terminal Prototype

This script runs a Hearts game between 4 LLM players.

Setup:
    1. Create virtual environment:
       python3 -m venv .venv
       source .venv/bin/activate

    2. Install dependencies:
       pip install -r requirements.txt

    3. Set API key:
       export OPENROUTER_API_KEY="your-key-here"
       
       Or create a .env file with:
       OPENROUTER_API_KEY=your-key-here

    4. Run the game:
       python run_cli_game.py

Options:
    --hands N      : Number of hands to play (default: 3)
    --random       : Use random agents instead of LLMs (for testing)
    --seed N       : Random seed for reproducibility
    --target-score : Score to end game (default: 100, use 0 for fixed hands)
"""

import argparse
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from hearts_engine import HeartsGame, Card
from hearts_engine.game import GamePhase
from agents import RandomAgent, LLMAgent
from orchestrator import OpenRouterClient, GameLogger


def create_llm_agents(client: OpenRouterClient) -> list:
    """Create 4 LLM agents with different models."""
    models = [
        ('kimi', 'Kimi-K2'),
        ('qwen', 'Qwen-QwQ'),
        ('glm', 'GLM-Z1'),
        ('deepseek', 'DeepSeek-R1')
    ]
    
    agents = []
    for i, (model, name) in enumerate(models):
        agent = LLMAgent(
            player_id=i,
            model=model,
            client=client,
            name=name,
            temperature=0.7
        )
        agents.append(agent)
    
    return agents


def create_random_agents(seed: int = None) -> list:
    """Create 4 random agents for testing."""
    import random
    rng = random.Random(seed)
    
    names = ['Alice', 'Bob', 'Carol', 'Dave']
    return [
        RandomAgent(i, name, seed=rng.randint(0, 1000000))
        for i, name in enumerate(names)
    ]


def print_hand_header(hand_num: int, game: HeartsGame):
    """Print header for a new hand."""
    print("\n" + "=" * 60)
    print(f"  HAND {hand_num + 1}")
    print("=" * 60)
    scores = ", ".join(f"P{i}: {s}" for i, s in enumerate(game.state.scores))
    print(f"  Scores: {scores}")
    print()


def print_trick_header(trick_num: int, lead_player: int):
    """Print header for a new trick."""
    print(f"\n--- Trick {trick_num + 1}/13 (P{lead_player} leads) ---")


def print_play(player_id: int, agent_name: str, card: Card, is_lead: bool):
    """Print a card play."""
    lead_marker = " [LEAD]" if is_lead else ""
    print(f"  P{player_id} ({agent_name}): {card}{lead_marker}")


def print_trick_result(winner: int, points: int, agents: list):
    """Print trick result."""
    print(f"  → Winner: P{winner} ({agents[winner].name}) | Points: {points}")


def print_hand_result(game: HeartsGame, agents: list):
    """Print hand result."""
    result = game.state.hand_results[-1]
    print("\n" + "-" * 40)
    print("  Hand Complete!")
    
    if result.shot_the_moon is not None:
        print(f"  🌙 P{result.shot_the_moon} ({agents[result.shot_the_moon].name}) SHOT THE MOON!")
    
    print("  Hand scores:", end=" ")
    print(", ".join(f"P{i}: +{s}" for i, s in enumerate(result.hand_scores)))
    
    print("  Total scores:", end=" ")
    print(", ".join(f"P{i}: {s}" for i, s in enumerate(game.state.scores)))


def print_game_over(game: HeartsGame, agents: list):
    """Print final game results."""
    print("\n" + "=" * 60)
    print("  GAME OVER")
    print("=" * 60)
    
    # Sort players by score (ascending - lowest wins)
    rankings = sorted(range(4), key=lambda i: game.state.scores[i])
    
    print("\n  Final Rankings:")
    for rank, player_id in enumerate(rankings, 1):
        medal = ["🥇", "🥈", "🥉", "  "][rank - 1]
        print(f"  {medal} {rank}. P{player_id} ({agents[player_id].name}): {game.state.scores[player_id]} pts")
    
    winner = rankings[0]
    print(f"\n  Winner: {agents[winner].name}!")


def run_game(
    num_hands: int = 3,
    use_random: bool = False,
    seed: int = None,
    target_score: int = 0
):
    """
    Run a Hearts game.
    
    Args:
        num_hands: Number of hands to play (if target_score is 0).
        use_random: Use random agents instead of LLMs.
        seed: Random seed for reproducibility.
        target_score: Score to end game (0 = play fixed number of hands).
    """
    print("\n" + "=" * 60)
    print("  HEARTS LLM EXPERIMENT")
    print("=" * 60)
    
    # Initialize game
    effective_target = target_score if target_score > 0 else 10000  # High number for fixed hands
    game = HeartsGame(num_players=4, target_score=effective_target, seed=seed)
    
    # Initialize agents
    if use_random:
        print("  Mode: Random Agents (testing)")
        agents = create_random_agents(seed)
    else:
        print("  Mode: LLM Agents")
        try:
            client = OpenRouterClient()
            agents = create_llm_agents(client)
        except ValueError as e:
            print(f"\n  ERROR: {e}")
            print("  Please set OPENROUTER_API_KEY environment variable.")
            sys.exit(1)
    
    # Initialize logger
    logger = GameLogger()
    print(f"  Game ID: {logger.game_id}")
    print(f"  Log file: {logger.log_file}")
    
    print("\n  Players:")
    for agent in agents:
        model_info = f" ({agent.model_name})" if hasattr(agent, 'model_name') else ""
        print(f"    P{agent.player_id}: {agent.name}{model_info}")
    
    # Play hands
    hands_played = 0
    
    while hands_played < num_hands and not game.is_game_over():
        # Start new hand
        game.start_new_hand()
        print_hand_header(hands_played, game)
        
        logger.log_event('hand_start', {
            'hand_index': hands_played,
            'hands': [[c.code for c in h] for h in game.state.hands]
        })
        
        # Play all tricks in this hand
        while game.state.phase == GamePhase.PLAYING:
            trick_start = len(game.state.current_trick) == 0
            
            if trick_start:
                print_trick_header(game.state.trick_index, game.state.lead_player)
            
            # Get current player
            current_player = game.state.current_player
            agent = agents[current_player]
            
            # Get player's view of game state
            game_view = game.get_player_view(current_player)
            
            # Agent chooses card
            try:
                card, reasoning, raw_response = agent.choose_card(game_view)
            except Exception as e:
                print(f"  [ERROR] Agent {agent.name} failed: {e}")
                # Emergency fallback
                legal_moves = game_view['legal_moves']
                card = Card.from_code(legal_moves[0])
                reasoning = f"Emergency fallback due to error: {e}"
                raw_response = reasoning
            
            # Get prompt for logging (LLM agents store this)
            prompt = getattr(agent, 'last_prompt', '')
            retry_count = getattr(agent, 'retry_count', 0)
            
            # Play the card
            is_lead = len(game.state.current_trick) == 0
            success, error, trick_result = game.play_card(current_player, card)
            
            if not success:
                print(f"  [ERROR] Invalid move by {agent.name}: {error}")
                # This shouldn't happen if agents are working correctly
                logger.log_move(
                    hand_index=hands_played,
                    trick_index=game.state.trick_index,
                    player_id=current_player,
                    player_name=agent.name,
                    player_model=agent.model_name,
                    prompt=prompt,
                    raw_response=raw_response,
                    reasoning=reasoning,
                    chosen_card=card.code,
                    legal_moves=game_view['legal_moves'],
                    was_valid=False,
                    error=error,
                    retry_count=retry_count
                )
                continue
            
            # Log successful move
            logger.log_move(
                hand_index=hands_played,
                trick_index=game.state.trick_index if not trick_result else trick_result.trick_index,
                player_id=current_player,
                player_name=agent.name,
                player_model=agent.model_name,
                prompt=prompt,
                raw_response=raw_response,
                reasoning=reasoning,
                chosen_card=card.code,
                legal_moves=game_view['legal_moves'],
                was_valid=True,
                error=None,
                retry_count=retry_count
            )
            
            # Print the play
            print_play(current_player, agent.name, card, is_lead)
            
            # If trick complete, show result
            if trick_result:
                print_trick_result(trick_result.winner, trick_result.points, agents)
                
                logger.log_event('trick_complete', {
                    'hand_index': hands_played,
                    'trick_index': trick_result.trick_index,
                    'cards': [(p, c.code) for p, c in trick_result.cards],
                    'winner': trick_result.winner,
                    'points': trick_result.points
                })
        
        # Hand complete
        if game.is_hand_complete() or game.is_game_over():
            print_hand_result(game, agents)
            
            result = game.state.hand_results[-1]
            logger.log_event('hand_complete', {
                'hand_index': hands_played,
                'hand_scores': result.hand_scores,
                'total_scores': list(game.state.scores),
                'shot_the_moon': result.shot_the_moon
            })
            
            hands_played += 1
    
    # Game over
    print_game_over(game, agents)
    
    logger.log_event('game_over', {
        'final_scores': list(game.state.scores),
        'winner': game.get_winner(),
        'hands_played': hands_played
    })
    
    print(f"\n  Full game log saved to: {logger.log_file}")
    
    return game, logger


def main():
    parser = argparse.ArgumentParser(description="Run Hearts game with LLM agents")
    parser.add_argument('--hands', type=int, default=3, help='Number of hands to play')
    parser.add_argument('--random', action='store_true', help='Use random agents (for testing)')
    parser.add_argument('--seed', type=int, default=None, help='Random seed')
    parser.add_argument('--target-score', type=int, default=0, help='Score to end game (0=play fixed hands)')
    
    args = parser.parse_args()
    
    run_game(
        num_hands=args.hands,
        use_random=args.random,
        seed=args.seed,
        target_score=args.target_score
    )


if __name__ == '__main__':
    main()
