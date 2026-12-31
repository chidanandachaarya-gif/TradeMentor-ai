import json, random, math, time
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages

# ── Stock Data ────────────────────────────────────────────────────────────────
BASE_PRICES = {
    "AAPL": 312.06, "TSLA": 435.79, "MSFT": 450.24,
    "GOOGL": 178.50, "AMZN": 192.30, "NVDA": 890.00,
    "META": 520.00, "NFLX": 680.00, "AMD": 165.00,
    "INTC": 42.30,  "BABA": 78.50,  "COIN": 225.00,
}

COMPANY_NAMES = {
    "AAPL":"Apple Inc.", "TSLA":"Tesla Inc.", "MSFT":"Microsoft Corp.",
    "GOOGL":"Alphabet Inc.", "AMZN":"Amazon.com", "NVDA":"NVIDIA Corp.",
    "META":"Meta Platforms", "NFLX":"Netflix Inc.", "AMD":"AMD Inc.",
    "INTC":"Intel Corp.", "BABA":"Alibaba Group", "COIN":"Coinbase",
}

def _simulated_price(symbol):
    base = BASE_PRICES.get(symbol, 100)
    noise = random.gauss(0, 0.004)
    trend = math.sin(time.time() / 90) * 0.002
    price = round(base * (1 + noise + trend), 2)
    change_pct = round((price - base) / base * 100, 4)
    return {
        "symbol": symbol,
        "name": COMPANY_NAMES.get(symbol, symbol),
        "price": price,
        "change": change_pct,
        "open": round(base * 0.998, 2),
        "high": round(base * 1.012, 2),
        "low": round(base * 0.988, 2),
        "volume": random.randint(8_000_000, 80_000_000),
        "mktcap": round(base * random.randint(800_000_000, 3_000_000_000) / 1e9, 1),
    }

def _generate_candles(symbol, periods=60):
    base = BASE_PRICES.get(symbol, 100)
    candles, price = [], base * 0.88
    for i in range(periods):
        o = round(price, 2)
        c = round(price * (1 + random.gauss(0, 0.018)), 2)
        h = round(max(o, c) * (1 + abs(random.gauss(0, 0.006))), 2)
        l = round(min(o, c) * (1 - abs(random.gauss(0, 0.006))), 2)
        candles.append({"t": i, "o": o, "h": h, "l": l, "c": c,
                        "v": random.randint(5_000_000, 60_000_000)})
        price = c
    return candles

