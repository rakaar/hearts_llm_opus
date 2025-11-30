"""
FastAPI backend for Hearts LLM web visualization.

Run with: uvicorn web.backend:app --reload --port 8000
"""

import asyncio
import os
import sys
from typing import Dict, Any, Optional, List
from dataclasses import asdict
from contextlib import asynccontextmanager

# Load .env file BEFORE other imports
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hearts_engine import HeartsGame, Card
from hearts_engine.game import GamePhase
from agents import RandomAgent, LLMAgent
from orchestrator import OpenRouterClient, GameLogger


# Global game state
class GameManager:
    """Manages active game instances."""
    
    def __init__(self):
        self.game: Optional[HeartsGame] = None
        self.agents: List = []
        self.logger: Optional[GameLogger] = None
        self.client: Optional[OpenRouterClient] = None
        self.use_llm: bool = False
        self.is_playing: bool = False
        self.auto_play_task: Optional[asyncio.Task] = None
    
    def initialize(self, use_llm: bool = False, seed: int = None):
        """Initialize a new game."""
        self.use_llm = use_llm
        self.game = HeartsGame(num_players=4, target_score=100, seed=seed)
        self.logger = GameLogger()
        
        self.llm_error = None
        if use_llm:
            try:
                self.client = OpenRouterClient()
                self.agents = self._create_llm_agents()
                print(f"[INFO] LLM agents initialized with API key: {self.client.api_key[:20]}...")
            except ValueError as e:
                # Fall back to random if no API key
                self.llm_error = str(e)
                print(f"[WARN] LLM init failed: {e}. Falling back to random agents.")
                self.agents = self._create_random_agents(seed)
                self.use_llm = False
        else:
            self.agents = self._create_random_agents(seed)
    
    def _create_llm_agents(self) -> list:
        models = [
            ('kimi', 'Kimi-K2'),
            ('qwen', 'Qwen3'),
            ('glm', 'GLM-4.6'),
            ('deepseek', 'DeepSeek-R1')
        ]
        return [
            LLMAgent(i, model, self.client, name, 0.7)
            for i, (model, name) in enumerate(models)
        ]
    
    def _create_random_agents(self, seed: int = None) -> list:
        import random
        rng = random.Random(seed)
        # Use actual model names even for random agents (for testing UI)
        models = [
            ('Kimi-K2', 'moonshotai/kimi-k2-thinking'),
            ('Qwen3', 'qwen/qwen3-235b-a22b'),
            ('GLM-4.6', 'z-ai/glm-4.6'),
            ('DeepSeek-R1', 'deepseek/deepseek-r1')
        ]
        return [
            RandomAgent(i, name, seed=rng.randint(0, 1000000), model_label=model)
            for i, (name, model) in enumerate(models)
        ]
    
    def get_state(self) -> Dict[str, Any]:
        """Get current game state for frontend."""
        if not self.game:
            return {'status': 'no_game'}
        
        state = self.game.get_full_state()
        state['agents'] = [
            {
                'id': a.player_id,
                'name': a.name,
                'model': a.model_name
            }
            for a in self.agents
        ]
        state['use_llm'] = self.use_llm
        state['is_playing'] = self.is_playing
        state['game_id'] = self.logger.game_id if self.logger else None
        
        return state
    
    def get_logs(self) -> List[Dict]:
        """Get all move logs."""
        if not self.logger:
            return []
        return [asdict(log) for log in self.logger.move_logs]
    
    async def play_single_move(self) -> Dict[str, Any]:
        """Play a single move and return result."""
        if not self.game or self.game.state.phase != GamePhase.PLAYING:
            return {'status': 'not_playing'}
        
        player = self.game.state.current_player
        agent = self.agents[player]
        game_view = self.game.get_player_view(player)
        
        # Get move from agent
        try:
            card, reasoning, raw_response = agent.choose_card(game_view)
        except Exception as e:
            # Fallback
            legal = game_view['legal_moves']
            card = Card.from_code(legal[0])
            reasoning = f"Error: {e}"
            raw_response = reasoning
        
        # Play the card
        prompt = getattr(agent, 'last_prompt', '')
        retry_count = getattr(agent, 'retry_count', 0)
        
        is_lead = len(self.game.state.current_trick) == 0
        trick_before = self.game.state.trick_index
        
        success, error, trick_result = self.game.play_card(player, card)
        
        if success:
            self.logger.log_move(
                hand_index=self.game.state.hand_index,
                trick_index=trick_before,
                player_id=player,
                player_name=agent.name,
                player_model=agent.model_name,
                prompt=prompt,
                raw_response=raw_response,
                reasoning=reasoning,
                chosen_card=card.code,
                legal_moves=game_view['legal_moves'],
                was_valid=True,
                retry_count=retry_count
            )
        
        result = {
            'success': success,
            'player': player,
            'card': card.code,
            'reasoning': reasoning,
            'is_lead': is_lead,
            'trick_complete': trick_result is not None,
        }
        
        if trick_result:
            result['trick_winner'] = trick_result.winner
            result['trick_points'] = trick_result.points
        
        # Check if hand complete
        if self.game.state.phase == GamePhase.HAND_COMPLETE:
            result['hand_complete'] = True
            hr = self.game.state.hand_results[-1]
            result['hand_scores'] = hr.hand_scores
            result['shot_the_moon'] = hr.shot_the_moon
        
        if self.game.state.phase == GamePhase.GAME_OVER:
            result['game_over'] = True
            result['winner'] = self.game.get_winner()
        
        return result


