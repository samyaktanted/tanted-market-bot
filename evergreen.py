"""Vetted, hand-written evergreen content for the save/share post formats:
checklists, ₹ calculations, myths, "what it means for you" explainers,
product-TYPE comparisons, money situations and IPO process guides.

Compliance rules for everything in this file (SEBI, unregistered account):
- Never name a specific stock, fund scheme, AMC or IPO, and never say
  buy / sell / subscribe / avoid.
- No live or recent (< 3 months) prices of named securities.
- Calculations are clearly labelled hypothetical, with the assumed rate shown.
- Avoid figures that change often (tax slabs, small-savings rates); describe
  them instead and point readers to the official source.

One item per type is picked per day, rotating by day-of-year like library.py."""
from datetime import date
from typing import Dict, List


def pick(items: list):
    return items[date.today().timetuple().tm_yday % len(items)]


def pick_index(items: list) -> int:
    return date.today().timetuple().tm_yday % len(items)


# ---- 1. Cheat sheets / checklists -------------------------------------------
CHECKLISTS: List[Dict] = [
    {
        "kicker": "CHECKLIST", "title": ["7 checks before", "term insurance"],
        "sub": "Save this before you buy a policy",
        "items": [
            ("Cover of 10–15x yearly income", "A common rule of thumb to start from"),
            ("Policy term till retirement", "Cover the years people depend on you"),
            ("Claim settlement record", "Check the insurer's published ratio"),
            ("Disclose health & smoking honestly", "Non-disclosure can void a claim"),
            ("Riders only if you need them", "Each one adds to the premium"),
            ("Nominee details updated", "Makes the claim process smoother"),
            ("Compare premiums online", "Same cover can cost very differently"),
        ],
        "topic": "family protection umbrella",
    },
    {
        "kicker": "CHECKLIST", "title": ["Emergency fund", "checklist"],
        "sub": "Your money safety net, step by step",
        "items": [
            ("Target 6 months of expenses", "More if your income is irregular"),
            ("Keep it separate", "A different account you don't touch"),
            ("Prioritise easy access", "Savings, sweep FD or liquid options"),
            ("Not in stocks", "It must be there when markets fall"),
            ("Build it before investing", "It stops you breaking investments early"),
            ("Refill after you use it", "Top it up before new goals"),
        ],
        "topic": "savings jar safety",
    },
    {
        "kicker": "CHECKLIST", "title": ["Before your", "first SIP"],
        "sub": "6 things to sort out first",
        "items": [
            ("KYC completed", "One-time, needed for any fund investment"),
            ("Goal and time horizon written down", "It decides which fund type fits"),
            ("Emergency fund in place", "So you never stop the SIP early"),
            ("Know direct vs regular plans", "Direct plans have lower expense ratios"),
            ("Check the expense ratio", "Small % differences compound over years"),
            ("SIP date just after salary day", "Pay yourself first"),
        ],
        "topic": "planning notebook coffee desk",
    },
    {
        "kicker": "CHECKLIST", "title": ["Tax-filing", "documents"],
        "sub": "Collect these before you file your ITR",
        "items": [
            ("Form 16", "From your employer"),
            ("AIS / Form 26AS", "Download from the income tax portal"),
            ("Bank interest certificates", "Savings and FD interest is taxable"),
            ("Capital gains statement", "From your broker / registrar"),
            ("Deduction proofs", "If you use the old regime"),
            ("Rent receipts", "For HRA under the old regime"),
        ],
        "topic": "documents paperwork desk calculator",
    },
]

# ---- 3. Myths & mistakes ------------------------------------------------------
MYTHS: List[Dict] = [
    {
        "kicker": "AVOID THESE", "title": ["5 mistakes new", "MF investors make"],
        "sub": "Number 2 is the most common",
        "items": [
            ("Chasing last year's top performer", "Past returns don't predict future ones."),
            ("Stopping the SIP when markets fall", "Falls are when SIPs buy more units."),
            ("Owning too many similar funds", "Overlap adds clutter, not diversification."),
            ("Ignoring the expense ratio", "Costs come out of your returns every year."),
            ("Investing without a goal", "A goal sets the horizon and the fund type."),
        ],
        "topic": "person thinking laptop mistake",
    },
    {
        "kicker": "MONEY MYTHS", "title": ["Money myths,", "busted"],
        "sub": "Which one did you believe?",
        "items": [
            ("\"You need lots of money to invest\"", "Many SIPs start from ₹100–₹500 a month."),
            ("\"FDs are always the safe choice\"", "After tax and inflation, real returns can be tiny."),
            ("\"Insurance is an investment\"", "Keep protection and investing separate."),
            ("\"Gold only goes up\"", "Gold has had long flat and falling stretches."),
            ("\"Credit cards are bad\"", "They're costly only if you don't pay in full."),
        ],
        "topic": "myth fact question",
    },
    {
        "kicker": "AVOID THESE", "title": ["5 money mistakes", "in your 20s"],
        "sub": "Fixing these early pays off for decades",
        "items": [
            ("No emergency fund", "One surprise bill becomes debt."),
            ("Lifestyle grows with every raise", "Save part of each increment first."),
            ("Paying only the card minimum", "Interest piles up fast."),
            ("Delaying investing", "Time in the market is your biggest lever."),
            ("No health cover of your own", "Employer cover ends when the job does."),
        ],
        "topic": "young professional city",
    },
]

