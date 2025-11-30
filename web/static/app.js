// Hearts LLM Game - Frontend JavaScript

const API_BASE = '';

// Game state
let gameState = null;
let logs = [];

// DOM Elements
const elements = {
    gameId: document.getElementById('game-id'),
    handInfo: document.getElementById('hand-info'),
    trickInfo: document.getElementById('trick-info'),
    btnNewGame: document.getElementById('btn-new-game'),
    btnNewLLMGame: document.getElementById('btn-new-llm-game'),
    btnStep: document.getElementById('btn-step'),
    btnTrick: document.getElementById('btn-trick'),
    btnHand: document.getElementById('btn-hand'),
    btnClearChat: document.getElementById('btn-clear-chat'),
    scoresList: document.getElementById('scores-list'),
    trickHistory: document.getElementById('trick-history'),
    statusBar: document.getElementById('status-bar'),
    trickStatus: document.getElementById('trick-status'),
    reasoningChat: document.getElementById('reasoning-chat'),
};

// Model color mapping
const modelColors = {
    'kimi': 'kimi',
    'qwen': 'qwen', 
    'glm': 'glm',
    'deepseek': 'deepseek'
};

function getModelClass(name) {
    const lower = name.toLowerCase();
    for (const key of Object.keys(modelColors)) {
        if (lower.includes(key)) return modelColors[key];
    }
    return '';
}

// Card display helpers
function getCardDisplay(code) {
    if (!code) return '';
    const suits = { 'C': '♣', 'D': '♦', 'H': '♥', 'S': '♠' };
    const suit = code.slice(-1);
    const rank = code.slice(0, -1);
    return rank + suits[suit];
}

function getCardClass(code) {
    if (!code) return '';
    const suit = code.slice(-1);
    const suitNames = { 'C': 'club', 'D': 'diamond', 'H': 'heart', 'S': 'spade' };
    return suitNames[suit] || '';
}

// API calls
async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body) {
        options.body = JSON.stringify(body);
    }
    
    try {
        const response = await fetch(API_BASE + endpoint, options);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        setStatus(`Error: ${error.message}`, 'error');
        throw error;
    }
}

// UI Update functions
function updateUI() {
    if (!gameState) return;
    
    // Update header info
    elements.gameId.textContent = `Game: ${gameState.game_id || '--'}`;
    elements.handInfo.textContent = `Hand: ${(gameState.hand_index || 0) + 1}`;
    elements.trickInfo.textContent = `Trick: ${(gameState.trick_index || 0) + 1}/13`;
    
    // Update players
    updatePlayers();
    
    // Update current trick
    updateTrick();
    
    // Update scores
    updateScores();
    
    // Update history
    updateHistory();
    
    // Update buttons
    updateButtons();
}

function updatePlayers() {
    const agents = gameState.agents || [];
    const hands = gameState.hands || [];
    const currentPlayer = gameState.current_player;
    
    for (let i = 0; i < 4; i++) {
        const playerEl = document.getElementById(`player-${i}`);
        if (!playerEl) continue;
        
        // Player info
        const agent = agents[i] || { name: `Player ${i}`, model: '' };
        const nameEl = playerEl.querySelector('.player-name');
        const modelEl = playerEl.querySelector('.player-model');
        const scoreEl = playerEl.querySelector('.player-score');
        
        nameEl.textContent = agent.name;
        modelEl.textContent = agent.model || '';
        scoreEl.textContent = `${gameState.scores?.[i] || 0} pts`;
        
        // Highlight current player
        playerEl.classList.toggle('current-turn', i === currentPlayer);
        
        // Player hand
        const handEl = playerEl.querySelector('.player-hand');
        const hand = hands[i] || [];
        handEl.innerHTML = hand.map(code => 
            `<div class="card ${getCardClass(code)}">${getCardDisplay(code)}</div>`
        ).join('');
    }
}

function updateTrick() {
    const trick = gameState.current_trick || [];
    
    // Clear all trick cards
    for (let i = 0; i < 4; i++) {
        const el = document.getElementById(`trick-card-${i}`);
        if (el) {
            el.innerHTML = '';
            el.className = 'trick-card ' + ['trick-bottom', 'trick-left', 'trick-top', 'trick-right'][i];
        }
    }
    
    // Show played cards
    for (const [playerId, code] of trick) {
        const el = document.getElementById(`trick-card-${playerId}`);
        if (el) {
            el.innerHTML = getCardDisplay(code);
            el.classList.add('has-card', getCardClass(code));
        }
    }
    
    // Update trick status
    if (trick.length > 0) {
        const leadPlayer = trick[0][0];
        elements.trickStatus.textContent = `Led by P${leadPlayer}`;
    } else {
        const leader = gameState.current_player;
        elements.trickStatus.textContent = `P${leader} to lead`;
    }
}