# Global manager instance
manager = GameManager()


# Pydantic models
class NewGameRequest(BaseModel):
    use_llm: bool = False
    seed: Optional[int] = None


class PlayModeRequest(BaseModel):
    mode: str = "step"  # "step", "trick", "hand", "auto"


# FastAPI app
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    if manager.auto_play_task and not manager.auto_play_task.done():
        manager.auto_play_task.cancel()


app = FastAPI(title="Hearts LLM Game", lifespan=lifespan)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Serve main page."""
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.post("/api/game/new")
async def new_game(request: NewGameRequest):
    """Start a new game."""
    manager.initialize(use_llm=request.use_llm, seed=request.seed)
    manager.game.start_new_hand()
    
    response = {
        "status": "ok",
        "game_id": manager.logger.game_id,
        "use_llm": manager.use_llm,
        "requested_llm": request.use_llm,
        "state": manager.get_state()
    }
    
    # Include error if LLM was requested but failed
    if request.use_llm and not manager.use_llm:
        response["llm_error"] = manager.llm_error or "Failed to initialize LLM agents"
    
    return response


@app.get("/api/game/state")
async def get_state():
    """Get current game state."""
    return manager.get_state()


@app.post("/api/game/step")
async def step_game():
    """Play a single move."""
    if not manager.game:
        raise HTTPException(status_code=400, detail="No active game")
    
    if manager.game.state.phase == GamePhase.HAND_COMPLETE:
        # Start new hand
        manager.game.start_new_hand()
        return {
            "status": "new_hand",
            "state": manager.get_state()
        }
    
    if manager.game.state.phase == GamePhase.GAME_OVER:
        return {
            "status": "game_over",
            "state": manager.get_state()
        }
    
    result = await manager.play_single_move()
    result["state"] = manager.get_state()
    
    return result


@app.post("/api/game/trick")
async def play_trick():
    """Play until end of current trick."""
    if not manager.game:
        raise HTTPException(status_code=400, detail="No active game")
    
    results = []
    initial_trick = manager.game.state.trick_index
    
    while (manager.game.state.phase == GamePhase.PLAYING and 
           manager.game.state.trick_index == initial_trick):
        result = await manager.play_single_move()
        results.append(result)
        await asyncio.sleep(0.1)  # Small delay
    
    return {
        "moves": results,
        "state": manager.get_state()
    }


@app.post("/api/game/hand")
async def play_hand():
    """Play until end of current hand."""
    if not manager.game:
        raise HTTPException(status_code=400, detail="No active game")
    
    if manager.game.state.phase == GamePhase.HAND_COMPLETE:
        manager.game.start_new_hand()
    
    results = []
    
    while manager.game.state.phase == GamePhase.PLAYING:
        result = await manager.play_single_move()
        results.append(result)
        await asyncio.sleep(0.05)
    
    return {
        "moves": results,
        "state": manager.get_state()
    }


@app.get("/api/game/logs")
async def get_logs():
    """Get all reasoning logs."""
    return {
        "logs": manager.get_logs(),
        "game_id": manager.logger.game_id if manager.logger else None
    }


@app.get("/api/game/logs/{hand_index}/{trick_index}")
async def get_trick_logs(hand_index: int, trick_index: int):
    """Get logs for a specific trick."""
    if not manager.logger:
        return {"logs": []}
    
    logs = manager.logger.get_logs_for_trick(hand_index, trick_index)
    return {"logs": [asdict(log) for log in logs]}


# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