# ---- 4. "What it means for you" explainers ----------------------------------
EXPLAINERS: List[Dict] = [
    {
        "event": "RBI cuts the repo rate", "title": ["RBI cut rates.", "What changes?"],
        "what": "The repo rate is what RBI charges banks for short-term loans. A cut "
                "makes borrowing cheaper for banks, and they usually pass part of it on.",
        "you": [
            ("Floating-rate loans", "EMIs or tenure can come down after your bank resets.", "chart_down"),
            ("New FDs", "Rates on fresh FDs often drift lower.", "percent"),
            ("Debt funds", "Existing bond prices tend to rise when rates fall.", "chart_up"),
        ],
        "tip": "Check your loan's reset date and benchmark (usually repo-linked).",
        "topic": "bank building interest rate",
    },
    {
        "event": "RBI hikes the repo rate", "title": ["RBI hiked rates.", "What changes?"],
        "what": "A higher repo rate makes borrowing costlier for banks. RBI usually "
                "does this to cool inflation.",
        "you": [
            ("Floating-rate loans", "EMIs or tenure can go up after the reset.", "chart_up"),
            ("New FDs", "Fresh FD rates often move higher.", "percent"),
            ("Debt funds", "Existing bond prices tend to dip when rates rise.", "chart_down"),
        ],
        "tip": "Consider prepaying costly loans if you have spare cash.",
        "topic": "bank loan house keys",
    },
    {
        "event": "inflation rises", "title": ["Inflation is up.", "What it means"],
        "what": "Inflation is how fast prices rise. At 6% a year, something costing "
                "₹100 today costs about ₹106 next year.",
        "you": [
            ("Savings lose value", "Money earning less than inflation shrinks in real terms.", "chart_down"),
            ("Budgets stretch", "Review monthly spending and goal amounts.", "calendar"),
            ("Rates may rise", "RBI may raise rates to cool prices.", "percent"),
        ],
        "tip": "Plan goals in future rupees, not today's prices.",
        "topic": "grocery shopping prices",
    },
    {
        "event": "the rupee weakens", "title": ["Rupee is falling.", "Why care?"],
        "what": "A weaker rupee means each dollar costs more rupees. Imports such as "
                "fuel, electronics and foreign travel get pricier.",
        "you": [
            ("Foreign trips & fees", "Overseas travel and tuition cost more.", "globe"),
            ("Imported goods", "Phones, gadgets and fuel can get costlier.", "chart_up"),
            ("Exporters gain", "Firms earning in dollars get more rupees.", "building"),
        ],
        "tip": "Saving for an overseas goal? Plan for currency swings.",
        "topic": "airport travel suitcase",
    },
]

# ---- 5. Product-TYPE comparisons --------------------------------------------
COMPARISONS: List[Dict] = [
    {
        "a": "FD", "b": "Debt fund", "title": ["FD vs debt fund", "Which fits you?"],
        "rows": [
            ("Returns", "Fixed, known upfront", "Market-linked, not guaranteed"),
            ("Liquidity", "Penalty if broken early", "Redeem any day; exit load may apply"),
            ("Tax", "Interest taxed every year at slab rate",
             "Gains taxed at slab rate when you redeem"),
            ("Risk", "Bank deposits insured up to ₹5 lakh per bank",
             "Credit and interest-rate risk"),
        ],
        "take": "FDs suit certainty. Debt funds suit flexibility. Many people use both.",
        "topic": "bank savings comparison",
    },
    {
        "a": "ELSS", "b": "PPF", "title": ["ELSS vs PPF", "Tax-saving face-off"],
        "rows": [
            ("Lock-in", "3 years", "15 years (partial withdrawals later)"),
            ("Returns", "Market-linked, can swing", "Government-set, reviewed quarterly"),
            ("Risk", "Equity risk", "Government-backed"),
            ("Tax on returns", "Long-term gains above ₹1.25 lakh/yr taxed",
             "Interest and maturity tax-free"),
        ],
        "take": "Both qualify under 80C in the old regime. Your choice depends on risk "
                "comfort and how long you can lock money away.",
        "topic": "tax saving documents",
    },
    {
        "a": "Old regime", "b": "New regime", "title": ["Old vs new", "tax regime"],
        "rows": [
            ("Deductions", "80C, 80D, HRA and more allowed", "Most deductions not allowed"),
            ("Slab rates", "Higher rates", "Lower rates"),
            ("Default", "You must opt in", "Applies by default"),
            ("Often suits", "People with large deductions", "People with few deductions"),
        ],
        "take": "Run both on the income tax portal's calculator before you file. "
                "Slabs change with each Budget.",
        "topic": "calculator notebook desk",
    },
    {
        "a": "Term plan", "b": "Endowment", "title": ["Term vs endowment", "insurance"],
        "rows": [
            ("Premium", "Low for big cover", "High for small cover"),
            ("Life cover", "Large, e.g. 10–15x income", "Usually much smaller"),
            ("Returns", "None, pure protection", "Low, bundled with cover"),
            ("Purpose", "Protect your family", "Mixes insurance and saving"),
        ],
        "take": "Many planners suggest keeping protection (term) and investing separate.",
        "topic": "family insurance protection",
    },
]

