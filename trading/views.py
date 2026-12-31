from django.shortcuts import render, redirect
from .models import Portfolio, Transaction
from django.contrib.auth.decorators import login_required
import yfinance as yf


@login_required
def portfolio(request):
    holdings = Portfolio.objects.filter(user=request.user)

    portfolio_data = []

    for stock in holdings:
        ticker = yf.Ticker(stock.stock_symbol)
        current_price = ticker.info.get('currentPrice', 0)

        profit = (current_price - stock.purchase_price) * stock.quantity

        portfolio_data.append({
            'symbol': stock.stock_symbol,
            'quantity': stock.quantity,
            'buy_price': stock.purchase_price,
            'current_price': current_price,
            'profit': round(profit, 2)
        })

    return render(request, 'portfolio.html', {
        'portfolio_data': portfolio_data
    })


@login_required
def buy_stock(request):
    if request.method == 'POST':
        symbol = request.POST['symbol']
        quantity = int(request.POST['quantity'])

        ticker = yf.Ticker(symbol)
        price = ticker.info.get('currentPrice', 0)

        Portfolio.objects.create(
            user=request.user,
            stock_symbol=symbol,
            quantity=quantity,
            purchase_price=price
        )

        Transaction.objects.create(
            user=request.user,
            stock_symbol=symbol,
            transaction_type='BUY',
            quantity=quantity,
            price=price
        )

        return redirect('portfolio')

    return render(request, 'buy_stock.html')

# Create your views here.
