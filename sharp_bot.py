import requests
import json
from datetime import datetime

# ============================================
# YOUR INFORMATION - FILL THESE IN
# ============================================

TELEGRAM_TOKEN = "8615606192:AAFrKSZpzDsNhF_snnkzlYgbuqF_vu8OPvM"
CHAT_ID = "549515057"
ODDS_API_KEY = "733beaace5420ef895ec49cc76d058de"

# ============================================
# YOUR VICTOR MADU RULES (HARDCODED)
# ============================================

DAY_RULES = {
    'Monday': 'Public',
    'Tuesday': 'Vegas',
    'Wednesday': 'Public',
    'Thursday': 'Vegas',
    'Friday': 'Public',
    'Saturday': 'Vegas',
    'Sunday': 'Vegas'
}

def check_trell_rule(player_status, is_first_missed):
    if is_first_missed and player_status == 'OUT':
        return True
    return False

def detect_rlm(public_percentage, line_movement):
    if public_percentage > 65 and line_movement > 0:
        return True
    return False

def get_day_type():
    today = datetime.now().strftime('%A')
    return DAY_RULES.get(today, 'Public')

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown'
    }
    try:
        response = requests.post(url, json=payload)
        return response.ok
    except:
        return False

def fetch_todays_games():
    url = f"https://api.sportsgameodds.com/v3/events"
    params = {
        'api_key': ODDS_API_KEY,
        'league': 'NBA',
        'date': datetime.now().strftime('%Y-%m-%d')
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        return data.get('events', [])
    except:
        return []

def generate_analysis(game):
    day_type = get_day_type()
    
    away_team = game.get('away_team', 'Unknown')
    home_team = game.get('home_team', 'Unknown')
    open_spread = game.get('spread', {}).get('opening', 0)
    current_spread = game.get('spread', {}).get('current', 0)
    public_pct = game.get('public_betting', {}).get('away_percentage', 50)
    
    line_movement = current_spread - open_spread
    rlm = detect_rlm(public_pct, line_movement)
    
    # Build message
    lines = []
    lines.append(f"🏀 {away_team} @ {home_team}")
    lines.append("")
    lines.append("**1. Public Betting Data**")
    lines.append(f"- {public_pct}% of bets on {away_team if public_pct > 50 else home_team}")
    if public_pct > 65:
        lines.append(f"- 🚨 Public-Heavy Side: {away_team if public_pct > 50 else home_team}")
    else:
        lines.append("- ⚠️ No heavy public (below 65%)")
    lines.append("")
    
    lines.append("**2. Line Movement**")
    lines.append(f"- Opening: {away_team} {open_spread}")
    lines.append(f"- Current: {away_team} {current_spread}")
    lines.append(f"- Movement: {line_movement:+.1f}")
    if rlm:
        lines.append("- 🚨 REVERSE LINE MOVEMENT DETECTED")
    else:
        lines.append("- ✅ No RLM")
    lines.append("")
    
    lines.append("**3. Vegas Signal**")
    if rlm:
        lines.append(f"- 🚨 RLM + heavy public → FADE PUBLIC (take {home_team if public_pct > 50 else away_team})")
    elif day_type == 'Public':
        lines.append(f"- ✅ Public Day → Take {away_team if public_pct > 50 else home_team}")
    else:
        lines.append(f"- ⚠️ Vegas Day → Fade public if 65%+")
    lines.append("")
    
    lines.append("**4. Final Verdict**")
    if rlm:
        pick = f"FADE PUBLIC: {home_team if public_pct > 50 else away_team}"
        conf = 8
    elif day_type == 'Public' and public_pct > 55:
        pick = f"PUBLIC SIDE: {away_team if public_pct > 50 else home_team}"
        conf = 6
    else:
        pick = "PASS - No clear edge"
        conf = 0
    
    lines.append(f"- Best Bet: {pick}")
    lines.append(f"- Confidence: {conf}/10")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    return "\n".join(lines)

def run_analysis():
    games = fetch_todays_games()
    
    if not games:
        send_telegram_message("⚠️ No NBA games found for today.")
        return
    
    today = datetime.now()
    header = f"🏆 <b>SHARP BETTING ANALYSIS</b>\n"
    header += f"📅 {today.strftime('%A, %B %d, %Y')}\n"
    header += f"📊 Day Type: {get_day_type()} Day\n"
    header += f"{'='*30}\n\n"
    
    all_analysis = [header]
    
    for game in games:
        analysis = generate_analysis(game)
        all_analysis.append(analysis)
    
    message = "\n".join(all_analysis)
    send_telegram_message(message)
    print(message)

if __name__ == "__main__":
    print("🤖 Sharp Betting Bot Starting...")
    print(f"📅 Today is {datetime.now().strftime('%A, %B %d, %Y')}")
    print("-" * 30)
    run_analysis()
    print("✅ Complete!")