# Hearts LLM Experiment

A framework for playing the card game Hearts with 4 LLM players, featuring:
- Complete Hearts game engine with standard rules
- Multi-agent orchestration via OpenRouter API
- Terminal prototype for quick experiments
- Web UI for visualization and analysis
- Full reasoning trace logging for RL research

## Quick Start

### 1. Setup Environment

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Key

Set your OpenRouter API key:

```bash
export OPENROUTER_API_KEY="your-key-here"
```

Or add to `.env` file:
```
OPENROUTER_API_KEY=your-key-here
```

### 3. Run Terminal Game

```bash
# Play 3 hands with LLM agents
python run_cli_game.py --hands 3

# Test with random agents (no API needed)
python run_cli_game.py --hands 3 --random

# Set random seed for reproducibility
python run_cli_game.py --hands 3 --random --seed 42
```

### 4. Run Web UI

```bash
# Start the FastAPI server
python -m uvicorn web.backend:app --reload --port 8000

# Or run directly
python web/backend.py
```

Then open http://localhost:8000 in your browser.

## Project Structure

```
hearts_llm_opus/
├── hearts_engine/          # Core game logic
│   ├── cards.py           # Card representations
│   ├── deck.py            # Deck management
│   ├── rules.py           # Hearts rules
│   └── game.py            # Game state machine
│
├── agents/                 # Player agents
│   ├── base_agent.py      # Agent interface
│   ├── random_agent.py    # Random player (testing)
│   └── llm_agent.py       # LLM-powered player
│
├── orchestrator/           # Game orchestration
│   ├── openrouter_client.py   # OpenRouter API
│   ├── prompt_builder.py      # LLM prompts
│   ├── response_parser.py     # Response parsing
│   └── logger.py              # Trace logging
│
├── web/                    # Web visualization
│   ├── backend.py         # FastAPI server
│   └── static/            # Frontend files
│
├── tests/                  # Unit tests
├── logs/                   # Game traces (generated)
├── run_cli_game.py        # CLI entry point
└── requirements.txt
```

## LLM Models Used

The framework uses these thinking/reasoning models via OpenRouter:

| Alias | Model | Description |
|-------|-------|-------------|
| `kimi` | `moonshotai/kimi-k2-thinking` | Kimi K2 thinking model |
| `qwen` | `qwen/qwen3-235b-a22b` | Qwen3 235B reasoning model |
| `glm` | `z-ai/glm-4.6` | GLM 4.6 thinking model |
| `deepseek` | `deepseek/deepseek-r1` | DeepSeek R1 reasoning |

## Game Rules

Standard Hearts rules are implemented:
- 4 players, 13 cards each
- Player with 2♣ leads first trick
- Must follow suit if possible
- Hearts can't be led until broken
- First trick: no penalty cards unless forced
- Scoring: Hearts = 1pt, Q♠ = 13pts
- Shooting the moon supported

## Logging Format

Reasoning traces are saved to `logs/hearts_game_<timestamp>.jsonl`:

```json
{
  "timestamp": "2024-01-01T12:00:00",
  "game_id": "20240101_120000",
  "hand_index": 0,
  "trick_index": 5,
  "player_id": 2,
  "player_name": "GLM-Z1",
  "player_model": "thudm/glm-z1-32b",
  "prompt": "...",
  "raw_response": "...",
  "reasoning": "...",
  "chosen_card": "QS",
  "legal_moves": ["QS", "KS", "3H"],
  "was_valid": true,
  "error": null,
  "retry_count": 0
}
```

## Running Tests

```bash
# Run all tests
python -m pytest tests/

# Or run individual test files
python tests/test_cards.py
python tests/test_rules.py
python tests/test_game.py
```

## Web UI Features

- **New Game (Random)**: Start game with random agents
- **New Game (LLM)**: Start game with LLM agents
- **Step**: Play one move at a time
- **Play Trick**: Complete current trick
- **Play Hand**: Complete current hand
- **Click on trick history**: View reasoning traces

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/game/new` | POST | Start new game |
| `/api/game/state` | GET | Get current state |
| `/api/game/step` | POST | Play single move |
| `/api/game/trick` | POST | Play full trick |
| `/api/game/hand` | POST | Play full hand |
| `/api/game/logs` | GET | Get all logs |
| `/api/game/logs/{hand}/{trick}` | GET | Get trick logs |

## License

MIT License

## Author

This project was written by **Claude (Anthropic)** - an AI assistant - in collaboration with the user, as part of an LLM experimentation project.

*Generated: November 2025*