# ── AI Mentor ─────────────────────────────────────────────────────────────────
MENTOR_KB = {
    "candlestick": "📊 **Candlestick Charts** show 4 prices per period — Open, High, Low, Close (OHLC). 🟢 **Green candle** = price closed HIGHER than open (bulls won). 🔴 **Red candle** = price closed LOWER (bears won). The thin lines (wicks) show the highest and lowest price reached. **Key patterns:** Doji (tiny body = indecision), Hammer (long lower wick = reversal), Engulfing (big candle swallows previous = strong reversal), Morning Star (3-candle bullish reversal).",
    "rsi": "📈 **RSI (Relative Strength Index)** measures momentum on a scale of 0–100. **RSI > 70** = overbought (price may drop soon). **RSI < 30** = oversold (price may bounce). **RSI 40–60** = neutral zone. Pro tip: RSI **divergence** is powerful — if price makes new highs but RSI doesn't, that's bearish divergence (hidden weakness). If price makes new lows but RSI rises, that's bullish divergence (hidden strength).",
    "macd": "⚡ **MACD** uses two EMAs (12-day and 26-day). The MACD line crosses above the signal line = **BUY signal**. Crosses below = **SELL signal**. The histogram bars show momentum strength. MACD above zero = bullish trend. Below zero = bearish trend. Best used with RSI for confirmation.",
    "moving average": "〰️ **Moving Averages** smooth price noise. **SMA** (Simple) = average of last N closes. **EMA** (Exponential) = weights recent prices more. Key levels: 20MA (short-term), 50MA (medium-term), 200MA (long-term). **Golden Cross** = 50MA crosses above 200MA (very bullish). **Death Cross** = 50MA crosses below 200MA (very bearish). Price above 200MA = long-term uptrend.",
    "support resistance": "🔲 **Support** is a price floor — buyers step in here repeatedly. **Resistance** is a ceiling — sellers dominate here. When resistance breaks, it becomes new support (role reversal). The MORE times a level is tested, the STRONGER it is. Round numbers ($100, $500) are psychological support/resistance. Always trade in the direction of the major trend relative to these levels.",
    "bollinger": "🎯 **Bollinger Bands** = 20-day SMA ± 2 standard deviations. **Band squeeze** (bands narrow) = low volatility = big move coming! Price hitting the upper band = potentially overbought. Lower band = oversold. **Bollinger bounce** strategy: in a ranging market, buy at lower band, sell at upper band. During strong trends, price can ride the band for extended periods.",
    "fibonacci": "🌀 **Fibonacci Retracements** are based on the golden ratio (1.618). After a strong move, draw from swing low to swing high. Key levels: **38.2%**, **50%**, **61.8%** (the golden ratio — most important!), **78.6%**. Traders buy pullbacks TO these levels. The 61.8% level is where most reversals happen. Combine with RSI oversold for high-probability entries.",
    "volume": "📦 **Volume** confirms price moves. High volume + price breakout = real move (institutions involved). Low volume breakout = likely fake-out. **Volume spike** on a down day = possible capitulation (selling exhaustion). Rising price + declining volume = weakening trend (be cautious). Always check volume before entering a breakout trade.",
    "risk": "🛡️ **Risk Management Rules:** 1) Never risk more than **1-2%** of total capital per trade. 2) Always set a **stop-loss BEFORE entering**. 3) Aim for **Risk:Reward ratio of 1:2 or better** (risk $1 to make $2). 4) **Position size** = (Account × Risk%) ÷ (Entry - Stop Loss). 5) Never average down on a losing trade. 6) Cut losses fast, let winners run. This is the #1 skill that separates profitable traders.",
    "buy": "💰 **When to Buy:** Look for CONFLUENCE — multiple signals agreeing. Best entry: Price at KEY support + RSI oversold (< 35) + Bullish candle pattern + Volume increasing. For swing trades, enter after the FIRST green candle after a pullback. For breakouts, buy only on HIGH VOLUME confirmation. Always know your stop-loss level BEFORE buying. Never chase a stock that already moved 5%+.",
    "sell": "🚀 **When to Sell:** Have a PLAN before you buy! Exit when: price hits major resistance + RSI overbought (> 65) + Volume declining + Bearish reversal pattern. **Partial profit taking** is smart — sell 50% at first target, move stop to breakeven, let rest run. **Trailing stop** = raise stop-loss as price rises to lock in profits. NEVER let a +10% winner become a -5% loser.",
    "psychology": "🧠 **Trading Psychology** is 80% of success. Common mistakes: **FOMO** (buying tops from fear of missing out), **Revenge trading** (doubling down after a loss), **Overtrading** (taking too many mediocre setups), **Moving stop-loss** (hoping a loser recovers). Fix: Keep a **trading journal**, follow rules mechanically, accept that losses are part of the business. The best traders are emotionless robots when executing trades.",
    "portfolio": "📁 **Portfolio Management:** Diversify across sectors — don't put all money in tech. Max **10-15% in any single stock**. Keep **10-20% cash** for opportunities. **Sector rotation**: money flows from sector to sector — track where institutions are moving. Rebalance quarterly. Track your **win rate** and average win/loss ratio. A 40% win rate with 1:3 risk:reward is HIGHLY profitable.",
    "inflation": "💹 **Inflation & Stocks:** High inflation = central banks raise rates = borrowing costs up = growth stocks hurt. **Inflation hedges**: commodities (gold, oil), real estate REITs, energy stocks, TIPS bonds. **Best stocks in inflation**: companies with pricing power (can raise prices without losing customers) like Coca-Cola, McDonald's. Avoid: high-growth/no-profit tech stocks (hurt most by rate hikes).",
    "crypto": "₿ **Crypto Trading:** Extremely volatile — 10-30% swings are normal. Bitcoin (BTC) leads the market — altcoins follow. **Bitcoin halving** (every 4 years) historically triggers bull markets. **DeFi, NFTs, Layer 2s** = high risk/high reward sectors. Never invest more than you can afford to lose completely. Use the same TA (RSI, MACD, support/resistance) as stocks — they work on crypto too.",
    "forex": "💱 **Forex Trading:** Largest market in the world ($7 trillion/day). Major pairs: EUR/USD, GBP/USD, USD/JPY. Driven by: interest rates, economic data (GDP, jobs, CPI), geopolitics. **Pip** = smallest price movement. **Leverage** is dangerous — 1% move with 100:1 leverage = 100% gain OR loss. Best times: London-NY overlap (8am-12pm EST) = highest volatility and opportunity.",
    "screener": "🔍 **Stock Screening:** Filter stocks by: P/E ratio (< 25 for value), Revenue Growth (> 20% YoY for growth), RSI (30-50 for oversold setups), Volume (> 1M shares/day for liquidity), Market Cap (> $1B for stability). **Momentum screener**: Price > 200MA + new 52-week high + volume spike. **Value screener**: P/B < 1 + positive earnings + strong balance sheet.",
}