# ---- 7. Relatable money situations -------------------------------------------
SITUATIONS: List[Dict] = [
    {
        "kind": "budget", "salary": 50000,
        "title": ["₹50,000 salary?", "Try this split"],
        "sub": "The 50/30/20 rule, in rupees",
        "split": [("Needs", 50, "Rent, bills, groceries, EMIs"),
                  ("Wants", 30, "Eating out, shopping, trips"),
                  ("Savings", 20, "Emergency fund, SIPs, goals")],
        "topic": "young professional budget planning",
    },
    {
        "kind": "steps", "title": ["Got your first", "salary? Do this"],
        "sub": "A simple order of steps",
        "items": [
            ("Clear costly debt first", "Card dues and personal loans cost the most."),
            ("Start an emergency fund", "Aim for 3–6 months of expenses."),
            ("Get your own health cover", "Don't rely only on your employer."),
            ("Start a small SIP", "Even ₹1,000 builds the habit."),
            ("Track spending for 3 months", "You can't fix what you don't measure."),
        ],
        "topic": "young professional laptop office",
    },
    {
        "kind": "steps", "title": ["Salary day", "vs day 25"],
        "sub": "Why the money vanishes, and the fix",
        "items": [
            ("Day 1: money feels plenty", "So spending feels harmless."),
            ("Day 25: nothing left to save", "Saving 'what's left' rarely works."),
            ("Fix: pay yourself first", "Auto-transfer savings on salary day."),
            ("Set SIP dates after payday", "Investing happens before spending."),
            ("Spend the rest guilt-free", "Your goals are already funded."),
        ],
        "topic": "wallet calendar month end",
    },
]

# ---- 10. IPO process explainers (process only, never a verdict) --------------
IPO_GUIDES: List[Dict] = [
    {
        "title": ["How to apply", "for an IPO"], "heading": "Step by step", "sub": "Step by step, through your bank or broker app",
        "items": [
            ("Demat + trading account", "Shares are credited here on allotment."),
            ("Apply via ASBA / UPI", "Money is only blocked, not debited."),
            ("Bid in lots", "Minimum is one lot; the size is fixed by the issuer."),
            ("Pick a price in the band", "Or tick 'cut-off' to bid at the final price."),
            ("Approve the UPI mandate", "Before the issue closes."),
            ("Check allotment", "On the registrar's site after the issue closes."),
        ],
        "topic": "smartphone banking app",
    },
    {
        "title": ["IPO words", "decoded"], "heading": "Key terms", "sub": "Read any IPO notice with confidence",
        "items": [
            ("Price band", "The range within which you can bid."),
            ("Lot size", "The minimum number of shares per bid."),
            ("Cut-off price", "The final price; retail can bid at it."),
            ("Subscription", "How many times the issue was bid for."),
            ("RHP", "The prospectus: business, risks, use of money."),
            ("Listing day", "First day the shares trade on the exchange."),
        ],
        "topic": "reading documents office",
    },
    {
        "title": ["What happens", "after you apply"], "heading": "The timeline", "sub": "From bid to listing",
        "items": [
            ("Funds blocked in your account", "You keep earning interest meanwhile."),
            ("Issue closes", "Total demand is known."),
            ("Allotment", "If oversubscribed, retail lots go by a lottery."),
            ("Unblock or debit", "Money released if not allotted."),
            ("Shares credited to demat", "Just before listing."),
            ("Listing", "Within about 3 working days of the issue closing."),
        ],
        "topic": "stock exchange building",
    },
]
