from django.shortcuts import render

def ai_mentor(request):
    response = ""

    if request.method == "POST":
        question = request.POST.get("question", "").lower()

        if "stock" in question:
            response = "Stocks represent ownership in a company. Diversification helps reduce risk."

        elif "trading" in question:
            response = "Successful trading requires risk management and discipline."

        elif "invest" in question:
            response = "Long-term investing generally focuses on quality companies and diversification."

        else:
            response = "TradeMentor AI recommends researching fundamentals, managing risk, and investing carefully."

    return render(request, "mentor.html", {"response": response})