from models import GameState


def available_bot(state: GameState, reserve_pct: int = 20):
    return next((bot for bot in state.bots
                 if bot.busy <= 0 and bot.charging <= 0 and bot.battery > reserve_pct
                 and bot.failure_remaining <= 0), None)