def _ai_response(question):
    q = question.lower()
    for kw, ans in MENTOR_KB.items():
        if kw in q:
            return ans
    if any(w in q for w in ["hi","hello","hey","start"]):
        return "👋 **Welcome to TradeMentor AI!** I'm your personal trading coach. I can teach you:\n\n📊 Chart reading (candlesticks, patterns)\n📈 Indicators (RSI, MACD, Bollinger Bands, Fibonacci)\n🔲 Support & Resistance levels\n🛡️ Risk Management (THE most important skill)\n🧠 Trading Psychology\n💱 Forex & Crypto basics\n💹 Inflation & macro economics\n\nJust ask me anything! Try: *'What is RSI?'* or *'How do I manage risk?'* or *'When should I buy?'*"
    if any(w in q for w in ["profit","money","rich","earn","income"]):
        return "💡 **Making Consistent Profits:** The secret is NOT finding perfect trades — it's about having an **edge** and applying it consistently.\n\n✅ Win rate only needs to be 40-50%\n✅ Risk:Reward of 1:2 means you profit even losing half your trades\n✅ **Paper trade** for 3 months first\n✅ Journal every trade — review weekly\n✅ Start with $500-$1000 max to learn\n✅ One solid strategy beats ten mediocre ones\n\nMost traders fail not from lack of knowledge but from breaking their own rules under emotion."
    if any(w in q for w in ["beginner","new","start","learn","first"]):
        return "🎓 **Complete Beginner's Roadmap:**\n\n**Week 1-2:** Learn candlestick patterns (ask me!)\n**Week 3-4:** Master ONE indicator — start with RSI\n**Month 2:** Add Support & Resistance + Volume\n**Month 3:** Paper trade for 30 days minimum\n**Month 4:** Learn Risk Management deeply\n**Month 5+:** Real money, small position sizes\n\n📌 **Most important first lesson:** Capital preservation > profits. A trader who never loses big can always come back. One account blow-up ends it all."
    return f"🤖 Great question about **'{question}'**! In trading, every decision should be based on: **Trend** (what direction is price moving?) → **Key Levels** (where is support/resistance?) → **Indicators** (do RSI/MACD confirm the move?) → **Risk** (where is my stop-loss?). Try asking me about: *RSI, MACD, candlesticks, Fibonacci, support and resistance, risk management, trading psychology, or when to buy/sell.*"

# ── Auth Views ────────────────────────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'tradementor/login.html')

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        if password != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            return redirect('home')
    return render(request, 'tradementor/signup.html')

def logout_view(request):
    logout(request)
    return redirect('home')