function updateScores() {
    const scores = gameState.scores || [0, 0, 0, 0];
    const agents = gameState.agents || [];
    
    elements.scoresList.innerHTML = scores.map((score, i) => `
        <div class="score-item">
            <div class="name">${agents[i]?.name || `P${i}`}</div>
            <div class="score">${score}</div>
        </div>
    `).join('');
}

function updateHistory() {
    const tricks = gameState.tricks_this_hand || [];
    
    elements.trickHistory.innerHTML = tricks.map((t, idx) => {
        const cards = t.cards.map(([p, c]) => `P${p}:${getCardDisplay(c)}`).join(' ');
        return `
            <div class="trick-entry" data-hand="${gameState.hand_index}" data-trick="${t.trick_index}">
                <span class="trick-num">Trick ${t.trick_index + 1}</span>
                <span class="trick-cards">${cards}</span>
                <span class="trick-winner">→ P${t.winner}</span>
                <span class="trick-points">${t.points > 0 ? `+${t.points}` : ''}</span>
            </div>
        `;
    }).join('');
    
    // Add click handlers for reasoning
    document.querySelectorAll('.trick-entry').forEach(el => {
        el.addEventListener('click', () => showTrickReasoning(
            parseInt(el.dataset.hand),
            parseInt(el.dataset.trick)
        ));
    });
}

function updateButtons() {
    const isPlaying = gameState.phase === 'playing';
    const isHandComplete = gameState.phase === 'hand_complete';
    const isGameOver = gameState.phase === 'game_over';
    
    elements.btnStep.disabled = isGameOver;
    elements.btnTrick.disabled = !isPlaying;
    elements.btnHand.disabled = isGameOver;
    
    if (isHandComplete) {
        elements.btnStep.textContent = 'Next Hand';
    } else {
        elements.btnStep.textContent = 'Step';
    }
    
    if (isGameOver) {
        const winner = gameState.scores.indexOf(Math.min(...gameState.scores));
        const agents = gameState.agents || [];
        setStatus(`Game Over! Winner: ${agents[winner]?.name || `P${winner}`}`, 'success');
    }
}

function setStatus(message, type = '') {
    elements.statusBar.textContent = message;
    elements.statusBar.className = 'status-bar ' + type;
}

// Reasoning Chat functions
function clearChat() {
    elements.reasoningChat.innerHTML = `
        <div class="chat-welcome">
            <p>Start a game to see LLM reasoning here.</p>
            <p>Each model's thoughts will appear as they play.</p>
        </div>
    `;
}

function addChatMessage(playerName, cardCode, reasoning, legalMoves, trickNum, isLead) {
    // Remove welcome message if present
    const welcome = elements.reasoningChat.querySelector('.chat-welcome');
    if (welcome) welcome.remove();
    
    const modelClass = getModelClass(playerName);
    const cardClass = getCardClass(cardCode);
    const leadBadge = isLead ? ' <span style="color: #fbbf24;">[LEAD]</span>' : '';
    
    // Show full reasoning - CSS handles scrolling
    let displayReasoning = reasoning || 'No reasoning recorded';
    
    const messageHtml = `
        <div class="chat-message ${modelClass}">
            <div class="chat-message-header">
                <span class="chat-player-name ${modelClass}">${playerName}${leadBadge}</span>
                <span class="chat-card-played ${cardClass}">${getCardDisplay(cardCode)}</span>
            </div>
            <div class="chat-reasoning">${displayReasoning}</div>
            <div class="chat-meta">Trick ${trickNum} | Options: ${legalMoves.map(getCardDisplay).join(' ')}</div>
        </div>
    `;
    
    elements.reasoningChat.insertAdjacentHTML('beforeend', messageHtml);
    elements.reasoningChat.scrollTop = elements.reasoningChat.scrollHeight;
}

function addSystemMessage(message, type = '') {
    const welcome = elements.reasoningChat.querySelector('.chat-welcome');
    if (welcome) welcome.remove();
    
    const messageHtml = `
        <div class="chat-message chat-system ${type}">${message}</div>
    `;
    elements.reasoningChat.insertAdjacentHTML('beforeend', messageHtml);
    elements.reasoningChat.scrollTop = elements.reasoningChat.scrollHeight;
}

// Load reasoning for a specific trick (for click on history)
async function showTrickReasoning(handIndex, trickIndex) {
    try {
        const result = await apiCall(`/api/game/logs/${handIndex}/${trickIndex}`);
        const trickLogs = result.logs || [];
        
        if (trickLogs.length === 0) return;
        
        addSystemMessage(`--- Trick ${trickIndex + 1} Replay ---`, '');
        
        for (const log of trickLogs) {
            addChatMessage(
                log.player_name,
                log.chosen_card,
                log.reasoning,
                log.legal_moves,
                trickIndex + 1,
                log.legal_moves.length === 1 && log.legal_moves[0] === '2C'
            );
        }
    } catch (e) {
        console.error('Error loading reasoning:', e);
    }
}

// Event handlers
async function newGame(useLLM = false) {
    setStatus(useLLM ? 'Starting new LLM game...' : 'Starting new game...');
    clearChat();
    
    try {
        const result = await apiCall('/api/game/new', 'POST', { use_llm: useLLM });
        gameState = result.state;
        updateUI();
        
        // Check if LLM mode actually worked
        if (useLLM && !result.use_llm) {
            addSystemMessage(`⚠️ LLM mode failed: ${result.llm_error || 'Unknown error'}`, 'error');
            addSystemMessage(`Falling back to simulated random agents`, '');
            setStatus('LLM failed - using random agents', 'error');
        } else {
            const modeText = result.use_llm ? 'LLM agents (via OpenRouter)' : 'simulated agents';
            addSystemMessage(`🎮 New game started with ${modeText}!`, '');
            setStatus(result.use_llm ? 'LLM game started!' : 'Game started!');
        }
        
        addSystemMessage(`Hand 1 - ${gameState.agents?.map(a => a.name).join(' vs ')}`, '');
    } catch (e) {
        setStatus('Failed to start game', 'error');
    }
}

async function step() {
    setStatus('Playing...');
    
    try {
        const result = await apiCall('/api/game/step', 'POST');
        gameState = result.state;
        updateUI();
        
        const agents = gameState.agents || [];
        
        if (result.status === 'new_hand') {
            addSystemMessage(`📋 Hand ${gameState.hand_index + 1} started`, '');
            setStatus('New hand started');
        } else if (result.player !== undefined) {
            // A move was made - get the latest log for this move
            const trickNum = (result.trick_complete ? result.state?.trick_index : gameState.trick_index) || 0;
            
            // Fetch the latest log to get reasoning
            try {
                const logsResult = await apiCall('/api/game/logs');
                const allLogs = logsResult.logs || [];
                const lastLog = allLogs[allLogs.length - 1];
                
                if (lastLog && lastLog.chosen_card === result.card) {
                    addChatMessage(
                        lastLog.player_name,
                        lastLog.chosen_card,
                        lastLog.reasoning,
                        lastLog.legal_moves,
                        lastLog.trick_index + 1,
                        result.is_lead
                    );
                }
            } catch (logErr) {
                // Fallback without reasoning
                addChatMessage(
                    agents[result.player]?.name || `P${result.player}`,
                    result.card,
                    'Reasoning not available',
                    [],
                    trickNum + 1,
                    result.is_lead
                );
            }
            
            if (result.trick_complete) {
                addSystemMessage(
                    `✓ Trick won by ${agents[result.trick_winner]?.name} (+${result.trick_points} pts)`,
                    'trick-winner'
                );
                setStatus(`Trick won by ${agents[result.trick_winner]?.name || `P${result.trick_winner}`}`);
            } else {
                setStatus(`${agents[result.player]?.name || `P${result.player}`} played ${getCardDisplay(result.card)}`);
            }
        }
        
        if (result.hand_complete) {
            const scores = result.hand_scores || [];
            const scoreStr = agents.map((a, i) => `${a.name}: +${scores[i]}`).join(', ');
            
            if (result.shot_the_moon !== null && result.shot_the_moon !== undefined) {
                addSystemMessage(`🌙 ${agents[result.shot_the_moon]?.name} SHOT THE MOON!`, 'hand-complete');
                setStatus(`🌙 ${agents[result.shot_the_moon]?.name} shot the moon!`, 'success');
            } else {
                addSystemMessage(`📊 Hand complete: ${scoreStr}`, 'hand-complete');
                setStatus('Hand complete!');
            }
        }
        
        if (result.game_over) {
            const winner = gameState.scores.indexOf(Math.min(...gameState.scores));
            addSystemMessage(`🏆 GAME OVER - Winner: ${agents[winner]?.name}!`, 'hand-complete');
        }
    } catch (e) {
        setStatus('Move failed', 'error');
    }
}