# ── Page Views ────────────────────────────────────────────────────────────────
def home(request):
    stocks = [_simulated_price(s) for s in BASE_PRICES]
    return render(request, 'tradementor/home.html', {
        'stocks': stocks,
        'stocks_json': json.dumps(stocks),
    })

def dashboard(request):
    stocks = [_simulated_price(s) for s in BASE_PRICES]
    return render(request, 'tradementor/dashboard.html', {
        'stocks': stocks,
        'stocks_json': json.dumps(stocks),
    })

def portfolio(request):
    return render(request, 'tradementor/portfolio.html')

def buy_stocks(request):
    stocks = [_simulated_price(s) for s in BASE_PRICES]
    return render(request, 'tradementor/buy_stock.html', {
        'stocks': stocks,
        'stocks_json': json.dumps(stocks),
    })

def ai_mentor(request):
    return render(request, 'tradementor/mentor.html')

def screener(request):
    stocks = [_simulated_price(s) for s in BASE_PRICES]
    return render(request, 'tradementor/screener.html', {
        'stocks': stocks,
        'stocks_json': json.dumps(stocks),
    })

def learn(request):
    return render(request, 'tradementor/learn.html')

def economy(request):
    return render(request, 'tradementor/economy.html')

# ── API ───────────────────────────────────────────────────────────────────────
def api_stocks(request):
    return JsonResponse({'stocks': [_simulated_price(s) for s in BASE_PRICES]})

def api_stock_detail(request, symbol):
    d = _simulated_price(symbol.upper())
    d['candles'] = _generate_candles(symbol.upper())
    return JsonResponse(d)

@csrf_exempt
@require_http_methods(["POST"])
def api_mentor_chat(request):
    try:
        body = json.loads(request.body)
        q = body.get('question', '').strip()
        if not q:
            return JsonResponse({'error': 'No question'}, status=400)
        return JsonResponse({'answer': _ai_response(q)})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def api_buy_stock(request):
    try:
        body = json.loads(request.body)
        symbol = body.get('symbol', '').upper()
        qty = int(body.get('quantity', 0))
        if symbol not in BASE_PRICES or qty <= 0:
            return JsonResponse({'error': 'Invalid'}, status=400)
        price = _simulated_price(symbol)['price']
        total = round(price * qty, 2)
        return JsonResponse({'symbol': symbol, 'quantity': qty, 'price': price,
                             'total': total, 'message': f'✅ {qty} shares of {symbol} at ${price} = ${total:,.2f}'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def api_inflation(request):
    # Simulated global inflation data (realistic 2024 figures)
    data = {
        "US": 3.2, "GB": 4.0, "DE": 2.9, "FR": 3.7, "JP": 2.8,
        "CN": 0.7, "IN": 5.1, "BR": 4.8, "AR": 276.0, "TR": 65.0,
        "RU": 7.7, "AU": 3.6, "CA": 3.4, "MX": 4.6, "ZA": 5.6,
        "NG": 28.9, "EG": 32.0, "PK": 29.0, "ID": 2.8, "SA": 1.9,
        "KR": 2.8, "IT": 1.3, "ES": 3.6, "NL": 2.9, "SE": 4.1,
        "NO": 5.9, "CH": 1.4, "PL": 4.9, "UA": 7.7, "VN": 3.5,
        "TH": 0.5, "MY": 1.8, "PH": 3.3, "SG": 2.7, "NZ": 4.7,
        "ZW": 34.8, "VE": 400.0, "LB": 190.0, "IR": 35.0, "ET": 30.0,
        "KE": 5.7, "GH": 23.0, "TZ": 3.8, "DZ": 7.8, "MA": 4.1,
        "CL": 4.5, "CO": 7.1, "PE": 3.0, "EC": 2.1, "BO": 2.6,
        "CU": 30.0, "GT": 3.9, "DO": 4.2, "UY": 5.1, "PY": 3.9,
    }
    # Add slight random variation to simulate "live"
    data = {k: round(v * (1 + random.gauss(0, 0.02)), 2) for k, v in data.items()}
    return JsonResponse(data)