async function playTrick() {
    setStatus('Playing trick...');
    
    try {
        const result = await apiCall('/api/game/trick', 'POST');
        gameState = result.state;
        
        // Add all moves from this trick to chat
        const agents = gameState.agents || [];
        for (const move of (result.moves || [])) {
            if (move.player !== undefined) {
                // Get reasoning from logs
                const logsResult = await apiCall('/api/game/logs');
                const logs = logsResult.logs || [];
                const moveLog = logs.find(l => 
                    l.chosen_card === move.card && 
                    l.player_id === move.player
                );
                
                addChatMessage(
                    agents[move.player]?.name || `P${move.player}`,
                    move.card,
                    moveLog?.reasoning || 'Reasoning not available',
                    moveLog?.legal_moves || [],
                    (moveLog?.trick_index || 0) + 1,
                    move.is_lead
                );
            }
        }
        
        updateUI();
        
        const lastMove = result.moves?.[result.moves.length - 1];
        if (lastMove?.trick_complete) {
            addSystemMessage(
                `✓ Trick won by ${agents[lastMove.trick_winner]?.name} (+${lastMove.trick_points} pts)`,
                'trick-winner'
            );
            setStatus(`Trick complete! Won by ${agents[lastMove.trick_winner]?.name || `P${lastMove.trick_winner}`}`);
        }
    } catch (e) {
        setStatus('Trick play failed', 'error');
    }
}

async function playHand() {
    setStatus('Playing hand...');
    
    try {
        const result = await apiCall('/api/game/hand', 'POST');
        gameState = result.state;
        
        // Get all logs and add to chat
        const logsResult = await apiCall('/api/game/logs');
        const logs = logsResult.logs || [];
        const agents = gameState.agents || [];
        
        // Find logs for this hand and add summaries
        let currentTrick = -1;
        for (const log of logs) {
            if (log.hand_index === gameState.hand_index - 1 || 
                (gameState.phase === 'playing' && log.hand_index === gameState.hand_index)) {
                
                if (log.trick_index !== currentTrick) {
                    currentTrick = log.trick_index;
                }
                
                addChatMessage(
                    log.player_name,
                    log.chosen_card,
                    log.reasoning,
                    log.legal_moves,
                    log.trick_index + 1,
                    log.legal_moves?.length === 1
                );
            }
        }
        
        updateUI();
        
        if (result.moves?.length > 0) {
            const lastMove = result.moves[result.moves.length - 1];
            if (lastMove.shot_the_moon !== null && lastMove.shot_the_moon !== undefined) {
                addSystemMessage(`🌙 ${agents[lastMove.shot_the_moon]?.name} SHOT THE MOON!`, 'hand-complete');
                setStatus(`🌙 ${agents[lastMove.shot_the_moon]?.name} shot the moon!`, 'success');
            } else {
                const scores = lastMove.hand_scores || [];
                const scoreStr = agents.map((a, i) => `${a.name}: +${scores[i] || 0}`).join(', ');
                addSystemMessage(`📊 Hand complete: ${scoreStr}`, 'hand-complete');
                setStatus('Hand complete!');
            }
        }
    } catch (e) {
        setStatus('Hand play failed', 'error');
    }
}

// Initialize
function init() {
    // Button handlers
    elements.btnNewGame.addEventListener('click', () => newGame(false));
    elements.btnNewLLMGame.addEventListener('click', () => newGame(true));
    elements.btnStep.addEventListener('click', step);
    elements.btnTrick.addEventListener('click', playTrick);
    elements.btnHand.addEventListener('click', playHand);
    elements.btnClearChat.addEventListener('click', clearChat);
    
    // Load initial state
    apiCall('/api/game/state').then(state => {
        if (state.status !== 'no_game') {
            gameState = state;
            updateUI();
        }
    }).catch(() => {});
    
    setStatus('Ready - click "New Game" to start');
}

document.addEventListener('DOMContentLoaded', init);
